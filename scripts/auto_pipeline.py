#!/usr/bin/env python3
"""
Auto Pipeline - 自动化学习编译流程
整合：学习 → LLM知识提取 → 编译 → 生成Skill
"""

import json
import os
import sys
import glob
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 导入新模块
from config import PATHS, LLM, translate_query, LEARNING
from logger import logger, log_step, ProgressBar
from knowledge_graph import KnowledgeGraph
from llm_client import get_llm_client
from quality_integration import get_quality_integration, assess_and_track
from thread_safe_kg import patch_knowledge_graph_save

patch_knowledge_graph_save()

OUTPUT_DIR = PATHS["output_dir"]
GRAPH_FILE = PATHS["graph_file"]
KB_FILE = PATHS["kb_file"]
CACHE_DIR = LEARNING.get("cache_dir", os.path.join(OUTPUT_DIR, "_cache"))
CACHE_ENABLED = LEARNING.get("cache_enabled", True)

# Topics 文件路径
TOPICS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "references", "topics.json")


def load_topics():
    """加载主题配置"""
    if os.path.exists(TOPICS_FILE):
        with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"topics": [], "skill_domains": {}, "learning_config": {}}


def save_topics(data):
    """保存主题配置"""
    with open(TOPICS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


import re

def clean_search_query(query: str) -> str:
    """清理搜索关键字，移除年份等时效性词汇
    
    Args:
        query: 原始搜索关键字
    
    Returns:
        清理后的搜索关键字
    """
    # 移除年份 (如 2020-2099)
    query = re.sub(r'\b(19|20)\d{2}\b', '', query)
    # 移除 "latest", "new" 等时效性词汇
    query = re.sub(r'\b(latest|newest|current)\b', '', query, flags=re.IGNORECASE)
    # 清理多余空格
    query = ' '.join(query.split())
    return query.strip()


def get_processed_topic_ids() -> set:
    """获取已处理且有数据的主题ID集合
    
    只有在知识图谱中有数据的主题才被认为是"已处理"
    """
    processed = set()
    
    # 从知识图谱获取 - 只有有数据的主题才算已处理
    if os.path.exists(GRAPH_FILE):
        try:
            with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
                graph_data = json.load(f)
                for category in graph_data.get("categories", {}).values():
                    for topic in category.get("topics", []):
                        topic_id = topic.get("id", "")
                        # 只有有 concepts 或 practices 的才算已处理
                        if topic_id and (topic.get("concepts") or topic.get("practices")):
                            processed.add(normalize_topic_id(topic_id))
        except Exception as e:
            logger.warning(f"Unexpected error in auto_pipeline.py:89: {e}")
    
    return processed


def get_topics_needing_refresh(days: int = 7) -> list:
    """获取需要刷新的主题列表
    
    基于：
    - 距离上次学习超过指定天数
    - 质量分数较低的主题
    
    Args:
        days: 刷新间隔天数
    
    Returns:
        需要刷新的主题列表
    """
    from datetime import datetime, timedelta
    
    topics_data = load_topics()
    topics = topics_data.get("topics", [])
    
    if not topics:
        return []
    
    cutoff_date = datetime.now() - timedelta(days=days)
    needing_refresh = []
    
    for topic in topics:
        learned_count = topic.get("learned_count", 0)
        last_learned_str = topic.get("last_learned")
        quality_score = topic.get("quality_score", 0.5)
        
        # 如果从未学习过，跳过（由 get_topics_to_learn 处理）
        if learned_count == 0:
            continue
        
        # 检查上次学习时间
        if last_learned_str:
            try:
                last_learned = datetime.fromisoformat(last_learned_str)
                if last_learned < cutoff_date:
                    needing_refresh.append({
                        "topic": topic,
                        "reason": "stale",
                        "days_since_learned": (datetime.now() - last_learned).days,
                        "quality_score": quality_score
                    })
                    continue
            except Exception as e:
                logger.warning(f"Unexpected error in auto_pipeline.py:140: {e}")
        
        # 质量分数较低的主题优先刷新
        if quality_score < 0.4 and learned_count < 5:
            needing_refresh.append({
                "topic": topic,
                "reason": "low_quality",
                "quality_score": quality_score,
                "learned_count": learned_count
            })
    
    # 排序：低质量优先，然后按时间
    needing_refresh.sort(key=lambda x: (
        0 if x["reason"] == "low_quality" else 1,
        x.get("days_since_learned", 0)
    ))
    
    return needing_refresh


def normalize_topic_id(topic_id: str) -> str:
    """标准化 topic_id
    
    只对空格、下划线、斜杠进行标准化，保留原有格式
    """
    import re
    # 先替换特殊字符为空格，然后替换空格和下划线为连字符，转小写
    normalized = topic_id.replace('/', '-').replace('_', '-').replace(' ', '-').lower()
    # 多个连字符合并为一个
    normalized = re.sub(r'-+', '-', normalized)
    # 去除首尾连字符
    normalized = normalized.strip('-')
    return normalized


def should_skip_topic(topic_data: dict, force: bool = False, 
                      min_quality: float = 0.6, max_learn_count: int = 3,
                      refresh_days: int = 30) -> tuple[bool, str]:
    """判断是否应跳过该主题
    
    跳过逻辑（优先级从高到低）：
    1. force=True → 不跳过（强制处理）
    2. learned_count == 0 → 不跳过（首次学习）
    3. quality >= min_quality 且 count >= max_learn_count → 跳过（已掌握）
    4. quality >= min_quality 且超过 refresh_days 天 → 跳过（需要刷新）
    5. quality < min_quality → 不跳过（需要改进）
    6. count < max_learn_count → 不跳过（继续学习）
    
    Args:
        topic_data: 主题数据
        force: 是否强制处理
        min_quality: 最低质量阈值
        max_learn_count: 最大学习次数
        refresh_days: 刷新间隔天数
    
    Returns:
        (是否跳过, 原因)
    """
    if force:
        return False, "force_mode"
    
    topic_name = topic_data.get("topic", "")
    learned_count = topic_data.get("learned_count", 0)
    quality_score = topic_data.get("quality_score", 0.5)
    last_learned = topic_data.get("last_learned", "")
    
    # 首次学习
    if learned_count == 0:
        return False, "first_time"
    
    # 已掌握：质量足够且学习次数足够
    if quality_score >= min_quality and learned_count >= max_learn_count:
        return True, f"mastered(q={quality_score:.2f},c={learned_count})"
    
    # 需要改进：质量不够
    if quality_score < min_quality:
        return False, f"improve_quality(q={quality_score:.2f}<{min_quality})"
    
    # 继续学习：学习次数不够
    if learned_count < max_learn_count:
        return False, f"continue_learning(c={learned_count}<{max_learn_count})"
    
    # 检查是否需要刷新
    if last_learned:
        try:
            from datetime import datetime, timedelta
            last_date = datetime.fromisoformat(last_learned)
            days_since = (datetime.now() - last_date).days
            
            if days_since >= refresh_days:
                return False, f"stale(days={days_since}>={refresh_days})"
        except Exception as e:
            logger.warning(f"Unexpected error in auto_pipeline.py:232: {e}")
    
    # 质量足够且近期学习过
    return True, f"fresh(q={quality_score:.2f})"


def get_topics_to_learn(limit: int = 3, min_quality: float = 0.6, 
                        max_learn_count: int = 3, refresh_days: int = 30) -> list:
    """获取待学习的主题列表（按学习次数和质量排序）
    
    优先返回：
    1. 未学习过的主题
    2. 需要改进质量的主题
    3. 超过刷新间隔的主题
    
    Args:
        limit: 最多返回数量
        min_quality: 最低质量阈值
        max_learn_count: 最大学习次数
        refresh_days: 刷新间隔天数
    
    Returns:
        主题列表（已按优先级排序）
    """
    topics_data = load_topics()
    topics = topics_data.get("topics", [])
    
    if not topics:
        return []
    
    # 获取已处理的主题
    processed = get_processed_topic_ids()
    logger.info(f"已处理主题ID: {len(processed)} 个")
    
    # 过滤并排序
    pending = []
    for topic in topics:
        topic_id = topic.get("id", "")
        
        # 检查跳过条件
        skip, reason = should_skip_topic({
            "topic": topic.get("name", ""),
            "learned_count": topic.get("learned_count", 0),
            "quality_score": topic.get("quality_score", 0.5),
            "last_learned": topic.get("last_learned", "")
        }, force=False, min_quality=min_quality, 
           max_learn_count=max_learn_count, refresh_days=refresh_days)
        
        if skip:
            logger.debug(f"跳过: {topic.get('name')} ({reason})")
            continue
        
        # 已处理的主题检查
        if topic_id in processed:
            pending.append({
                "topic": topic,
                "learned_count": topic.get("learned_count", 0),
                "quality_score": topic.get("quality_score", 0.5),
                "reason": reason,
                "priority": topic.get("priority", "medium")
            })
        else:
            # 未处理的主题直接加入
            pending.append({
                "topic": topic,
                "learned_count": 0,
                "quality_score": 0,
                "reason": "not_processed",
                "priority": topic.get("priority", "medium")
            })
    
    # 排序规则：
    # 1. 未处理的主题优先
    # 2. 低质量优先
    # 3. 少学习次数优先
    # 4. 高优先级主题优先
    priority_order = {"high": 0, "medium": 1, "low": 2}
    pending.sort(key=lambda x: (
        0 if x["reason"] == "not_processed" else 1,  # 未处理优先
        x["quality_score"],  # 低质量优先
        x["learned_count"],   # 少次数优先
        priority_order.get(x["priority"], 1)
    ))
    
    result = [p["topic"] for p in pending[:limit]]
    logger.info(f"待学习主题: {len(result)} 个 (共{len(pending)}个待处理)")
    
    return result


def calculate_quality_score(extracted: dict) -> float:
    """计算提取质量评分 (0-1)
    
    基于：
    - concepts 数量
    - practices 数量
    - 数据完整性
    """
    if not extracted:
        return 0.0
    
    score = 0.0
    
    # concepts 数量 (最高 0.3)
    concepts = extracted.get("concepts", [])
    score += min(len(concepts) * 0.03, 0.3)
    
    # practices 数量 (最高 0.3)
    practices = extracted.get("practices", [])
    score += min(len(practices) * 0.03, 0.3)
    
    # 数据完整性 (最高 0.4)
    has_templates = bool(extracted.get("templates"))
    has_patterns = bool(extracted.get("patterns"))
    has_checklists = bool(extracted.get("checklists"))
    score += (has_templates * 0.1 + has_patterns * 0.1 + has_checklists * 0.1)
    
    # 有实质性内容
    if concepts or practices:
        score += 0.1
    
    return min(score, 1.0)


def update_topic_learned_count(topic_id: str, quality_score: float = None):
    """更新主题的学习次数
    
    Args:
        topic_id: 主题ID
        quality_score: 提取质量评分 (0-1)
    """
    topics_data = load_topics()
    
    for topic in topics_data.get("topics", []):
        if topic.get("id") == topic_id:
            topic["learned_count"] = topic.get("learned_count", 0) + 1
            topic["last_learned"] = datetime.now().isoformat()
            
            # 更新质量评分
            if quality_score is not None:
                topic["quality_score"] = quality_score
                # 计算平均质量
                old_count = topic["learned_count"] - 1
                if old_count > 0:
                    old_score = topic.get("avg_quality_score", quality_score)
                    topic["avg_quality_score"] = (old_score * old_count + quality_score) / topic["learned_count"]
                else:
                    topic["avg_quality_score"] = quality_score
            
            save_topics(topics_data)
            q_str = f"{quality_score:.2f}" if quality_score is not None else "N/A"
            logger.info(f"更新主题: {topic.get('name')} -> count={topic['learned_count']}, quality={q_str}")
            return True
    
    return False


def search_and_save_topics(topics: list):
    """搜索并保存主题报告
    
    Args:
        topics: 主题列表
    """
    from datetime import datetime
    from search_manager import SearchManager
    
    search_mgr = SearchManager()
    
    for topic in topics:
        topic_name = topic.get("name", "")
        keywords = topic.get("keywords", [])
        search_queries = topic.get("search_queries", [])
        topic_id = topic.get("id", "")
        
        logger.info(f"搜索主题: {topic_name}")
        
        try:
            # 搜索 - 清理查询关键字，移除年份
            all_results = []
            for query in search_queries[:3]:  # 最多3个查询
                clean_q = clean_search_query(query)
                if clean_q:
                    logger.info(f"  查询: {clean_q}")
                    results = search_mgr.search_once(clean_q, limit=20)
                    all_results.extend(results)
            
            # 去重
            seen = set()
            unique_results = []
            for r in all_results:
                url = r.get("url", "")
                if url and url not in seen:
                    seen.add(url)
                    unique_results.append(r)
            
            # 保存报告
            date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = topic_name.replace("/", "-").replace(" ", "_")
            output_file = os.path.join(
                OUTPUT_DIR, 
                f"daily_{datetime.now().strftime('%Y%m%d')}",
                f"{safe_name}_{date_str}.json"
            )
            
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "topic": topic_name,
                    "topic_id": topic_id,
                    "keywords": keywords,
                    "results": unique_results,
                    "search_queries": search_queries,
                    "searched_at": datetime.now().isoformat()
                }, f, ensure_ascii=False, indent=2)
            
            logger.info(f"保存报告: {output_file} ({len(unique_results)} 条结果)")
            
        except Exception as e:
            logger.error(f"搜索失败 {topic_name}: {e}")


