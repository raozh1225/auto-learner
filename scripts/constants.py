#!/usr/bin/env python3
"""
Constants - 统一常量定义 v4.2

将散落各处的常量统一管理
"""

import os
import re
from typing import List


class QualityPatterns:
    """质量检查模式常量"""
    
    LOW_QUALITY_PATTERNS: List[str] = [
        r'^模板\s*\d+$',
        r'^模式\s*\d+$',
        r'^清单\s*\d+$',
        r'^Template\s*\d+$',
        r'^Pattern\s*\d+$',
        r'.*Implied.*',
        r'.*inferred.*',
        r'^Implicit.*',
        r'^\[.*\]$',
        r'^无$',
        r'^暂无$',
        r'^无内容$',
        r'^none$',
        r'^null$',
        r'^\s*$',
        r'^A$',
        r'^B$',
        r'^X$',
        r'^Y$',
        r'^\[',
        r'^\]',
    ]
    
    LLM_ARTIFACT_PATTERNS: List[str] = [
        r'The user wants',
        r'The user wants me to',
        r'Extract key knowledge',
        r'analysis request',
        r'analyze request',
        r'JSON output',
        r'please extract',
        r'Based on the',
        r'here is',
        r'Here are',
        r'concepts:',
        r'practices:',
        r'templates:',
        r'\d+\.\s*(concepts|practices|templates)',
        r'^The .* concepts:',
        r'^The .* practices:',
        r'\*\*.*\*\*:\s*$',
        r'^\d+\)\s*$',
        r'用户要求从搜索结果中',
        r'持续思考：用户要求',
    ]
    
    INCOMPLETE_PATTERNS: List[str] = [
        r'\.\.\.$',
        r'…$',
        r'更多',
        r'todo',
        r'TODO',
        r'未完成',
        r'待补充',
    ]
    
    INCOMPLETE_ENDINGS: List[str] = [
        '...',
        '…',
        '等',
        'etc',
        'etc.',
    ]


class LengthConstraints:
    """长度约束常量"""
    
    MIN_CONCEPT_LENGTH = 2
    MAX_CONCEPT_LENGTH = 50
    IDEAL_CONCEPT_LENGTH = 15
    
    MIN_PRACTICE_LENGTH = 10
    IDEAL_PRACTICE_LENGTH = 25
    MAX_PRACTICE_LENGTH = 100
    
    MIN_TEMPLATE_LENGTH = 3
    MAX_TEMPLATE_LENGTH = 80


class ThresholdValues:
    """阈值常量"""
    
    MIN_QUALITY_SCORE = 0.4
    EXCELLENT_THRESHOLD = 0.8
    GOOD_THRESHOLD = 0.6
    ACCEPTABLE_THRESHOLD = 0.4
    
    MIN_RESULTS_THRESHOLD = 10
    COMPLETION_THRESHOLD = 0.95
    
    DECAY_RATE_DAILY = 0.001
    REFRESH_INTERVAL_DAYS = 7
    
    SUCCESS_BONUS = 0.05
    FAILURE_PENALTY = -0.15
    RATING_WEIGHT = 0.1


class CacheSettings:
    """缓存设置常量"""
    
    MAX_CACHE_SIZE = 1000
    CACHE_TTL_SECONDS = 3600
    MAX_RECORDS = 10000
    
    MAX_CONN_POOL = 10
    MAX_KEEPALIVE = 5
    KEEPALIVE_EXPIRY = 30.0


class SleepDurations:
    """睡眠时长常量"""
    
    SHORT_SLEEP = 2
    MEDIUM_SLEEP = 3
    LONG_SLEEP = 300
    RETRY_DELAY = 5
    TIMEOUT_DEFAULT = 60


