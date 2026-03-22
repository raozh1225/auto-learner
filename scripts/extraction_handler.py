#!/usr/bin/env python3
"""
Extraction Handler - 提取处理模块
处理 LLM 知识提取的核心逻辑
支持全文提取，增强内容深度
"""

import json
import os
import re
import threading
from collections import deque
from datetime import datetime
from typing import Dict, List, Any, Optional

from config import PATHS, FULL_CONTENT_EXTRACTION, translate_query
from logger import logger, log_step
from llm_client import get_llm_client
from quality_integration import get_quality_integration, assess_and_track
from quality_engine import calculate_quality_score, get_quality_engine

FULL_CONTENT_ENABLED = FULL_CONTENT_EXTRACTION.get("enabled", True)
FULL_CONTENT_MAX_CHARS = FULL_CONTENT_EXTRACTION.get("max_chars_per_result", 5000)
FULL_CONTENT_MAX_RESULTS = FULL_CONTENT_EXTRACTION.get("max_results", 10)


def create_extraction_result(
    success: bool,
    extracted: Optional[Dict] = None,
    quality_score: float = 0.0,
    sources_count: int = 0,
    error: str = "",
    from_cache: bool = False,
    topic: str = ""
) -> Dict[str, Any]:
    """统一创建提取结果
    
    确保所有返回路径返回一致的数据结构
    
    Args:
        success: 是否成功
        extracted: 提取的知识
        quality_score: 质量分数
        sources_count: 来源数量
        error: 错误信息
        from_cache: 是否来自缓存
        topic: 主题名称
    
    Returns:
        统一结构的字典
    """
    return {
        "success": success,
        "extracted": extracted or {},
        "quality_score": quality_score,
        "sources_count": sources_count,
        "error": error,
        "from_cache": from_cache,
        "topic": topic,
        "status": "success" if success else ("skipped" if "skip" in error.lower() else "error")
    }


class GraphWriteBuffer:
    """Graph写入缓冲 - 减少并发写入锁竞争"""
    
    def __init__(self, graph, batch_size: int = 10):
        self.graph = graph
        self.buffer: deque = deque()
        self.batch_size = batch_size
        self.lock = threading.Lock()
        self._pending_count = 0
    
    def add(self, knowledge: Dict) -> None:
        """添加知识到缓冲"""
        with self.lock:
            self.buffer.append(knowledge)
            self._pending_count += 1
            
            if len(self.buffer) >= self.batch_size:
                self._flush_unlocked()
    
    def _flush_unlocked(self) -> None:
        """内部flush方法（必须在持有锁时调用）"""
        while self.buffer:
            kb = self.buffer.popleft()
            try:
                self.graph.merge_knowledge(kb)
            except Exception as e:
                logger.error(f"Graph缓冲写入失败: {e}")
    
    def flush(self) -> int:
        """刷新缓冲并返回处理数量"""
        with self.lock:
            count = len(self.buffer)
            self._flush_unlocked()
            return count
    
    @property
    def pending(self) -> int:
        """待处理数量"""
        with self.lock:
            return len(self.buffer)


def clean_search_query(query: str) -> str:
    """清理搜索关键字，移除年份等时效性词汇
    
    Args:
        query: 原始搜索关键字
    
    Returns:
        清理后的搜索关键字
    """
    query = re.sub(r'\b(19|20)\d{2}\b', '', query)
    query = re.sub(r'\b(latest|newest|current)\b', '', query, flags=re.IGNORECASE)
    query = ' '.join(query.split())
    return query.strip()


def _normalize_keys(extracted: Dict[str, Any]) -> Dict[str, Any]:
    """标准化键名"""
    mapping = {
        "core_concepts": "concepts",
        "best_practices": "practices",
    }
    
    normalized = {}
    for key, value in extracted.items():
        new_key = mapping.get(key, key)
        if isinstance(value, list):
            normalized[new_key] = value
        elif value:
            normalized[new_key] = [str(value)]
        else:
            normalized[new_key] = []
    
    for key in ["concepts", "practices", "templates", "checklists", "patterns"]:
        if key not in normalized:
            normalized[key] = []
    
    return normalized