def incremental_search(refresh_days: int = 7, max_refresh: int = 3) -> list:
    """增量搜索 - 刷新过期主题 + 学习新主题
    
    Args:
        refresh_days: 刷新间隔天数
        max_refresh: 最多刷新多少个过期主题
    
    Returns:
        所有需要搜索的主题列表
    """
    # 获取需要刷新的主题
    stale_topics = get_topics_needing_refresh(days=refresh_days)[:max_refresh]
    
    # 获取未学习/需要改进的主题
    new_topics = get_topics_to_learn(limit=3, min_quality=0.6, max_learn_count=3, refresh_days=refresh_days)
    
    # 合并
    all_topics = []
    
    # 先处理过期主题
    if stale_topics:
        logger.info(f"发现 {len(stale_topics)} 个需要刷新的主题:")
        for item in stale_topics:
            t = item["topic"]
            reason = item["reason"]
            if reason == "stale":
                logger.info(f"  - {t.get('name')} (距上次 {item.get('days_since_learned')} 天)")
            else:
                logger.info(f"  - {t.get('name')} (质量 {item.get('quality_score'):.2f})")
            all_topics.append(t)
    
    # 再添加新主题
    if new_topics:
        logger.info(f"发现 {len(new_topics)} 个新主题:")
        for t in new_topics:
            logger.info(f"  - {t.get('name')} (已学习 {t.get('learned_count', 0)} 次)")
            all_topics.append(t)
    
    if not all_topics:
        logger.info("没有需要搜索的主题")
        return []
    
    return all_topics


