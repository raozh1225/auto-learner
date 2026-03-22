#!/usr/bin/env python3
"""
Topic Manager - 主题管理模块
管理学习主题的加载、保存和状态追踪
"""

import json
import os
import re
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple

from config import PATHS, QUALITY_THRESHOLDS, SKILL_ROLES
from logger import logger

SKILL_DIR = PATHS["skill_dir"]
TOPICS_FILE = os.path.join(SKILL_DIR, "references", "topics.json")

_topic_file_lock = threading.RLock()
_topics_cache: Optional[Dict[str, Any]] = None
_topics_cache_time: float = 0
_TOPICS_CACHE_TTL = 5.0


def _load_topics_with_lock() -> Dict[str, Any]:
    """带锁的主题加载"""
    global _topics_cache, _topics_cache_time
    
    with _topic_file_lock:
        current_time = datetime.now().timestamp()
        if _topics_cache is not None and (current_time - _topics_cache_time) < _TOPICS_CACHE_TTL:
            return _topics_cache
        
        if os.path.exists(TOPICS_FILE):
            try:
                with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
                    _topics_cache = json.load(f)
                    _topics_cache_time = current_time
                    return _topics_cache
            except Exception as e:
                logger.warning(f"加载主题文件失败: {e}")
        
        _topics_cache = {"topics": [], "skill_domains": {}, "learning_config": {}}
        return _topics_cache


def _save_topics_with_lock(data: Dict[str, Any]) -> None:
    """带锁的主题保存"""
    global _topics_cache, _topics_cache_time
    
    with _topic_file_lock:
        try:
            with open(TOPICS_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            _topics_cache = data
            _topics_cache_time = datetime.now().timestamp()
        except Exception as e:
            logger.error(f"保存主题文件失败: {e}")
            raise


def load_topics() -> Dict[str, Any]:
    """加载主题配置"""
    if os.path.exists(TOPICS_FILE):
        with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"topics": [], "skill_domains": {}, "learning_config": {}}


