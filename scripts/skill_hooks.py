#!/usr/bin/env python3
"""
Skill Hooks - Skill 调用钩子模块 v4.2
提供 Skill 调用时的钩子接口，用于反馈收集
"""

import os
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime
from functools import wraps

from config import FEEDBACK_LOOP, PATHS
from logger import logger


class SkillHooks:
    """Skill 钩子管理器"""
    
    _instance = None
    _collector = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if getattr(self, '_initialized', False):
            return
        
        self._initialized = True
        self.enabled = FEEDBACK_LOOP.get("enabled", True)
        self.collect_usage = FEEDBACK_LOOP.get("collect_usage", True)
        self.collect_rating = FEEDBACK_LOOP.get("collect_rating", True)
        
        if self.enabled:
            self._init_collector()
    
    def _init_collector(self):
        """初始化反馈收集器"""
        try:
            from feedback_loop import FeedbackLoop
            storage_file = FEEDBACK_LOOP.get("feedback_storage_file", 
                os.path.join(PATHS["output_dir"], "feedback_data.json"))
            self._collector = FeedbackLoop(storage_file)
            logger.info("Feedback loop initialized")
        except ImportError as e:
            logger.warning(f"Failed to load FeedbackLoop: {e}")
            self._collector = None
    
    def record_knowledge_usage(self, skill_id: str, knowledge_id: str, 
                             knowledge_type: str, success: bool = True,
                             user_rating: int = None, feedback: str = "",
                             context: str = ""):
        """
        记录知识使用
        
        Args:
            skill_id: 技能 ID
            knowledge_id: 知识 ID
            knowledge_type: 知识类型 (concept/practice/template)
            success: 使用是否成功
            user_rating: 用户评分 (1-5)
            feedback: 用户反馈文本
            context: 使用场景
        """
        if not self.enabled or not self.collect_usage or self._collector is None:
            return
        
        self._collector.record(
            skill_id=skill_id,
            knowledge_id=knowledge_id,
            knowledge_type=knowledge_type,
            success=success,
            user_rating=user_rating,
            feedback=feedback,
            context=context
        )
    
    def record_skill_invocation(self, skill_id: str, topic: str, 
                               duration_ms: int = None, success: bool = True):
        """
        记录 Skill 调用
        
        Args:
            skill_id: 技能 ID
            topic: 查询主题
            duration_ms: 调用耗时（毫秒）
            success: 调用是否成功
        """
        if not self.enabled or self._collector is None:
            return
        
        self._collector.record_skill_invocation(skill_id, topic, duration_ms, success)
    
    def get_low_confidence_knowledge(self, min_uses: int = 3) -> List[Dict]:
        """
        获取低置信度知识列表
        
        Args:
            min_uses: 最少使用次数
        
        Returns:
            低置信度知识列表
        """
        if self._collector is None:
            return []
        
        return self._collector.analyzer.get_low_confidence_knowledge(min_uses)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取反馈统计"""
        if self._collector is None:
            return {"enabled": False}
        
        return {
            "enabled": True,
            "feedback_cache_size": len(self._collector.feedback_cache)
        }
    
    def get_usage_trends(self, days: int = 7) -> Dict[str, Any]:
        """获取使用趋势"""
        if self._collector is None:
            return {}
        
        return {"message": "Use collector.collector.get_usage_trends()"}


def get_skill_hooks() -> SkillHooks:
    """获取 SkillHooks 单例"""
    return SkillHooks()


def hook_knowledge_usage(skill_id: str, knowledge_id: str, knowledge_type: str):
    """知识使用钩子装饰器
    
    用法:
        @hook_knowledge_usage("api-design", "rest-api", "concept")
        def process_query(query):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            hooks = get_skill_hooks()
            hooks.record_knowledge_usage(
                skill_id=skill_id,
                knowledge_id=knowledge_id,
                knowledge_type=knowledge_type,
                success=True
            )
            return result
        return wrapper
    return decorator


def hook_skill_invocation(skill_id: str):
    """Skill 调用钩子装饰器
    
    用法:
        @hook_skill_invocation("api-design")
        def handle_api_query(query):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = datetime.now()
            try:
                result = func(*args, **kwargs)
                duration = int((datetime.now() - start).total_seconds() * 1000)
                hooks = get_skill_hooks()
                hooks.record_skill_invocation(skill_id, "", duration, True)
                return result
            except Exception as e:
                duration = int((datetime.now() - start).total_seconds() * 1000)
                hooks = get_skill_hooks()
                hooks.record_skill_invocation(skill_id, "", duration, False)
                raise
        return wrapper
    return decorator


if __name__ == "__main__":
    hooks = get_skill_hooks()
    print(f"[OK] SkillHooks initialized: enabled={hooks.enabled}")
    
    hooks.record_knowledge_usage("test-skill", "test-knowledge", "concept", True)
    print(f"[OK] Usage recorded")
    
    stats = hooks.get_stats()
    print(f"[OK] Stats: {stats}")