def get_cache_key(topic: str, date: str = "") -> str:
    """生成缓存键 - 包含topic和日期
    
    Args:
        topic: 主题名称
        date: 可选的日期标识
    """
    import hashlib
    # 如果有日期，添加到key中实现缓存刷新
    if date:
        key_str = f"{topic}:{date}"
    else:
        key_str = topic
    return hashlib.md5(key_str.encode()).hexdigest()


def clear_cache(confirm: bool = True, backup: bool = True):
    """清空缓存目录
    
    Args:
        confirm: 是否需要确认
        backup: 是否备份后再删除
    """
    if not os.path.exists(CACHE_DIR):
        logger.info("缓存目录不存在")
        return
    
    if confirm and not _is_safe_to_delete(CACHE_DIR):
        logger.warning("缓存目录包含重要数据，跳过删除")
        return
    
    if backup:
        from datetime import datetime
        backup_dir = f"{CACHE_DIR}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        try:
            import shutil
            shutil.copytree(CACHE_DIR, backup_dir)
            logger.info(f"缓存已备份到: {backup_dir}")
        except Exception as e:
            logger.warning(f"备份失败: {e}，继续删除")
    
    import shutil
    shutil.rmtree(CACHE_DIR)
    logger.info("缓存已清空")


def _is_safe_to_delete(path: str) -> bool:
    """检查路径是否安全删除"""
    dangerous_patterns = ['skill', 'workspace', 'home', 'reference']
    path_lower = path.lower()
    return not any(p in path_lower for p in dangerous_patterns)


def get_cached_extraction(topic: str, date: str = "", use_cache: bool = True) -> dict:
    """获取缓存的提取结果
    
    Args:
        topic: 主题名称
        date: 日期标识（用于缓存key）
        use_cache: 是否使用缓存
    """
    if not use_cache or not CACHE_ENABLED:
        return None
    
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_file = os.path.join(CACHE_DIR, f"{get_cache_key(topic, date)}.json")
    
    if os.path.exists(cache_file):
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                cached_time = datetime.fromisoformat(data.get("cached_at", "2000-01-01"))
                if (datetime.now() - cached_time).days < 7:
                    logger.info(f"使用缓存: {topic}")
                    return data.get("extracted")
                else:
                    logger.info(f"缓存过期: {topic}")
        except Exception as e:
            logger.warning(f"缓存读取失败: {e}")
    return None