def _prepare_full_content(results: List[Dict[str, Any]]) -> tuple:
    """准备全文内容
    
    Args:
        results: 搜索结果列表
    
    Returns:
        (content_parts, sources_for_tracking) 元组
    """
    try:
        from full_content_extractor import get_extractor, merge_extracted_content
        
        extractor = get_extractor()
        
        urls = [r.get("url", "") for r in results if r.get("url")]
        logger.info(f"开始全文提取: {len(urls)} 个URL")
        
        extracted = extractor.batch_extract(urls, max_results=FULL_CONTENT_MAX_RESULTS)
        logger.info(f"全文提取完成: {len(extracted)} 个成功")
        
        max_chars = FULL_CONTENT_MAX_CHARS * FULL_CONTENT_MAX_RESULTS
        combined = merge_extracted_content(results, extracted, max_chars=max_chars)
        
        sources_for_tracking = []
        for r in results[:FULL_CONTENT_MAX_RESULTS]:
            url = r.get("url", "")
            title = r.get("title", "")
            if url:
                sources_for_tracking.append({"url": url, "title": title})
        
        content_parts = [combined]
        
        return content_parts, sources_for_tracking
        
    except ImportError:
        logger.warning("全文提取模块不可用，回退到搜索摘要模式")
        content_parts = []
        sources_for_tracking = []
        for i, r in enumerate(results[:8]):
            title = r.get("title", "")[:80]
            content = r.get("content", "")[:FULL_CONTENT_MAX_CHARS]
            url = r.get("url", "")
            if content:
                content_parts.append(f"[来源{i+1}] {title}: {content}...")
                if url:
                    sources_for_tracking.append({"url": url, "title": title})
        return content_parts, sources_for_tracking
    except Exception as e:
        logger.error(f"全文提取失败: {e}，回退到搜索摘要模式")
        content_parts = []
        sources_for_tracking = []
        for i, r in enumerate(results[:8]):
            title = r.get("title", "")[:80]
            content = r.get("content", "")[:FULL_CONTENT_MAX_CHARS]
            url = r.get("url", "")
            if content:
                content_parts.append(f"[来源{i+1}] {title}: {content}...")
                if url:
                    sources_for_tracking.append({"url": url, "title": title})
        return content_parts, sources_for_tracking


def _validate_extracted(data: Dict[str, Any]) -> bool:
    """验证提取的数据是否有效"""
    if not isinstance(data, dict):
        return False
    valid_keys = ["concepts", "core_concepts", "practices", "best_practices", 
                  "templates", "checklists", "patterns"]
    return any(k in data for k in valid_keys)


def normalize_extracted_for_graph(extracted: Dict[str, Any]) -> Dict[str, Any]:
    """标准化提取结果，兼容新旧格式
    
    确保输出兼容知识图谱的字符串数组格式，
    同时保留结构化信息
    """
    normalized = {
        "concepts": [],
        "practices": [],
        "templates": [],
        "checklists": [],
        "patterns": [],
        "_structured_concepts": [],
        "_structured_practices": []
    }
    
    # 处理concepts
    concepts = extracted.get("concepts", [])
    for c in concepts:
        if isinstance(c, dict):
            name = c.get("name", "")
            if name:
                normalized["concepts"].append(name)
                normalized["_structured_concepts"].append(c)
        elif isinstance(c, str) and c:
            normalized["concepts"].append(c)
    
    # 处理practices
    practices = extracted.get("practices", [])
    for p in practices:
        if isinstance(p, dict):
            name = p.get("name", "")
            if name:
                normalized["practices"].append(name)
                normalized["_structured_practices"].append(p)
        elif isinstance(p, str) and p:
            normalized["practices"].append(p)
    
    # 处理templates
    templates = extracted.get("templates", [])
    for t in templates:
        if isinstance(t, dict):
            name = t.get("name", "")
            if name:
                normalized["templates"].append(name)
        elif isinstance(t, str) and t:
            normalized["templates"].append(t)
    
    # 处理checklists
    checklists = extracted.get("checklists", [])
    for c in checklists:
        if isinstance(c, dict):
            name = c.get("item", c.get("name", ""))
            if name:
                normalized["checklists"].append(name)
        elif isinstance(c, str) and c:
            normalized["checklists"].append(c)
    
    # 处理patterns
    patterns = extracted.get("patterns", [])
    for p in patterns:
        if isinstance(p, dict):
            name = p.get("name", "")
            if name:
                normalized["patterns"].append(name)
        elif isinstance(p, str) and p:
            normalized["patterns"].append(p)
    
    return normalized


def _extract_with_llm_fallback(content: str, topic: str) -> Dict[str, Any]:
    """回退的 LLM 提取方法（不使用 JSON Schema）"""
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
                    if total_items >= 1:
                        return {"success": True, "extracted": normalized}
            except json.JSONDecodeError:
                continue
        
        return {"success": False, "error": "No valid JSON found"}
        
    except Exception as e:
        return {"success": False, "error": str(e)}


