#!/usr/bin/env python3
"""
类型定义模块 - 统一项目中的数据类型定义
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum


@dataclass
class ExtractionResult:
    """知识提取结果 - 统一的数据结构"""
    success: bool
    data: Dict[str, Any] = field(default_factory=dict)
    quality_score: float = 0.0
    sources_count: int = 0
    errors: List[str] = field(default_factory=list)
    from_cache: bool = False
    topic: str = ""
    status: str = "success"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "success": self.success,
            "extracted": self.data,
            "quality_score": self.quality_score,
            "sources_count": self.sources_count,
            "error": "; ".join(self.errors) if self.errors else "",
            "from_cache": self.from_cache,
            "topic": self.topic,
            "status": self.status
        }


@dataclass
class QualityResult:
    """质量评估结果"""
    passed: bool
    score: float
    issues: List[str] = field(default_factory=list)
    cleaned: Optional[Dict[str, Any]] = None
    
    def to_tuple(self) -> Tuple[bool, float, List[str]]:
        """转换为元组格式"""
        return (self.passed, self.score, self.issues)


@dataclass
class ProcessingResult:
    """处理结果 - 用于单个报告处理"""
    file: str
    status: str  # success, skipped, error
    knowledge: Dict[str, Any] = field(default_factory=dict)
    extracted: Dict[str, Any] = field(default_factory=dict)
    quality_score: float = 0.0
    reason: str = ""
    topic: str = ""
    from_cache: bool = False


class ProcessStatus(Enum):
    """处理状态枚举"""
    SUCCESS = "success"
    SKIPPED = "skipped"
    ERROR = "error"
    CACHED = "cached"


# 类型别名
JsonDict = Dict[str, Any]
TopicList = List[JsonDict]
ExtractedKnowledge = Dict[str, List[str]]


def create_extraction_result(
    success: bool,
    data: Optional[Dict[str, Any]] = None,
    quality_score: float = 0.0,
    sources_count: int = 0,
    errors: Optional[List[str]] = None,
    from_cache: bool = False,
    topic: str = ""
) -> ExtractionResult:
    """创建提取结果的工厂函数"""
    status = "success" if success else ("skipped" if errors and any("skip" in e.lower() for e in errors) else "error")
    
    return ExtractionResult(
        success=success,
        data=data or {},
        quality_score=quality_score,
        sources_count=sources_count,
        errors=errors or [],
        from_cache=from_cache,
        topic=topic,
        status=status
    )


def create_processing_result(
    file: str,
    status: str,
    knowledge: Optional[Dict[str, Any]] = None,
    extracted: Optional[Dict[str, Any]] = None,
    quality_score: float = 0.0,
    reason: str = "",
    topic: str = "",
    from_cache: bool = False
) -> ProcessingResult:
    """创建处理结果的工厂函数"""
    return ProcessingResult(
        file=file,
        status=status,
        knowledge=knowledge or {},
        extracted=extracted or {},
        quality_score=quality_score,
        reason=reason,
        topic=topic,
        from_cache=from_cache
    )