def save_extraction_cache(topic: str, extracted: dict, date: str = ""):
    """保存提取结果到缓存
    
    Args:
        topic: 主题名称
        extracted: 提取的知识
        date: 日期标识（用于缓存key）
    """
    if not CACHE_ENABLED:
        return
    
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_file = os.path.join(CACHE_DIR, f"{get_cache_key(topic, date)}.json")
    
    try:
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump({
                "topic": topic,
                "date": date,
                "extracted": extracted,
                "cached_at": datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"缓存保存失败: {e}")


def load_knowledge_graph():
    return KnowledgeGraph(GRAPH_FILE)


def save_knowledge_graph(graph):
    graph.save()


def clean_empty_reports(output_dir: str, auto_delete: bool = False) -> int:
    """清理无搜索结果的空报告文件
    
    Args:
        output_dir: 输出目录
        auto_delete: 是否自动删除（默认False，只警告）
    
    Returns:
        清理的文件数量
    """
    import shutil
    
    cleaned = 0
    empty_reports = []
    
    for f in glob.glob(os.path.join(output_dir, "daily_*", "*.json")):
        try:
            with open(f, 'r', encoding='utf-8') as fp:
                data = json.load(fp)
                if not data.get("results") or len(data.get("results", [])) < 5:
                    empty_reports.append(f)
                    cleaned += 1
        except Exception as e:
            logger.warning(f"检查失败 {os.path.basename(f)}: {e}")
    
    if empty_reports:
        if auto_delete:
            for f in empty_reports:
                try:
                    os.remove(f)
                    logger.info(f"已删除空报告: {os.path.basename(f)}")
                except Exception as e:
                    logger.warning(f"删除失败 {os.path.basename(f)}: {e}")
        else:
            logger.warning(f"发现 {cleaned} 个空/低质量报告文件:")
            for f in empty_reports:
                logger.warning(f"  - {os.path.basename(f)}")
    
    return cleaned


def deduplicate_reports(reports: list) -> list:
    """合并重复报告，保留结果最多的"""
    grouped = {}
    
    for r in reports:
        topic = r.get("topic", "")
        results_count = len(r.get("results", []))
        
        if topic not in grouped or results_count > grouped[topic]["results_count"]:
            grouped[topic] = {
                "file": r.get("file"),
                "topic": topic,
                "results": r.get("results", []),
                "results_count": results_count,
                "keywords": r.get("keywords", [])
            }
    
    logger.info(f"去重: {len(reports)} -> {len(grouped)} 个报告")
    return list(grouped.values())


def detect_model_capabilities(client) -> dict:
    """检测模型能力"""
    logger.info("检测模型能力...")
    
    test_schema = {
        "type": "json_schema",
        "json_schema": {
            "name": "test",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "test": {"type": "string"}
                }
            }
        }
    }
    
    try:
        result = client.chat("Hello", response_format=test_schema, max_tokens=10)
        logger.info("模型支持 JSON Schema 模式")
        return {"json_schema": True}
    except Exception as e:
        logger.warning(f"模型不支持 JSON Schema: {e}")
        return {"json_schema": False}


def categorize_by_topic(topic_name: str, target_skill: str = "") -> str:
    """根据主题的 target_skill 自动分类（优先），fallback 到关键词匹配
    
    Args:
        topic_name: 主题名称
        target_skill: 目标技能（来自 topics.json）
    
    Returns:
        分类 ID
    """
    # 优先使用 target_skill（从 config.py 导入）
    try:
        from config import SKILL_ROLES
        skill_mapping = SKILL_ROLES
    except ImportError:
        # 回退到内联定义
        skill_mapping = {
            "product-planner": "product-planning",
            "requirements-designer": "req-analysis",
            "ui-designer": "ui-design",
            "tech-architect": "tech-architecture",
            "system-architect": "tech-architecture",
            "api-designer": "api-design",
            "frontend-developer": "frontend-dev",
            "backend-developer": "backend-dev",
            "database-architect": "database",
            "devops-engineer": "devops",
            "qa-engineer": "testing",
            "release-manager": "release",
            "security-engineer": "security",
            "sre-engineer": "monitoring",
        }
    
    if target_skill and target_skill in skill_mapping:
        return skill_mapping[target_skill]
    
    # Fallback: 关键词匹配
    topic_lower = topic_name.lower()
    
    if any(k in topic_lower for k in ["产品规划", "product planning", "roadmap", "mvp"]):
        return "product-planning"
    elif any(k in topic_lower for k in ["需求", "requirements", "prd", "user story"]):
        return "req-analysis"
    elif any(k in topic_lower for k in ["ui", "ux", "设计", "原型", "figma"]):
        return "ui-design"
    elif any(k in topic_lower for k in ["技术", "tech", "架构", "architecture", "stack"]):
        return "tech-architecture"
    elif any(k in topic_lower for k in ["api", "接口"]):
        return "api-design"
    elif any(k in topic_lower for k in ["测试", "test", "qa"]):
        return "testing"
    else:
        return "general"