def extract_with_llm(
    results: List[Dict[str, Any]],
    topic: str,
    date: str = "",
    use_cache: bool = True,
    category: str = "",
    cache_manager: Optional[Any] = None,
    use_full_content: Optional[bool] = None
) -> Dict[str, Any]:
    """使用 LLM 从搜索结果中提取知识（JSON Schema 模式）+ 质量追踪
    
    Args:
        results: 搜索结果列表
        topic: 主题名称
        date: 日期标识（用于缓存key）
        use_cache: 是否使用缓存
        category: 类别名称，用于领域约束
        cache_manager: 缓存管理器实例（可选）
        use_full_content: 是否使用全文提取（默认使用配置值）
    
    Returns:
        包含 success, extracted, quality_score, from_cache 的字典
    """
    from cache_manager import get_cached_extraction, save_extraction_cache
    
    if not results:
        return create_extraction_result(False, error="No results", topic=topic)
    
    if use_cache:
        cached = get_cached_extraction(topic, date, use_cache=True)
        if cached:
            logger.info(f"使用缓存: {topic}")
            normalized = _normalize_keys(cached)
            return create_extraction_result(
                True, 
                extracted=normalized, 
                quality_score=calculate_quality_score(normalized),
                from_cache=True,
                topic=topic
            )
    
    effective_full_content = use_full_content if use_full_content is not None else FULL_CONTENT_ENABLED
    
    content_parts = []
    sources_for_tracking = []
    
    if effective_full_content:
        content_parts, sources_for_tracking = _prepare_full_content(results)
    else:
        for i, r in enumerate(results[:8]):
            title = r.get("title", "")[:80]
            content = r.get("content", "")[:FULL_CONTENT_MAX_CHARS]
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
            quality_score = calculate_quality_score(extracted)
            
            if quality_score >= 0.4:
                extracted_with_tracking, _, _ = assess_and_track(extracted, sources_for_tracking)
                normalized = normalize_extracted_for_graph(extracted_with_tracking)
                save_extraction_cache(topic, normalized, date)
                return create_extraction_result(
                    True, 
                    extracted=normalized, 
                    quality_score=quality_score,
                    sources_count=len(sources_for_tracking),
                    topic=topic
                )
            else:
                logger.warning(f"提取质量过低 (score={quality_score:.2f})，不保存")
                return create_extraction_result(
                    False, 
                    quality_score=quality_score,
                    error=f"Low quality score: {quality_score:.2f}", 
                    topic=topic
                )
        else:
            logger.warning("JSON Schema 模式失败，尝试普通模式")
            fallback_result = _extract_with_llm_fallback(combined, topic)
            if fallback_result.get("success"):
                save_extraction_cache(topic, fallback_result.get("extracted", {}), date)
                fallback_extracted = fallback_result.get("extracted", {})
                fallback_with_tracking, _, _ = assess_and_track(fallback_extracted, sources_for_tracking)
                return create_extraction_result(
                    True,
                    extracted=fallback_with_tracking,
                    quality_score=calculate_quality_score(fallback_with_tracking),
                    sources_count=len(sources_for_tracking),
                    topic=topic
                )
            return create_extraction_result(False, error=fallback_result.get("error", "Fallback failed"), topic=topic)
            
    except Exception as e:
        logger.error(f"LLM提取失败: {e}")
        return create_extraction_result(False, error=str(e), topic=topic)


def parse_daily_report(json_file: str) -> Dict[str, Any]:
    """解析每日学习报告 JSON"""
    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    topic = data.get("topic", "Unknown")
    results = data.get("results", [])
    keywords = data.get("keywords", [])
    
    topic_id = data.get("topic_id", "")
    if not topic_id:
        topic_id = topic.replace(" ", "-").replace("/", "-").lower()
    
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


def process_single_report(
    json_file: str,
    force: bool = False,
    use_cache: bool = True,
    date: str = "",
    target_skill: str = "",
    topic_manager = None,
    cache_manager = None
) -> Dict[str, Any]:
    """处理单个报告
    
    Args:
        json_file: 报告文件路径
        force: 是否强制更新已有主题
        use_cache: 是否使用缓存
        date: 日期标识（用于缓存key）
        target_skill: 目标技能（用于分类）
        topic_manager: 主题管理器实例（可选）
        cache_manager: 缓存管理器实例（可选）
    
    Returns:
        处理结果字典
    """
    if topic_manager is None:
        from topic_manager import categorize_by_topic
        _categorize = categorize_by_topic
    else:
        _categorize = topic_manager.categorize_by_topic
    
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
        
        category = _categorize(topic, target_skill)
        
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
                "category": _categorize(topic, target_skill),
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