class ValidationSettings:
    """验证设置常量"""
    
    MIN_QUERY_LENGTH = 2
    MAX_QUERY_LENGTH = 200
    MAX_FILE_SIZE_MB = 50
    
    DANGEROUS_CHARACTERS = [';', '&&', '|', '>', '<', '`', '$', '(', ')']
    
    MAX_TOPIC_NAME_LENGTH = 100
    MAX_CATEGORY_NAME_LENGTH = 50


class SearchSettings:
    """搜索相关常量"""
    
    MAX_SEARCH_QUERIES = 3
    MAX_RESULTS_PER_QUERY = 20
    MAX_RESULTS_PER_TOPIC = 8
    MAX_SOURCES_PER_TOPIC = 15
    DEFAULT_SEARCH_LIMIT = 50
    MAX_WORKERS = 3


class LLMSettings:
    """LLM 相关常量"""
    
    MAX_TOKENS_EXTRACTION = 600
    MIN_CONCEPT_LENGTH = 2
    MAX_CONCEPT_LENGTH = 50
    MIN_PRACTICE_LENGTH = 12
    HTTP_MAX_CONNECTIONS = 10
    HTTP_MAX_KEEPALIVE = 5
    HTTP_KEEPALIVE_EXPIRY = 30.0
    RETRY_ATTEMPTS = 3
    RETRY_DELAY = 5


class CheckpointSettings:
    """断点续传设置"""
    
    CHECKPOINT_ENABLED = True
    CHECKPOINT_INTERVAL = 5
    CHECKPOINT_FILE = "checkpoint.json"
    MAX_CHECKPOINT_AGE_HOURS = 24


class BackupSettings:
    """备份文件设置"""
    
    MAX_BACKUP_COUNT = 10
    MAX_BACKUP_AGE_DAYS = 30
    BACKUP_PATTERN = "*.backup.*"


def get_all_constants() -> dict:
    """获取所有常量分类"""
    return {
        "QualityPatterns": QualityPatterns.__dict__,
        "LengthConstraints": LengthConstraints.__dict__,
        "ThresholdValues": ThresholdValues.__dict__,
        "CacheSettings": CacheSettings.__dict__,
        "ValidationSettings": ValidationSettings.__dict__,
    }


def validate_safe_path(name: str, base_dir: str = None) -> str:
    """
    验证路径安全性，防止路径遍历攻击
    
    Args:
        name: 输入的名称/路径
        base_dir: 基础目录
        
    Returns:
        安全的路径
        
    Raises:
        ValueError: 如果路径不安全
    """
    safe_name = re.sub(r'[^\w\-_. ]', '_', name)
    safe_name = safe_name.strip('. ')
    
    if not safe_name:
        raise ValueError("Invalid name: empty after sanitization")
    
    if base_dir:
        safe_path = os.path.normpath(os.path.join(base_dir, safe_name))
        real_base = os.path.normpath(os.path.realpath(base_dir))
        if not safe_path.startswith(real_base):
            raise ValueError(f"Path traversal detected: {name}")
        return safe_path
    
    return safe_name


def sanitize_filename(filename: str) -> str:
    """
    清理文件名，移除危险字符
    
    Args:
        filename: 原始文件名
        
    Returns:
        安全的文件名
    """
    return re.sub(r'[<>:"/\\|?*]', '_', filename)[:255]


if __name__ == "__main__":
    print("=" * 60)
    print("Constants Module v4.2")
    print("=" * 60)
    
    print(f"\nQualityPatterns: {len(QualityPatterns.LOW_QUALITY_PATTERNS)} patterns")
    print(f"LengthConstraints: MIN_CONCEPT={LengthConstraints.MIN_CONCEPT_LENGTH}")
    print(f"ThresholdValues: MIN_QUALITY={ThresholdValues.MIN_QUALITY_SCORE}")
    print(f"CacheSettings: MAX_SIZE={CacheSettings.MAX_CACHE_SIZE}")
    print(f"ValidationSettings: MAX_QUERY={ValidationSettings.MAX_QUERY_LENGTH}")
    
    print("=" * 60)