def extract_with_llm(results: list, topic: str, date: str = "", use_cache: bool = True, category: str = "") -> dict:
    """使用 LLM 从搜索结果中提取知识（JSON Schema 模式）+ 质量追踪
    
    Args:
        results: 搜索结果列表
        topic: 主题名称
        date: 日期标识（用于缓存key）
        use_cache: 是否使用缓存
        category: 类别名称，用于领域约束
    
    Returns:
        包含 success, extracted, quality_score, from_cache 的字典
    """
    
    if not results:
        return {"success": False, "error": "No results"}
    
    if use_cache:
        cached = get_cached_extraction(topic, date, use_cache=True)
        if cached:
            return {"success": True, "extracted": _normalize_keys(cached), "from_cache": True}
    
    content_parts = []
    sources_for_tracking = []
    
    for i, r in enumerate(results[:8]):
        title = r.get("title", "")[:80]
        content = r.get("content", "")[:500]
        url = r.get("url", "")
        if content:
            content_parts.append(f"[来源{i+1}] {title}: {content}...")
            if url:
                sources_for_tracking.append({"url": url, "title": title})
    
    combined = "\n\n".join(content_parts)
    
    try:
        client = get_llm_client()
        result = client.extract_knowledge(combined, topic, category)
        
        if result and result.get("success"):
            extracted = result.get("extracted", {})
            quality_score = result.get("quality_score", 0)
            
            if quality_score >= 0.4:
                extracted_with_tracking, _, _ = assess_and_track(extracted, sources_for_tracking)
                save_extraction_cache(topic, extracted, date)
                return {
                    "success": True, 
                    "extracted": _normalize_keys(extracted_with_tracking), 
                    "quality_score": quality_score,
                    "sources_count": len(sources_for_tracking)
                }
            else:
                logger.warning(f"提取质量过低 (score={quality_score:.2f})，不保存")
                return {"success": False, "error": f"Low quality score: {quality_score:.2f}", "quality_score": quality_score}
        else:
            logger.warning("JSON Schema 模式失败，尝试普通模式")
            fallback_result = _extract_with_llm_fallback(combined, topic)
            if fallback_result.get("success"):
                save_extraction_cache(topic, fallback_result.get("extracted", {}), date)
                fallback_extracted = fallback_result.get("extracted", {})
                fallback_with_tracking, _, _ = assess_and_track(fallback_extracted, sources_for_tracking)
                fallback_result["extracted"] = fallback_with_tracking
            return fallback_result
            
    except Exception as e:
        logger.error(f"LLM提取失败: {e}")
        return {"success": False, "error": str(e)}


def _extract_with_llm_fallback(content: str, topic: str) -> dict:
    """回退的 LLM 提取方法（不使用 JSON Schema）"""
    import re
    
    prompt = f'''从以下关于"{topic}"的搜索结果中提取关键知识。

请严格按照以下JSON格式输出（只返回JSON，不要任何其他文字）：
{{
  "concepts": ["概念1", "概念2", ...],
  "practices": ["实践1", "实践2", ...],
  "templates": ["模板1", "模板2", ...],
  "checklists": ["检查项1", "检查项2", ...]
}}

只返回JSON，搜索结果内容：
{content}'''
    
    try:
        client = get_llm_client()
        result = client.chat(prompt, max_tokens=800)
        text = result["content"]
        
        candidates = []
        
        json_block = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', text)
        if json_block:
            candidates.append(json_block.group(1))
        
        json_block2 = re.search(r'```\s*(\{[\s\S]*?)\s*```', text)
        if json_block2:
            candidates.append(json_block2.group(1))
        
        brace_start = text.find('{')
        while brace_start != -1:
            depth = 0
            end = brace_start
            for i, c in enumerate(text[brace_start:], brace_start):
                if c == '{':
                    depth += 1
                elif c == '}':
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            if depth == 0:
                candidate = text[brace_start:end]
                if len(candidate) > 20:
                    candidates.append(candidate)
            brace_start = text.find('{', brace_start + 1)
        
        for candidate in candidates:
            try:
                extracted = json.loads(candidate)
                if isinstance(extracted, dict):
                    normalized = _normalize_keys(extracted)
                    total_items = (len(normalized.get("concepts", [])) + 
                                  len(normalized.get("practices", [])))
                    if total_items >= 3:
                        return {"success": True, "extracted": normalized}
                    elif total_items >= 1:
                        return {"success": True, "extracted": normalized}
            except json.JSONDecodeError:
                continue
        
        return {"success": False, "error": "No valid JSON found"}
        
    except Exception as e:
        return {"success": False, "error": str(e)}


def _validate_extracted(data: dict) -> bool:
    """验证提取的数据是否有效"""
    if not isinstance(data, dict):
        return False
    # 检查是否有任何一个有效字段
    valid_keys = ["concepts", "core_concepts", "practices", "best_practices", 
                  "templates", "checklists", "patterns"]
    return any(k in data for k in valid_keys)


def _normalize_keys(extracted: dict) -> dict:
    """标准化键名"""
    mapping = {
        "core_concepts": "concepts",
        "best_practices": "practices",
    }
    
    normalized = {}
    for key, value in extracted.items():
        new_key = mapping.get(key, key)
        # 确保值是数组
        if isinstance(value, list):
            normalized[new_key] = value
        elif value:
            normalized[new_key] = [str(value)]
        else:
            normalized[new_key] = []
    
    # 确保所有字段都存在
    for key in ["concepts", "practices", "templates", "checklists", "patterns"]:
        if key not in normalized:
            normalized[key] = []
    
    return normalized


def parse_daily_report(json_file: str) -> dict:
    """解析每日学习报告 JSON"""
    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    topic = data.get("topic", "Unknown")
    results = data.get("results", [])
    keywords = data.get("keywords", [])
    
    # 优先使用报告中的 topic_id，否则从 topic 名称生成
    topic_id = data.get("topic_id", "")
    if not topic_id:
        topic_id = topic.replace(" ", "-").replace("/", "-").lower()
    
    # 翻译主题为英文（用于搜索）
    english_topic = translate_query(topic)
    
    return {
        "topic": topic,
        "english_topic": english_topic,
        "topic_id": topic_id,
        "keywords": keywords,
        "results": results,
        "results_count": len(results),
        "extracted_at": datetime.now().isoformat()
    }


