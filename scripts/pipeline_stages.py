#!/usr/bin/env python3
"""
Pipeline Stages - 流程阶段模块
定义自动化流程的各个阶段
"""

import os
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable

from config import PATHS
from logger import logger, log_step
from llm_client import get_llm_client
from search_manager import SearchManager


def detect_model_capabilities(client=None) -> Dict[str, bool]:
    """检测模型能力
    
    Args:
        client: LLM客户端实例（可选）
    
    Returns:
        包含模型能力的字典
    """
    if client is None:
        client = get_llm_client()
    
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


def search_and_save_topics(
    topics: List[Dict[str, Any]],
    output_dir: Optional[str] = None,
    search_manager: Optional[SearchManager] = None
) -> List[str]:
    """搜索并保存主题报告
    
    Args:
        topics: 主题列表
        output_dir: 输出目录（可选）
        search_manager: 搜索管理器实例（可选）
    
    Returns:
        保存的文件路径列表
    """
    if output_dir is None:
        output_dir = PATHS["output_dir"]
    
    if search_manager is None:
        search_manager = SearchManager()
    
    from extraction_handler import clean_search_query
    
    saved_files = []
    
    for topic in topics:
        topic_name = topic.get("name", "")
        keywords = topic.get("keywords", [])
        search_queries = topic.get("search_queries", [])
        topic_id = topic.get("id", "")
        
        logger.info(f"搜索主题: {topic_name}")
        
        try:
            all_results = []
            for query in search_queries[:3]:
                clean_q = clean_search_query(query)
                if clean_q:
                    logger.info(f"  查询: {clean_q}")
                    results = search_manager.search_once(clean_q, limit=20)
                    all_results.extend(results)
            
            seen = set()
            unique_results = []
            for r in all_results:
                url = r.get("url", "")
                if url and url not in seen:
                    seen.add(url)
                    unique_results.append(r)
            
            date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = topic_name.replace("/", "-").replace(" ", "_")
            output_file = os.path.join(
                output_dir, 
                f"daily_{datetime.now().strftime('%Y%m%d')}",
                f"{safe_name}_{date_str}.json"
            )
            
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            import json
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "topic": topic_name,
                    "topic_id": topic_id,
                    "keywords": keywords,
                    "results": unique_results,
                    "search_queries": search_queries,
                    "searched_at": datetime.now().isoformat()
                }, f, ensure_ascii=False, indent=2)
            
            saved_files.append(output_file)
            logger.info(f"保存报告: {output_file} ({len(unique_results)} 条结果)")
            
        except Exception as e:
            logger.error(f"搜索失败 {topic_name}: {e}")
    
    return saved_files


def generate_summary(graph) -> str:
    """生成知识图谱摘要
    
    Args:
        graph: 知识图谱实例
    
    Returns:
        摘要内容
    """
    return graph.generate_summary_md()


def save_summary(graph: Any, output_dir: Optional[str] = None) -> None:
    """保存摘要
    
    Args:
        graph: 知识图谱实例
        output_dir: 输出目录（可选）
    """
    output_dir = output_dir or PATHS["output_dir"]
    summary_file = os.path.join(output_dir, "knowledge_summary.md")
    
    summary = generate_summary(graph)
    
    with open(summary_file, "w", encoding="utf-8") as f:
        f.write(summary)
    
    logger.info(f"摘要已生成: {summary_file}")


def run_incremental_search(
    refresh_days: int,
    search_limit: int,
    topic_manager: Optional[Any] = None,
    search_manager: Optional[SearchManager] = None,
    output_dir: Optional[str] = None
) -> List[str]:
    """执行增量搜索模式
    
    Args:
        refresh_days: 刷新间隔天数
        search_limit: 每次搜索的主题数量
        topic_manager: 主题管理器实例（可选）
        search_manager: 搜索管理器实例（可选）
        output_dir: 输出目录（可选）
    
    Returns:
        已搜索的主题名称列表
    """
    log_step("Step 0: 增量搜索（刷新过期 + 学习新主题）", "start")
    
    if topic_manager is None:
        from topic_manager import incremental_search
        topics_to_search = incremental_search(refresh_days=refresh_days, max_refresh=search_limit)
    else:
        topics_to_search = topic_manager.incremental_search(refresh_days=refresh_days, max_refresh=search_limit)
    
    if topics_to_search:
        search_and_save_topics(topics_to_search, output_dir, search_manager)
        return [t.get('name') for t in topics_to_search]
    else:
        logger.info("没有需要搜索的主题")
        return []