def save_topics(data: Dict[str, Any]) -> None:
    """保存主题配置"""
    with open(TOPICS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def normalize_topic_id(topic_id: str) -> str:
    """标准化 topic_id
    
    只对空格、下划线、斜杠进行标准化，保留原有格式
    """
    normalized = topic_id.replace('/', '-').replace('_', '-').replace(' ', '-').lower()
    normalized = re.sub(r'-+', '-', normalized)
    normalized = normalized.strip('-')
    return normalized


def get_processed_topic_ids(graph_file: Optional[str] = None) -> set:
    """获取已处理且有数据的主题ID集合
    
    只有在知识图谱中有数据的主题才被认为是"已处理"
    """
    processed = set()
    effective_graph_file = graph_file if graph_file is not None else PATHS["graph_file"]
    
    if os.path.exists(effective_graph_file):
        try:
            with open(effective_graph_file, 'r', encoding='utf-8') as f:
                graph_data = json.load(f)
                for category in graph_data.get("categories", {}).values():
                    for topic in category.get("topics", []):
                        topic_id = topic.get("id", "")
                        if topic_id and (topic.get("concepts") or topic.get("practices")):
                            processed.add(normalize_topic_id(topic_id))
        except Exception as e:
            logger.warning(f"获取已处理主题失败: {e}")
    
    return processed


def should_skip_topic(
    topic_data: Dict[str, Any],
    force: bool = False,
    min_quality: Optional[float] = None,
    max_learn_count: Optional[int] = None,
    refresh_days: Optional[int] = None
) -> Tuple[bool, str]:
    """判断是否应跳过该主题
    
    跳过逻辑（优先级从高到低）：
    1. force=True → 不跳过（强制处理）
    2. learned_count == 0 → 不跳过（首次学习）
    3. quality >= min_quality 且 count >= max_learn_count → 跳过（已掌握）
    4. quality >= min_quality 且超过 refresh_days 天 → 跳过（需要刷新）
    5. quality < min_quality → 不跳过（需要改进）
    6. count < max_learn_count → 不跳过（继续学习）
    
    Returns:
        (是否跳过, 原因)
    """
    effective_min_quality = min_quality if min_quality is not None else QUALITY_THRESHOLDS.get("min_quality", 0.6)
    effective_max_count = max_learn_count if max_learn_count is not None else QUALITY_THRESHOLDS.get("max_learn_count", 3)
    effective_refresh_days = refresh_days if refresh_days is not None else QUALITY_THRESHOLDS.get("refresh_days", 30)
    
    if force:
        return False, "force_mode"
    
    topic_name = topic_data.get("topic", "")
    learned_count = topic_data.get("learned_count", 0)
    quality_score = topic_data.get("quality_score", 0.5)
    last_learned = topic_data.get("last_learned", "")
    
    if learned_count == 0:
        return False, "first_time"
    
    if quality_score >= effective_min_quality and learned_count >= effective_max_count:
        return True, f"mastered(q={quality_score:.2f},c={learned_count})"
    
    if quality_score < effective_min_quality:
        return False, f"improve_quality(q={quality_score:.2f}<{effective_min_quality})"
    
    if learned_count < effective_max_count:
        return False, f"continue_learning(c={learned_count}<{effective_max_count})"
    
    if last_learned:
        try:
            last_date = datetime.fromisoformat(last_learned)
            days_since = (datetime.now() - last_date).days
            
            if days_since >= effective_refresh_days:
                return False, f"stale(days={days_since}>={effective_refresh_days})"
        except Exception as e:
            logger.warning(f"解析日期失败: {e}")
    
    return True, f"fresh(q={quality_score:.2f})"


def get_topics_to_learn(
    limit: int = 3,
    min_quality: Optional[float] = None,
    max_learn_count: Optional[int] = None,
    refresh_days: Optional[int] = None,
    graph_file: Optional[str] = None
) -> List[Dict[str, Any]]:
    """获取待学习的主题列表（按学习次数和质量排序）
    
    优先返回：
    1. 未学习过的主题
    2. 需要改进质量的主题
    3. 超过刷新间隔的主题
    
    Returns:
        主题列表（已按优先级排序）
    """
    effective_min_quality = min_quality if min_quality is not None else QUALITY_THRESHOLDS.get("min_quality", 0.6)
    effective_max_count = max_learn_count if max_learn_count is not None else QUALITY_THRESHOLDS.get("max_learn_count", 3)
    effective_refresh_days = refresh_days if refresh_days is not None else QUALITY_THRESHOLDS.get("refresh_days", 30)
    
    topics_data = load_topics()
    topics = topics_data.get("topics", [])
    
    if not topics:
        return []
    
    processed = get_processed_topic_ids(graph_file)
    logger.info(f"已处理主题ID: {len(processed)} 个")
    
    pending = []
    for topic in topics:
        topic_id = topic.get("id", "")
        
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
        
        if topic_id in processed:
            pending.append({
                "topic": topic,
                "learned_count": topic.get("learned_count", 0),
                "quality_score": topic.get("quality_score", 0.5),
                "reason": reason,
                "priority": topic.get("priority", "medium")
            })
        else:
            pending.append({
                "topic": topic,
                "learned_count": 0,
                "quality_score": 0,
                "reason": "not_processed",
                "priority": topic.get("priority", "medium")
            })
    
    priority_order = {"high": 0, "medium": 1, "low": 2}
    pending.sort(key=lambda x: (
        0 if x["reason"] == "not_processed" else 1,
        x["quality_score"],
        x["learned_count"],
        priority_order.get(x["priority"], 1)
    ))
    
    result = [p["topic"] for p in pending[:limit]]
    logger.info(f"待学习主题: {len(result)} 个 (共{len(pending)}个待处理)")
    
    return result


def get_topics_needing_refresh(
    days: int = 7,
    min_quality: Optional[float] = None
) -> List[Dict[str, Any]]:
    """获取需要刷新的主题列表
    
    Args:
        days: 刷新间隔天数
        min_quality: 最低质量阈值
    
    Returns:
        需要刷新的主题列表
    """
    min_quality = min_quality or QUALITY_THRESHOLDS.get("min_quality", 0.6)
    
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
        
        if learned_count == 0:
            continue
        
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
                logger.warning(f"解析日期失败: {e}")
        
        if quality_score < min_quality and learned_count < 5:
            needing_refresh.append({
                "topic": topic,
                "reason": "low_quality",
                "quality_score": quality_score,
                "learned_count": learned_count
            })
    
    needing_refresh.sort(key=lambda x: (
        0 if x["reason"] == "low_quality" else 1,
        x.get("days_since_learned", 0)
    ))
    
    return needing_refresh


def update_topic_learned_count(
    topic_id: str,
    quality_score: Optional[float] = None,
    topics_file: Optional[str] = None
) -> bool:
    """更新主题的学习次数
    
    Args:
        topic_id: 主题ID
        quality_score: 提取质量评分 (0-1)
        topics_file: 主题文件路径（可选）
    
    Returns:
        是否更新成功
    """
    topics_data = _load_topics_with_lock()
    
    for topic in topics_data.get("topics", []):
        if topic.get("id") == topic_id:
            topic["learned_count"] = topic.get("learned_count", 0) + 1
            topic["last_learned"] = datetime.now().isoformat()
            
            if quality_score is not None:
                topic["quality_score"] = quality_score
                old_count = topic["learned_count"] - 1
                if old_count > 0:
                    old_score = topic.get("avg_quality_score", quality_score)
                    topic["avg_quality_score"] = (old_score * old_count + quality_score) / topic["learned_count"]
                else:
                    topic["avg_quality_score"] = quality_score
            
            _save_topics_with_lock(topics_data)
            q_str = f"{quality_score:.2f}" if quality_score is not None else "N/A"
            logger.info(f"更新主题: {topic.get('name')} -> count={topic['learned_count']}, quality={q_str}")
            return True
    
    return False


def increment_topic_count(
    topic_name: str,
    quality_score: Optional[float] = 0.5,
    topics_file: Optional[str] = None
) -> None:
    """增量更新主题质量评分（线程安全版本）"""
    topics_data = _load_topics_with_lock()
    topics_by_name = {t.get("name"): t for t in topics_data.get("topics", [])}
    
    topic = topics_by_name.get(topic_name)
    if topic:
        topic["learned_count"] = topic.get("learned_count", 0) + 1
        topic["last_learned"] = datetime.now().isoformat()
        
        if quality_score:
            old_count = topic["learned_count"] - 1
            old_score = topic.get("avg_quality_score", quality_score)
            topic["avg_quality_score"] = (old_score * old_count + quality_score) / topic["learned_count"]
            topic["quality_score"] = quality_score
        
        _save_topics_with_lock(topics_data)
        logger.info(f"已更新 topics.json: {topic_name}")


def categorize_by_topic(topic_name: str, target_skill: str = "") -> str:
    """根据主题的 target_skill 自动分类（优先），fallback 到关键词匹配
    
    Args:
        topic_name: 主题名称
        target_skill: 目标技能（来自 topics.json）
    
    Returns:
        分类 ID
    """
    if target_skill and target_skill in SKILL_ROLES:
        return SKILL_ROLES[target_skill]
    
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


def incremental_search(
    refresh_days: int = 7,
    max_refresh: int = 3,
    min_quality: Optional[float] = None,
    max_learn_count: Optional[int] = None
) -> List[Dict[str, Any]]:
    """增量搜索 - 刷新过期主题 + 学习新主题
    
    Args:
        refresh_days: 刷新间隔天数
        max_refresh: 最多刷新多少个过期主题
        min_quality: 最低质量阈值
        max_learn_count: 最大学习次数
    
    Returns:
        所有需要搜索的主题列表
    """
    min_quality = min_quality or QUALITY_THRESHOLDS.get("min_quality", 0.6)
    max_learn_count = max_learn_count or QUALITY_THRESHOLDS.get("max_learn_count", 3)
    
    stale_topics = get_topics_needing_refresh(days=refresh_days, min_quality=min_quality)[:max_refresh]
    new_topics = get_topics_to_learn(
        limit=3,
        min_quality=min_quality,
        max_learn_count=max_learn_count,
        refresh_days=refresh_days
    )
    
    all_topics = []
    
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
    
    if new_topics:
        logger.info(f"发现 {len(new_topics)} 个新主题:")
        for t in new_topics:
            logger.info(f"  - {t.get('name')} (已学习 {t.get('learned_count', 0)} 次)")
            all_topics.append(t)
    
    if not all_topics:
        logger.info("没有需要搜索的主题")
    
    return all_topics