def process_single_report(json_file: str, force: bool = False, use_cache: bool = True, date: str = "", target_skill: str = "") -> dict:
    """处理单个报告
    
    Args:
        json_file: 报告文件路径
        force: 是否强制更新已有主题
        use_cache: 是否使用缓存
        date: 日期标识（用于缓存key）
        target_skill: 目标技能（用于分类）
    """
    filename = os.path.basename(json_file)
    logger.info(f"处理: {filename}")
    
    try:
        report = parse_daily_report(json_file)
        topic = report.get("topic", "Unknown")
        results = report.get("results", [])
        
        if not results:
            logger.warning(f"无搜索结果，跳过: {filename}")
            return {"file": filename, "status": "skipped", "reason": "no_results", "topic": topic}
        
        logger.info(f"搜索结果: {len(results)} 条")
        logger.info(f"调用LLM提取...")
        
        category = categorize_by_topic(topic, target_skill)
        
        # 传递日期和分类到LLM提取
        llm_result = extract_with_llm(results, topic, date=date, use_cache=use_cache, category=category)
        
        if llm_result.get("success"):
            from_cache = llm_result.get("from_cache", False)
            extracted = llm_result.get("extracted", {})
            quality_score = llm_result.get("quality_score", 0.5)
            
            if from_cache:
                logger.info(f"从缓存提取: {topic}")
            else:
                logger.info(f"新提取成功: concepts={len(extracted.get('concepts',[]))}, practices={len(extracted.get('practices',[]))}, quality={quality_score:.2f}")
            
            knowledge = {
                "category": categorize_by_topic(topic, target_skill),
                "topic": {
                    "id": report.get("topic_id"),
                    "name": topic,
                    "english_topic": report.get("english_topic"),
                    "keywords": report.get("keywords", []),
                    "extracted_at": report.get("extracted_at"),
                    "concepts": extracted.get("concepts", []),
                    "practices": extracted.get("practices", []),
                    "templates": extracted.get("templates", []),
                    "patterns": extracted.get("patterns", [])
                },
                "extracted": extracted,
                "quality_score": quality_score,
                "force": force
            }
            
            return {
                "file": filename,
                "status": "success",
                "knowledge": knowledge,
                "extracted": extracted,
                "quality_score": quality_score
            }
        else:
            return {"file": filename, "status": "failed", "reason": llm_result.get("error"), "quality_score": llm_result.get("quality_score", 0)}
            
    except Exception as e:
        logger.error(f"处理错误 {filename}: {e}")
        return {"file": filename, "status": "error", "reason": str(e)}


def process_daily_reports_with_llm(reports_data: list, force: bool = False, max_workers: int = 2, use_cache: bool = True):
    """使用 LLM 处理每日报告（并行）
    
    Args:
        reports_data: 报告数据列表，每个包含 file, topic, results, keywords, date
        force: 是否强制更新已有主题
        max_workers: 并行工作线程数
        use_cache: 是否使用缓存
    """
    log_step("Step 1: 使用LLM提取知识", "start")
    
    import time
    from datetime import timedelta
    
    graph = load_knowledge_graph()
    
    daily_files = [r["file"] for r in reports_data]
    dates_map = {r["file"]: r.get("date", "") for r in reports_data}
    skills_map = {r["file"]: r.get("target_skill", "") for r in reports_data}
    logger.info(f"处理 {len(daily_files)} 份报告")
    
    results = []
    topic_quality_map = {}  # 主题名称 -> 质量评分
    start_time = time.time()
    completed = 0
    total = len(daily_files)
    success_count = 0
    failed_count = 0
    cached_count = 0
    
    # 并行处理
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {}
        for f in daily_files:
            date = dates_map.get(f, "")
            skill = skills_map.get(f, "")
            futures[executor.submit(process_single_report, f, force, use_cache, date, skill)] = f
        
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            completed += 1
            
            # 计算进度
            elapsed = time.time() - start_time
            avg_time = elapsed / completed if completed > 0 else 0
            remaining = (total - completed) * avg_time
            remaining_str = str(timedelta(seconds=int(remaining))) if remaining > 0 else "0s"
            
            # 进度日志
            progress = f"{completed}/{total}"
            logger.info(f"进度: {progress} | 预计剩余: {remaining_str}")
            
            if result["status"] == "success":
                success_count += 1
                # 检查是否来自缓存
                if result.get("from_cache"):
                    cached_count += 1
                    logger.info(f"[缓存] {result.get('topic')}")
                else:
                    ext = result.get("extracted", {})
                    logger.info(f"[新提取] concepts={len(ext.get('concepts',[]))}, practices={len(ext.get('practices',[]))}")
                
                knowledge = result.get("knowledge", {})
                
                # Force逻辑：先删除旧主题，再合并新知识
                if force:
                    category = knowledge.get("category", "")
                    topic_id = knowledge.get("topic", {}).get("id", "")
                    if category and topic_id:
                        if category in graph.data["categories"]:
                            # 删除旧主题
                            graph.data["categories"][category]["topics"] = [
                                t for t in graph.data["categories"][category]["topics"] 
                                if t.get("id") != topic_id
                            ]
                            logger.info(f"[Force] 已移除旧主题: {topic_id}")
                
                graph.merge_knowledge(knowledge)
                
                # 收集处理结果用于质量评分
                topic_result = result.get("topic", "")
                extracted = result.get("extracted", {})
                quality = calculate_quality_score(extracted)
                topic_quality_map[topic_result] = quality
                
            elif result["status"] == "skipped":
                logger.warning(f"跳过: {result.get('reason')} - {result.get('topic')}")
            else:
                failed_count += 1
                logger.error(f"失败: {result.get('reason')} - {result.get('topic', 'unknown')}")
            
            if completed > 0 and completed % 50 == 0:
                save_knowledge_graph(graph)
                # 构建已处理的报告数据用于更新 topics.json
                processed_data = []
                for res in results:
                    topic_name = res.get("topic", "")
                    quality = topic_quality_map.get(topic_name, 0.5)
                    processed_data.append({"topic": topic_name, "quality_score": quality})
                _update_topic_quality_scores_incremental(processed_data)
                logger.info(f"[增量保存] 已保存 {completed}/{total} 份报告进度")
    
    save_knowledge_graph(graph)
    
    summary = graph.get_summary()
    logger.info(f"处理完成: 成功{success_count}/{len(daily_files)}, 失败{failed_count}, 缓存{cached_count}")
    logger.info(f"分类: {summary['categories']}, 模板: {summary['templates']}, 模式: {summary['patterns']}")
    
    return graph, topic_quality_map