def run_search_mode(
    search_limit: int,
    refresh_days: int,
    topic_manager: Optional[Any] = None,
    search_manager: Optional[SearchManager] = None,
    output_dir: Optional[str] = None
) -> List[str]:
    """执行普通搜索模式
    
    Args:
        search_limit: 每次搜索的主题数量
        refresh_days: 刷新间隔天数
        topic_manager: 主题管理器实例（可选）
        search_manager: 搜索管理器实例（可选）
        output_dir: 输出目录（可选）
    
    Returns:
        已搜索的主题名称列表
    """
    log_step("Step 0: 增量搜索新主题", "start")
    
    if topic_manager is None:
        from topic_manager import get_topics_to_learn
        new_topics = get_topics_to_learn(
            limit=search_limit,
            min_quality=0.6,
            max_learn_count=3,
            refresh_days=refresh_days
        )
    else:
        new_topics = topic_manager.get_topics_to_learn(
            limit=search_limit,
            min_quality=0.6,
            max_learn_count=3,
            refresh_days=refresh_days
        )
    
    if new_topics:
        logger.info(f"发现 {len(new_topics)} 个新主题待学习:")
        for t in new_topics:
            logger.info(f"  - {t.get('name')} (已学习 {t.get('learned_count', 0)} 次)")
        
        search_and_save_topics(new_topics, output_dir, search_manager)
        return [t.get('name') for t in new_topics]
    else:
        logger.info("没有新主题需要学习")
        return []


def generate_skills(graph, skill_generator=None) -> None:
    """生成 Skill
    
    Args:
        graph: 知识图谱实例
        skill_generator: Skill生成器模块（可选）
    """
    log_step("Step 3: 生成 Skill", "start")
    
    if skill_generator is None:
        try:
            from skill_generator import generate_skill
        except ImportError:
            logger.error("无法导入 skill_generator 模块")
            return
    else:
        generate_skill = skill_generator.generate_skill
    
    try:
        categories = graph.data.get("categories", {})
        for cat_id in categories:
            logger.info(f"生成 Skill: {cat_id}")
            result = generate_skill(cat_id)
            logger.info(result)
    except Exception as e:
        logger.error(f"Skill 生成失败: {e}")


class PipelineStage:
    """流水线阶段基类"""
    
    def __init__(self, name: str):
        self.name = name
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行阶段"""
        raise NotImplementedError
    
    def validate(self, context: Dict[str, Any]) -> bool:
        """验证上下文"""
        return True


class SearchStage(PipelineStage):
    """搜索阶段"""
    
    def __init__(self):
        super().__init__("搜索")
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        log_step(f"Stage: {self.name}", "start")
        
        from topic_manager import get_topics_to_learn
        topics = get_topics_to_learn(limit=context.get("search_limit", 3))
        
        search_manager = SearchManager()
        search_and_save_topics(topics, context.get("output_dir"), search_manager)
        
        context["searched_topics"] = topics
        return context


class ExtractionStage(PipelineStage):
    """提取阶段"""
    
    def __init__(self):
        super().__init__("LLM提取")
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        log_step(f"Stage: {self.name}", "start")
        
        from extraction_handler import process_daily_reports_with_llm
        
        reports_data = context.get("reports_data", [])
        max_workers = context.get("max_workers", 2)
        use_cache = context.get("use_cache", True)
        
        graph, topic_quality_map = process_daily_reports_with_llm(
            reports_data,
            force=context.get("force", False),
            max_workers=max_workers,
            use_cache=use_cache
        )
        
        context["graph"] = graph
        context["topic_quality_map"] = topic_quality_map
        return context


class CompilationStage(PipelineStage):
    """编译阶段"""
    
    def __init__(self):
        super().__init__("编译")
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        log_step(f"Stage: {self.name}", "start")
        
        graph = context.get("graph")
        if graph:
            clean_stats = graph.clean_low_quality_entities()
            if clean_stats.get("removed", 0) > 0:
                logger.info(f"清理完成: 移除 {clean_stats['removed']} 个低质量实体")
            
            save_summary(graph, context.get("output_dir"))
        
        return context


class GenerationStage(PipelineStage):
    """生成阶段"""
    
    def __init__(self):
        super().__init__("Skill生成")
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        if not context.get("generate_skill", False):
            return context
        
        log_step(f"Stage: {self.name}", "start")
        
        graph = context.get("graph")
        if graph:
            generate_skills(graph)
        
        return context


class Pipeline:
    """流水线"""
    
    def __init__(self, stages: List[PipelineStage]):
        self.stages = stages
    
    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """运行流水线"""
        for stage in self.stages:
            if not stage.validate(context):
                logger.error(f"阶段 {stage.name} 验证失败")
                break
            
            context = stage.execute(context)
        
        return context
