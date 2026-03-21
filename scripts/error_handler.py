#!/usr/bin/env python3
"""
Error Handler - 统一错误处理模块 v4.2

提供统一的异常类和错误处理装饰器
"""

import os
import traceback
import functools
from typing import Callable, Any, Optional, Dict, Type
from datetime import datetime

from logger import logger


class AutoLearnerError(Exception):
    """基础异常类"""
    
    def __init__(self, message: str, code: str = "UNKNOWN", details: Optional[Dict] = None):
        self.message = message
        self.code = code
        self.details = details or {}
        self.timestamp = datetime.now().isoformat()
        super().__init__(self.message)
    
    def __str__(self):
        return f"[{self.code}] {self.message}"


class ConfigError(AutoLearnerError):
    """配置错误"""
    pass


class LLMError(AutoLearnerError):
    """LLM 调用错误"""
    pass


class SearchError(AutoLearnerError):
    """搜索错误"""
    pass


class ExtractionError(AutoLearnerError):
    """知识提取错误"""
    pass


class KnowledgeGraphError(AutoLearnerError):
    """知识图谱错误"""
    pass


class SkillGenerationError(AutoLearnerError):
    """技能生成错误"""
    pass


class NetworkError(AutoLearnerError):
    """网络错误"""
    pass


class FileError(AutoLearnerError):
    """文件操作错误"""
    pass


class ValidationError(AutoLearnerError):
    """验证错误"""
    pass


def error_handler(
    default_return: Any = None,
    log_traceback: bool = True,
    raise_error: bool = False,
    error_codes: Optional[Dict[Type[Exception], str]] = None
) -> Callable:
    """
    错误处理装饰器
    
    Args:
        default_return: 默认返回值（出错时）
        log_traceback: 是否记录完整堆栈
        raise_error: 是否重新抛出异常
        error_codes: 异常类型到错误码的映射
    
    Usage:
        @error_handler(default_return={}, log_traceback=True)
        def my_function():
            ...
    """
    error_codes = error_codes or {}
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except AutoLearnerError as e:
                if raise_error:
                    raise
                _log_error(func, e, log_traceback)
                return default_return
            except Exception as e:
                error_code = error_codes.get(type(e), "UNKNOWN_ERROR")
                ae = AutoLearnerError(
                    message=str(e),
                    code=error_code,
                    details={"function": func.__name__, "args": str(args)[:100]}
                )
                if raise_error:
                    raise ae from e
                _log_error(func, ae, log_traceback)
                return default_return
        
        return wrapper
    return decorator


def _log_error(func: Callable, error: AutoLearnerError, log_traceback: bool):
    """记录错误"""
    error_info = f"[{error.code}] {error.message}"
    logger.error(f"Error in {func.__name__}: {error_info}")
    
    if log_traceback:
        logger.debug(f"Traceback: {traceback.format_exc()}")
    
    if error.details:
        logger.debug(f"Details: {error.details}")


def retry_on_error(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
) -> Callable:
    """
    重试装饰器
    
    Args:
        max_retries: 最大重试次数
        delay: 初始延迟（秒）
        backoff: 退避系数
        exceptions: 需要重试的异常类型
    
    Usage:
        @retry_on_error(max_retries=3, delay=1.0)
        def my_function():
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            current_delay = delay
            last_error = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_error = e
                    if attempt < max_retries:
                        import time
                        time.sleep(current_delay)
                        current_delay *= backoff
                        logger.warning(
                            f"Retry {attempt + 1}/{max_retries} for {func.__name__}: {str(e)}"
                        )
                    else:
                        logger.error(f"All retries failed for {func.__name__}")
            
            if last_error:
                raise last_error
        
        return wrapper
    return decorator


def validate_input(
    validators: Optional[Dict[str, Callable]] = None,
    raise_error: bool = True
) -> Callable:
    """
    输入验证装饰器
    
    Args:
        validators: 参数名到验证函数的映射
        raise_error: 是否抛出验证错误
    
    Usage:
        @validate_input({
            'name': lambda x: len(x) > 0,
            'age': lambda x: 0 <= x <= 150
        })
        def my_function(name, age):
            ...
    """
    validators = validators or {}
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            import inspect
            sig = inspect.signature(func)
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            
            for param_name, validator in validators.items():
                if param_name in bound.arguments:
                    value = bound.arguments[param_name]
                    if not validator(value):
                        error_msg = f"Validation failed for '{param_name}': {value}"
                        if raise_error:
                            raise ValidationError(error_msg, code="VALIDATION_ERROR")
                        else:
                            logger.warning(error_msg)
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def log_execution(
    log_args: bool = False,
    log_result: bool = False
) -> Callable:
    """
    执行日志装饰器
    
    Args:
        log_args: 是否记录参数
        log_result: 是否记录结果
    
    Usage:
        @log_execution(log_args=True, log_result=True)
        def my_function(x, y):
            return x + y
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            func_name = func.__name__
            logger.info(f"Executing {func_name}...")
            
            if log_args and args:
                logger.debug(f"Args: {str(args)[:200]}")
            if log_args and kwargs:
                logger.debug(f"Kwargs: {str(kwargs)[:200]}")
            
            start = datetime.now()
            try:
                result = func(*args, **kwargs)
                elapsed = (datetime.now() - start).total_seconds()
                log(f"Completed {func_name} in {elapsed:.2f}s")
                
                if log_result:
                    debug(f"Result: {str(result)[:200]}")
                
                return result
            except Exception as e:
                elapsed = (datetime.now() - start).total_seconds()
                logger.error(f"Failed {func_name} after {elapsed:.2f}s: {str(e)}")
                raise
        
        return wrapper
    return decorator


class ErrorContext:
    """错误上下文管理器"""
    
    def __init__(self, operation: str, reraise: bool = True):
        self.operation = operation
        self.reraise = reraise
        self.error = None
    
    def __enter__(self):
        logger.debug(f"Starting: {self.operation}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.error = exc_val
            error_msg = f"Failed {self.operation}: {str(exc_val)}"
            logger.error(error_msg)
            if exc_tb:
                logger.debug(f"Traceback: {traceback.format_tb(exc_tb)}")
            
            return not self.reraise
        
        logger.debug(f"Completed: {self.operation}")
        return True


if __name__ == "__main__":
    print("=" * 60)
    print("Error Handler Module Test")
    print("=" * 60)
    
    @error_handler(default_return={}, log_traceback=True)
    @retry_on_error(max_retries=2, delay=0.1)
    def test_function(should_fail: bool = False):
        if should_fail:
            raise ValueError("Test error")
        return {"success": True, "data": "test"}
    
    result1 = test_function(should_fail=False)
    print(f"Test 1 (success): {result1}")
    
    result2 = test_function(should_fail=True)
    print(f"Test 2 (fail): {result2}")
    
    print("=" * 60)
    print("Error Handler module loaded successfully")
    print("=" * 60)