def generate_summary(graph):
    """生成知识图谱摘要"""
    return graph.generate_summary_md()


def save_summary(graph):
    """保存摘要"""
    summary_file = os.path.join(OUTPUT_DIR, "knowledge_summary.md")
    with open(summary_file, "w", encoding="utf-8") as f:
        f.write(generate_summary(graph))
    logger.info(f"摘要已生成: {summary_file}")


def run_full_pipeline(force: bool = False, max_workers: int = 2, clean: bool = True, use_cache: bool = True, search: bool = False, search_limit: int = 3, generate_skill: bool = False, incremental: bool = False, refresh_days: int = 7, min_quality: float = 0.6, max_learn_count: int = 3):
    """运行完整自动化流程
    
    Args:
        force: 是否强制更新已有主题
        max_workers:并行工作线程数
        clean: 是否清理空报告
        use_cache: 是否使用缓存
        search: 是否搜索新主题
        search_limit: 每次搜索的主题数量
        generate_skill: 是否生成 Skill
        incremental: 增量模式 - 刷新过期主题 + 学习新主题
        refresh_days: 增量模式下主题刷新间隔天数
        min_quality: 最低质量阈值（低于此值会重新学习）
        max_learn_count: 最大学习次数（超过后质量足够则跳过）
    """
    logger.info("="*50)
    logger.info("Auto-Learner 自动化流程开始")
    logger.info(f"参数: force={force}, workers={max_workers}, clean={clean}, cache={use_cache}, search={search}, incremental={incremental}, refresh_days={refresh_days}, min_quality={min_quality}, max_learn={max_learn_count}")
    logger.info("="*50)
    
    client = get_llm_client()
    capabilities = detect_model_capabilities(client)
    use_schema = capabilities.get("json_schema", False)
    logger.info(f"模型能力检测: JSON Schema={'支持' if use_schema else '不支持'}")
    
    if incremental:
        _run_incremental_search(refresh_days, search_limit)
    elif search:
        _run_search_mode(search_limit, refresh_days)
    
    if clean:
        clean_empty_reports(OUTPUT_DIR, auto_delete=search)
    
    reports_data, topics_data = _prepare_reports_data()
    
    if not force:
        reports_data = _filter_reports_by_smart_skip(reports_data, topics_data)
    
    actual_use_cache = use_cache and not force
    if force and not use_cache:
        logger.info("Force 模式: 禁用缓存，强制重新提取")
    
    graph, topic_quality_map = process_daily_reports_with_llm(reports_data, force=force, max_workers=max_workers, use_cache=actual_use_cache)
    
    _update_topic_quality_scores(reports_data, topic_quality_map)
    
    clean_stats = graph.clean_low_quality_entities()
    if clean_stats.get("removed", 0) > 0:
        logger.info(f"清理完成: 移除 {clean_stats['removed']} 个低质量实体")
    
    save_summary(graph)
    
    if generate_skill:
        _generate_skills(graph)
    
    _cleanup_and_finish()


def _run_incremental_search(refresh_days: int, search_limit: int) -> list:
    """执行增量搜索模式"""
    log_step("Step 0: 增量搜索（刷新过期 + 学习新主题）", "start")
    topics_to_search = incremental_search(refresh_days=refresh_days, max_refresh=search_limit)
    
    if topics_to_search:
        search_and_save_topics(topics_to_search)
        return [t.get('name') for t in topics_to_search]
    else:
        logger.info("没有需要搜索的主题")
        return []


def _run_search_mode(search_limit: int, refresh_days: int) -> list:
    """执行普通搜索模式"""
    log_step("Step 0: 增量搜索新主题", "start")
    new_topics = get_topics_to_learn(limit=search_limit, min_quality=0.6, max_learn_count=3, refresh_days=refresh_days)
    
    if new_topics:
        logger.info(f"发现 {len(new_topics)} 个新主题待学习:")
        for t in new_topics:
            logger.info(f"  - {t.get('name')} (已学习 {t.get('learned_count', 0)} 次)")
        search_and_save_topics(new_topics)
        return [t.get('name') for t in new_topics]
    else:
        logger.info("没有新主题需要学习")
        return []


def _prepare_reports_data() -> tuple:
    """准备和处理报告数据"""
    daily_files = glob.glob(os.path.join(OUTPUT_DIR, "daily_*", "*.json"))
    topics_data = load_topics()
    topic_skill_map = {t.get("name"): t.get("target_skill", "") for t in topics_data.get("topics", [])}
    
    reports_data = []
    skipped_empty = 0
    for f in daily_files:
        try:
            with open(f, 'r', encoding='utf-8') as fp:
                data = json.load(fp)
                results = data.get("results", [])
                if len(results) >= 10:
                    topic_name = data.get("topic", "Unknown")
                    reports_data.append({
                        "file": f,
                        "topic": topic_name,
                        "target_skill": topic_skill_map.get(topic_name, ""),
                        "results": results,
                        "keywords": data.get("keywords", []),
                        "date": "_".join(os.path.basename(f).split("_")[-2:]).replace(".json", "")
                    })
                else:
                    skipped_empty += 1
        except Exception as e:
            logger.warning(f"读取失败 {os.path.basename(f)}: {e}")
    
    logger.info(f"过滤: 跳过{skipped_empty}个低质量文件")
    
    if reports_data:
        grouped = {}
        for r in reports_data:
            topic = r["topic"]
            if topic not in grouped or len(r["results"]) > len(grouped[topic]["results"]):
                grouped[topic] = r
        reports_data = list(grouped.values())
        logger.info(f"有效报告: {len(reports_data)} 个 (去重后)")
    
    return reports_data, topics_data


