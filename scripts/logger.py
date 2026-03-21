#!/usr/bin/env python3
"""
日志模块
统一管理日志输出
"""

import logging
import os
import re
import sys
from datetime import datetime

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

from config import LOGGING, PATHS

SENSITIVE_PATTERNS = [
    (r'(api[_-]?key["\']?\s*[:=]\s*["\']?)([a-zA-Z0-9_\-:]+)', r'\1[REDACTED]'),
    (r'(password["\']?\s*[:=]\s*["\']?)([^"\'\s,]+)', r'\1[REDACTED]'),
    (r'(token["\']?\s*[:=]\s*["\']?)([a-zA-Z0-9_\-.]+)', r'\1[REDACTED]'),
    (r'(secret["\']?\s*[:=]\s*["\']?)([^"\'\s,]+)', r'\1[REDACTED]'),
    (r'(bearer\s+)([a-zA-Z0-9_\-.]+)', r'\1[REDACTED]'),
]


def sanitize_log_message(message: str) -> str:
    """脱敏日志消息中的敏感信息"""
    if not isinstance(message, str):
        message = str(message)
    
    for pattern, replacement in SENSITIVE_PATTERNS:
        message = re.sub(pattern, replacement, message, flags=re.IGNORECASE)
    
    return message


def log_safe(logger_method, message: str, *args, **kwargs):
    """安全日志方法，自动脱敏"""
    safe_message = sanitize_log_message(message)
    return logger_method(safe_message, *args, **kwargs)


def setup_logger(name: str = "auto-learner") -> logging.Logger:
    """设置日志器"""
    logger = logging.getLogger(name)
    
    if logger.handlers:
        return logger
    
    logger.setLevel(getattr(logging, LOGGING["level"]))
    
    # 日志格式
    formatter = logging.Formatter(LOGGING["format"])
    
    # 控制台处理器
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    logger.addHandler(console)
    
    # 文件处理器
    os.makedirs(os.path.dirname(LOGGING["file"]), exist_ok=True)
    file_handler = logging.FileHandler(LOGGING["file"], encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger


# 全局日志器
logger = setup_logger()


class ProgressBar:
    """进度条封装"""
    
    def __init__(self, total: int, desc: str = ""):
        self.total = total
        self.desc = desc
        self.pbar = None
        
        if HAS_TQDM:
            self.pbar = tqdm(total=total, desc=desc, unit="item")
    
    def update(self, n: int = 1, info: str = ""):
        if self.pbar:
            self.pbar.update(n)
            if info:
                self.pbar.set_postfix_str(info)
        else:
            print(f"  Progress: {n}/{self.total}" + (f" - {info}" if info else ""))
    
    def close(self):
        if self.pbar:
            self.pbar.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()


def log_step(step: str, status: str = "start"):
    """记录步骤状态"""
    icons = {
        "start": "🔄",
        "success": "✅",
        "error": "❌",
        "warning": "⚠️"
    }
    icon = icons.get(status, "📋")
    logger.info(f"{icon} {step}")


def log_stats(stats: dict):
    """记录统计信息"""
    for key, value in stats.items():
        logger.info(f"  {key}: {value}")