def process_daily_reports_with_llm(
    reports_data: List[Dict[str, Any]],
    force: bool = False,
    max_workers: int = 4,
    use_cache: bool = True,
    graph_file: Optional[str] = None,
    topic_manager_instance: Optional[Any] = None
) -> tuple:
    """使用 LLM 处理每日报告（并行）
    
    Args:
        reports_data: 报告数据列表
        force: 是否强制更新已有主题
        max_workers: 并行工作线程数
        use_cache: 是否使用缓存
        graph_file: 知识图谱文件路径
        topic_manager_instance: 主题管理器实例（可选）
    
    Returns:
        (知识图谱, 主题质量映射)
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import time
    
    log_step("Step 1: 使用LLM提取知识", "start")
    
    from topic_manager import categorize_by_topic, increment_topic_count
    
    if topic_manager_instance:
        _categorize = topic_manager_instance.categorize_by_topic
    else:
        _categorize = categorize_by_topic
    
    graph_file = graph_file or PATHS["graph_file"]
    
    from knowledge_graph import KnowledgeGraph
    graph = KnowledgeGraph(graph_file)
    write_buffer = GraphWriteBuffer(graph, batch_size=10)
    
    daily_files = [r["file"] for r in reports_data]
    dates_map = {r["file"]: r.get("date", "") for r in reports_data}
    skills_map = {r["file"]: r.get("target_skill", "") for r in reports_data}
    logger.info(f"处理 {len(daily_files)} 份报告")
    
    results = []
    topic_quality_map = {}
    start_time = time.time()
    completed = 0
    total = len(daily_files)
    success_count = 0
    failed_count = 0
    cached_count = 0
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {}
        for f in daily_files:
            date = dates_map.get(f, "")
            skill = skills_map.get(f, "")
            futures[executor.submit(process_single_report, f, force, use_cache, date, skill)] = f
        
        for future in as_completed(futures):
            try:
                result = future.result()
            except Exception as e:
                failed_count += 1
                logger.error(f"处理异常: {futures[future]} - {str(e)}")
                continue
            
            results.append(result)
            completed += 1
            
            elapsed = time.time() - start_time
            avg_time = elapsed / completed if completed > 0 else 0
            remaining = (total - completed) * avg_time
            
            from datetime import timedelta
            remaining_str = str(timedelta(seconds=int(remaining))) if remaining > 0 else "0s"
            
            progress = f"{completed}/{total}"
            logger.info(f"进度: {progress} | 预计剩余: {remaining_str}")
            
            if result["status"] == "success":
                success_count += 1
                if result.get("from_cache"):
                    cached_count += 1
                    logger.info(f"[缓存] {result.get('topic')}")
                else:
                    ext = result.get("extracted", {})
                    logger.info(f"[新提取] concepts={len(ext.get('concepts',[]))}, practices={len(ext.get('practices',[]))}")
                
                knowledge = result.get("knowledge", {})
                
                if force:
                    category = knowledge.get("category", "")
                    topic_id = knowledge.get("topic", {}).get("id", "")
                    if category and topic_id:
                        if category in graph.data["categories"]:
                            graph.data["categories"][category]["topics"] = [
                                t for t in graph.data["categories"][category]["topics"] 
                                if t.get("id") != topic_id
                            ]
                            logger.info(f"[Force] 已移除旧主题: {topic_id}")
                
                write_buffer.add(knowledge)
                
                topic_result = result.get("topic", "")
                extracted = result.get("extracted", {})
                quality = calculate_quality_score(extracted)
                topic_quality_map[topic_result] = quality
                
                increment_topic_count(topic_result, quality)
            
            elif result["status"] == "skipped":
                logger.warning(f"跳过: {result.get('reason')} - {result.get('topic')}")
            else:
                failed_count += 1
                logger.error(f"失败: {result.get('reason')} - {result.get('topic', 'unknown')}")
            
            if completed > 0 and completed % 50 == 0:
                flushed = write_buffer.flush()
                graph.save()
                logger.info(f"[增量保存] 已处理 {completed}/{total} 份报告 (刷新{flushed}条)")
    
    write_buffer.flush()
    graph.save()
    
    summary = graph.get_summary()
    logger.info(f"处理完成: 成功{success_count}/{len(daily_files)}, 失败{failed_count}, 缓存{cached_count}")
    logger.info(f"分类: {summary['categories']}, 模板: {summary['templates']}, 模式: {summary['patterns']}")
    
    return graph, topic_quality_map
