#!/usr/bin/env python3
"""
Quality Integration - 质量保障集成模块 v4.2
将 quality_assurer.py 集成到主流程
"""

import os
import json
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime

from config import QUALITY_ASSURANCE, SOURCE_TRACKING, PATHS
from logger import logger


class QualityIntegration:
    """质量保障集成器 - 包装 quality_assurer 提供统一接口"""
    
    _instance: Optional['QualityIntegration'] = None
    _assurer: Optional[Any] = None
    
    def __new__(cls) -> 'QualityIntegration':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self) -> None:
        if getattr(self, '_initialized', False):
            return
        
        self._initialized = True
        self.enabled = QUALITY_ASSURANCE.get("enabled", True)
        self.source_tracking_enabled = SOURCE_TRACKING.get("enabled", True)
        
        if self.enabled:
            self._load_assurer()
        else:
            self._assurer = None
    
    def _load_assurer(self):
        """延迟加载 quality_assurer"""
        try:
            from quality_assurer import QualityAssurer, SourceTracker
            self._assurer = QualityAssurer()
            self._source_tracker = SourceTracker()
            logger.info("Quality Assurer loaded successfully")
        except ImportError as e:
            logger.warning(f"Failed to load Quality Assurer: {e}")
            self._assurer = None
    
    def assess_extraction_quality(self, extracted: Dict[str, Any]) -> Tuple[bool, float, List[str]]:
        """
        评估提取质量
        
        Args:
            extracted: 提取的知识字典
        
        Returns:
            (是否达标, 质量分数, 问题列表)
        """
        if self._assurer is None:
            return self._quick_quality_check(extracted)
        
        return self._assurer.assess_quality(extracted)
    
    def _quick_quality_check(self, extracted: Dict) -> Tuple[bool, float, List[str]]:
        """快速质量检查（不依赖 quality_assurer）"""
        issues = []
        score = 1.0
        
        concepts = extracted.get("concepts", [])
        practices = extracted.get("practices", [])
        
        if not concepts:
            issues.append("无核心概念")
            score -= 0.3
        elif len(concepts) < 3:
            issues.append(f"概念过少: {len(concepts)}")
            score -= 0.1
        
        if not practices:
            issues.append("无最佳实践")
            score -= 0.2
        elif len(practices) < 2:
            issues.append(f"实践过少: {len(practices)}")
            score -= 0.1
        
        total = len(concepts) + len(practices)
        if total < 5:
            issues.append(f"总条目过少: {total}")
            score -= 0.2
        
        passed = score >= 0.4
        return passed, max(0.0, score), issues
    
    def should_refine(self, quality_score: float) -> bool:
        """判断是否需要重炼"""
        threshold = QUALITY_ASSURANCE.get("refine_threshold", 0.6)
        return quality_score < threshold and QUALITY_ASSURANCE.get("auto_refine", True)
    
    def get_max_retries(self) -> int:
        """获取最大重试次数"""
        return QUALITY_ASSURANCE.get("max_refine_attempts", 3)
    
    def add_source_tracking(self, extracted: Dict[str, Any], sources: List[Dict[str, Any]], 
                           quality_score: float) -> Dict:
        """
        添加来源追踪信息
        
        Args:
            extracted: 提取的知识
            sources: 搜索结果来源
            quality_score: 质量分数
        
        Returns:
            添加来源追踪后的知识字典
        """
        if not self.source_tracking_enabled or not sources:
            return extracted
        
        result = {**extracted}
        
        meta_sources = []
        for s in sources[:SOURCE_TRACKING.get("max_sources_per_entity", 5)]:
            url = s.get("url", "")
            title = s.get("title", "")
            if url:
                meta_sources.append({
                    "url": url,
                    "title": title[:100] if title else "",
                    "tracked_at": datetime.now().isoformat(),
                    "quality_score": quality_score
                })
        
        result["_meta"] = {
            "extracted_at": datetime.now().isoformat(),
            "quality_score": quality_score,
            "sources": meta_sources,
            "source_tracking_enabled": True
        }
        
        return result
    
    def get_quality_stats(self) -> Dict[str, Any]:
        """获取质量统计"""
        if self._assurer is None:
            return {"enabled": False, "message": "Quality Assurer not loaded"}
        
        return {
            "enabled": True,
            **self._assurer.get_stats()
        }
    
    def reset_stats(self):
        """重置统计"""
        if self._assurer:
            self._assurer.reset_stats()


def get_quality_integration() -> QualityIntegration:
    """获取质量集成单例"""
    return QualityIntegration()


def assess_and_track(extracted: Dict[str, Any], sources: Optional[List[Dict[str, Any]]] = None) -> Tuple[Dict[str, Any], float, bool]:
    """
    评估质量并添加来源追踪的便捷函数
    
    Args:
        extracted: 提取的知识
        sources: 可选的来源列表
    
    Returns:
        (处理后的知识, 质量分数, 是否达标)
    """
    qi = get_quality_integration()
    
    passed, score, issues = qi.assess_extraction_quality(extracted)
    
    if issues:
        for issue in issues:
            logger.debug(f"Quality issue: {issue}")
    
    if sources and qi.source_tracking_enabled:
        extracted = qi.add_source_tracking(extracted, sources, score)
    
    return extracted, score, passed


if __name__ == "__main__":
    qi = get_quality_integration()
    
    test_cases = [
        {"concepts": ["A", "B", "C"], "practices": ["X", "Y"]},
        {"concepts": ["A"], "practices": []},
        {"concepts": [], "practices": []},
    ]
    
    for i, case in enumerate(test_cases):
        passed, score, issues = qi.assess_extraction_quality(case)
        print(f"Test {i + 1}: passed={passed}, score={score:.2f}, issues={issues}")