def _filter_reports_by_smart_skip(reports_data: list, topics_data: dict) -> list:
    """智能跳过逻辑（优化版）"""
    topic_info_map = {
        t.get("name"): {
            "learned_count": t.get("learned_count", 0),
            "quality_score": t.get("quality_score", 0.5),
            "last_learned": t.get("last_learned", "")
        } for t in topics_data.get("topics", [])
    }
    
    before_count = len(reports_data)
    filtered_reports = []
    skip_stats = {"mastered": 0, "fresh": 0, "stale": 0, "improve": 0, "continue": 0}
    
    for r in reports_data:
        topic_name = r.get("topic", "")
        info = topic_info_map.get(topic_name, {})
        
        skip, reason = should_skip_topic({
            "topic": topic_name,
            "learned_count": info.get("learned_count", 0),
            "quality_score": info.get("quality_score", 0.5),
            "last_learned": info.get("last_learned", "")
        })
        
        if skip:
            if "mastered" in reason:
                skip_stats["mastered"] += 1
            else:
                skip_stats["fresh"] += 1
        else:
            filtered_reports.append(r)
            if "improve" in reason:
                skip_stats["improve"] += 1
            elif "continue" in reason:
                skip_stats["continue"] += 1
            elif "stale" in reason:
                skip_stats["stale"] += 1
    
    skipped_count = before_count - len(filtered_reports)
    
    if skipped_count > 0:
        logger.info(f"智能跳过: {skipped_count} 个 (保留 {len(filtered_reports)} 个待处理)")
        logger.info(f"  - 已掌握(mastered): {skip_stats['mastered']}")
        logger.info(f"  - 新鲜无需处理(fresh): {skip_stats['fresh']}")
        logger.info(f"  - 待改进(improve): {skip_stats['improve']}")
        logger.info(f"  - 继续学习(continue): {skip_stats['continue']}")
        logger.info(f"  - 需要刷新(stale): {skip_stats['stale']}")
    
    return filtered_reports


def _update_topic_quality_scores_incremental(processed_data: list) -> None:
    """增量更新主题质量评分（高效版本，只保存一次）"""
    topics_data = load_topics()
    topics_by_name = {t.get("name"): t for t in topics_data.get("topics", [])}
    
    for item in processed_data:
        topic_name = item.get("topic", "")
        quality = item.get("quality_score", 0.5)
        topic = topics_by_name.get(topic_name)
        if topic:
            topic["learned_count"] = topic.get("learned_count", 0) + 1
            topic["last_learned"] = datetime.now().isoformat()
            if quality:
                old_count = topic["learned_count"] - 1
                old_score = topic.get("avg_quality_score", quality)
                topic["avg_quality_score"] = (old_score * old_count + quality) / topic["learned_count"]
                topic["quality_score"] = quality
    
    save_topics(topics_data)
    logger.info(f"已更新 topics.json ({len(processed_data)} 个主题)")


def _update_topic_quality_scores(reports_data: list, topic_quality_map: dict) -> None:
    """更新主题质量评分"""
    topics_data = load_topics()
    for r in reports_data:
        topic_name = r.get("topic", "")
        quality = topic_quality_map.get(topic_name, 0.5)
        for topic in topics_data.get("topics", []):
            if topic.get("name") == topic_name:
                update_topic_learned_count(topic.get("id"), quality_score=quality)
                break


def _generate_skills(graph) -> None:
    """生成 Skill"""
    log_step("Step 3: 生成 Skill", "start")
    try:
        from skill_generator import generate_skill
        categories = graph.data.get("categories", {})
        for cat_id in categories:
            logger.info(f"生成 Skill: {cat_id}")
            result = generate_skill(cat_id)
            logger.info(result)
    except Exception as e:
        logger.error(f"Skill 生成失败: {e}")


def _cleanup_and_finish() -> None:
    """清理资源并结束"""
    try:
        from llm_client import close_llm_client
        close_llm_client()
    except Exception:
        pass
    
    logger.info("="*50)
    logger.info("自动化流程完成!")
    logger.info("="*50)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Auto Pipeline")
    parser.add_argument("--force", action="store_true", help="强制更新已存在的主题")
    parser.add_argument("-w", "--workers", type=int, default=2, help="并行工作线程数(默认2)")
    parser.add_argument("--no-clean", action="store_true", help="跳过清理空报告")
    parser.add_argument("--no-cache", action="store_true", help="跳过缓存，强制重新提取")
    parser.add_argument("--clear-cache", action="store_true", help="清空缓存后退出")
    parser.add_argument("--summary", action="store_true", help="仅生成摘要")
    parser.add_argument("--search", action="store_true", help="搜索新主题（增量模式）")
    parser.add_argument("--search-limit", type=int, default=3, help="每次搜索的主题数量(默认3)")
    parser.add_argument("--generate-skill", dest="generate_skill", action="store_true", help="生成 Skill")
    parser.add_argument("--incremental", action="store_true", help="增量模式 - 刷新过期主题 + 学习新主题")
    parser.add_argument("--refresh-days", type=int, default=7, help="增量模式下主题刷新间隔天数(默认7天)")
    parser.add_argument("--min-quality", type=float, default=0.6, help="最低质量阈值，低于此值会重新学习(默认0.6)")
    parser.add_argument("--max-learn-count", type=int, default=3, help="最大学习次数，超过后质量足够则跳过(默认3)")
    
    args = parser.parse_args()
    
    # 清空缓存
    if args.clear_cache:
        clear_cache()
        return
    
    if args.summary:
        graph = load_knowledge_graph()
        save_summary(graph)
    else:
        run_full_pipeline(
            force=args.force, 
            max_workers=args.workers, 
            clean=not args.no_clean,
            use_cache=not args.no_cache,
            search=args.search,
            search_limit=args.search_limit,
            generate_skill=args.generate_skill,
            incremental=args.incremental,
            refresh_days=args.refresh_days,
            min_quality=args.min_quality,
            max_learn_count=args.max_learn_count
        )


if __name__ == "__main__":
    main()
