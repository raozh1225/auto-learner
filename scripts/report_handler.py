#!/usr/bin/env python3
"""
Report Handler - 报告处理模块
处理每日学习报告的加载、去重和过滤
"""

import glob
import json
import os
from typing import Dict, List, Any, Optional

from config import PATHS, QUALITY_THRESHOLDS
from logger import logger
from topic_manager import should_skip_topic, load_topics


def clean_empty_reports(
    output_dir: str,
    auto_delete: bool = False,
    min_results: int = 5
) -> int:
    """清理无搜索结果的空报告文件
    
    Args:
        output_dir: 输出目录
        auto_delete: 是否自动删除（默认False，只警告）
        min_results: 最小结果数量阈值
    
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
                if not data.get("results") or len(data.get("results", [])) < min_results:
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


def deduplicate_reports(reports: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """合并重复报告，保留结果最多的
    
    Args:
        reports: 报告列表
    
    Returns:
        去重后的报告列表
    """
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


def _filter_reports_by_smart_skip(
    reports_data: List[Dict[str, Any]],
    topics_data: Optional[Dict[str, Any]] = None,
    min_quality: Optional[float] = None,
    max_learn_count: Optional[int] = None,
    refresh_days: Optional[int] = None
) -> List[Dict[str, Any]]:
    """智能跳过逻辑（优化版）
    
    Args:
        reports_data: 报告数据列表
        topics_data: 主题数据（可选）
        min_quality: 最低质量阈值
        max_learn_count: 最大学习次数
        refresh_days: 刷新间隔天数
    
    Returns:
        过滤后的报告列表
    """
    min_quality = min_quality or QUALITY_THRESHOLDS.get("min_quality", 0.6)
    max_learn_count = max_learn_count or QUALITY_THRESHOLDS.get("max_learn_count", 3)
    refresh_days = refresh_days or QUALITY_THRESHOLDS.get("refresh_days", 30)
    
    if topics_data is None:
        topics_data = load_topics()
    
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
        }, min_quality=min_quality, max_learn_count=max_learn_count, refresh_days=refresh_days)
        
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


def prepare_reports_data(
    output_dir: Optional[str] = None,
    topics_file: Optional[str] = None,
    min_results: int = 10
) -> tuple:
    """准备和处理报告数据
    
    Args:
        output_dir: 输出目录（可选）
        topics_file: 主题文件路径（可选）
        min_results: 最小结果数量阈值
    
    Returns:
        (reports_data, topics_data) 元组
    """
    output_dir = output_dir or PATHS["output_dir"]
    topics_file = topics_file or os.path.join(PATHS["skill_dir"], "references", "topics.json")
    
    daily_files = glob.glob(os.path.join(output_dir, "daily_*", "*.json"))
    topics_data = load_topics()
    topic_skill_map = {t.get("name"): t.get("target_skill", "") for t in topics_data.get("topics", [])}
    
    reports_data = []
    skipped_empty = 0
    
    for f in daily_files:
        try:
            with open(f, 'r', encoding='utf-8') as fp:
                data = json.load(fp)
                results = data.get("results", [])
                if len(results) >= min_results:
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


def get_report_summary(json_file: str) -> Dict[str, Any]:
    """获取报告摘要信息
    
    Args:
        json_file: 报告文件路径
    
    Returns:
        包含报告统计信息的字典
    """
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        results = data.get("results", [])
        
        return {
            "file": json_file,
            "topic": data.get("topic", "Unknown"),
            "results_count": len(results),
            "keywords": data.get("keywords", []),
            "searched_at": data.get("searched_at", ""),
            "topic_id": data.get("topic_id", ""),
            "valid": len(results) >= 10
        }
    except Exception as e:
        return {
            "file": json_file,
            "error": str(e),
            "valid": False
        }


def list_all_reports(output_dir: Optional[str] = None) -> List[Dict[str, Any]]:
    """列出所有报告文件
    
    Args:
        output_dir: 输出目录（可选）
    
    Returns:
        报告摘要列表
    """
    output_dir = output_dir or PATHS["output_dir"]
    
    daily_dirs = sorted(glob.glob(os.path.join(output_dir, "daily_*")))
    
    all_reports = []
    for daily_dir in daily_dirs:
        date = os.path.basename(daily_dir)
        reports = []
        
        for f in glob.glob(os.path.join(daily_dir, "*.json")):
            summary = get_report_summary(f)
            summary["date"] = date
            reports.append(summary)
        
        all_reports.extend(reports)
    
    return all_reports
