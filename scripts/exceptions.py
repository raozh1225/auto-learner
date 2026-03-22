#!/usr/bin/env python3
"""
Auto-Learner 异常定义
定义项目专用的异常类型，便于错误分类和处理
"""

from typing import Optional, Any


class AutoLearnerError(Exception):
    """Auto-Learner 基础异常类"""
    
    def __init__(self, message: str, details: Optional[Any] = None):
        super().__init__(message)
        self.message = message
        self.details = details
    
    def __str__(self) -> str:
        if self.details:
            return f"{self.message}: {self.details}"
        return self.message


class ConfigurationError(AutoLearnerError):
    """配置错误"""
    pass


class ValidationError(AutoLearnerError):
    """数据验证错误"""
    pass


class NetworkError(AutoLearnerError):
    """网络请求错误"""
    pass


class LLMError(AutoLearnerError):
    """LLM 调用错误"""
    pass


class LLMRateLimitError(LLMError):
    """LLM 限流错误"""
    pass


class LLMTimeoutError(LLMError):
    """LLM 超时错误"""
    pass


class SearchError(AutoLearnerError):
    """搜索错误"""
    pass


class ExtractionError(AutoLearnerError):
    """知识提取错误"""
    pass


class GraphError(AutoLearnerError):
    """知识图谱操作错误"""
    pass


class CacheError(AutoLearnerError):
    """缓存操作错误"""
    pass


class SkillError(AutoLearnerError):
    """Skill 生成错误"""
    pass


class ResourceNotFoundError(AutoLearnerError):
    """资源未找到错误"""
    pass


class CircuitBreakerOpenError(AutoLearnerError):
    """熔断器开启错误"""
    pass
