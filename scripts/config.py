from typing import List, Dict, Any, Optional, Callable, TypeVar, Union, Tuple, Set, Type, Generic
from dataclasses import dataclass, field
from datetime import datetime

#!/usr/bin/env python3
"""
统一配置管理模块
集中管理所有配置项
"""

import os
import json
from datetime import datetime
from dotenv import load_dotenv

# 加载 .env 文件
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
load_dotenv(env_path)

# 项目根目录 - 动态计算
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 路径配置 - 优先使用环境变量，支持灵活部署
PATHS = {
    "skill_dir": SKILL_DIR,
    "workspace": os.environ.get("WORKSPACE", os.path.dirname(SKILL_DIR)),
    "scripts_dir": os.path.join(SKILL_DIR, "scripts"),
    "references_dir": os.path.join(SKILL_DIR, "references"),
    "output_dir": os.environ.get("OUTPUT_DIR", os.path.join(SKILL_DIR, "output")),
    "kb_file": os.path.join(SKILL_DIR, "references", "knowledge_base.json"),
    "graph_file": os.path.join(SKILL_DIR, "references", "knowledge_graph.json"),
    "topics_file": os.path.join(SKILL_DIR, "references", "topics.json"),
    "quality_config_file": os.path.join(SKILL_DIR, "references", "quality_config.json"),
}

# SearXNG 配置
SEARXNG = {
    "url": os.environ.get("SEARXNG_URL", "http://localhost:18452"),
    "timeout": int(os.environ.get("SEARXNG_TIMEOUT", "30")),
    "max_results": int(os.environ.get("SEARXNG_MAX_RESULTS", "30")),
}

# LLM 配置 - API Key 必须从环境变量读取
_llm_api_key = os.environ.get("LLM_API_KEY", "")
if not _llm_api_key:
    import warnings
    warnings.warn("LLM_API_KEY 环境变量未设置，LLM 功能可能不可用")

LLM = {
    "base_url": os.environ.get("LLM_BASE_URL", "http://localhost:1234/v1"),
    "api_key": _llm_api_key,
    "model": os.environ.get("LLM_MODEL", "qwen3.5-35b-a3b"),
    "timeout": int(os.environ.get("LLM_TIMEOUT", "600")),
    "max_tokens": int(os.environ.get("LLM_MAX_TOKENS", "1500")),
    "temperature": float(os.environ.get("LLM_TEMPERATURE", "0.1")),
    "max_retries": int(os.environ.get("LLM_MAX_RETRIES", "3")),
    "retry_delay": int(os.environ.get("LLM_RETRY_DELAY", "10")),
}

# 学习配置
LEARNING = {
    "daily_topic_limit": int(os.environ.get("DAILY_TOPIC_LIMIT", "1")),
    "articles_per_topic": int(os.environ.get("ARTICLES_PER_TOPIC", "50")),
    "min_source_quality": float(os.environ.get("MIN_SOURCE_QUALITY", "0.6")),
    "dedup_window_days": int(os.environ.get("DEDUP_WINDOW_DAYS", "7")),
    "batch_size": int(os.environ.get("LEARNING_BATCH_SIZE", "50")),
    "max_workers": int(os.environ.get("LEARNING_MAX_WORKERS", "4")),
    "cache_dir": os.path.join(PATHS["output_dir"], "_cache"),
    "cache_enabled": os.environ.get("CACHE_ENABLED", "true").lower() == "true",
}

# 知识图谱配置
KNOWLEDGE_GRAPH = {
    "schema_version": "1.0",
    "domain": "产品开发全流程",
    "entity_types": ["templates", "patterns", "checklists", "glossary"],
}

# 分类配置 - 统一管理
CATEGORIES = [
    'req-analysis',      # 需求分析
    'product-planning',  # 产品规划
    'ui-design',        # UI设计
    'frontend-dev',      # 前端开发
    'backend-dev',       # 后端开发
    'database',          # 数据库
    'api-design',        # API设计
    'devops',            # DevOps
    'testing',           # 测试
    'security',          # 安全
    'monitoring',        # 监控运维
    'release',           # 发布管理
    'tech-architecture', # 技术架构
    'b2b-saas',          # B2B SaaS
    'general',           # 通用
    'patterns',          # 设计模式
]

# 分类 ID 到目标 Skill 的映射
CATEGORY_TO_SKILL = {
    'req-analysis': 'req-analysis',
    'product-planning': 'product-planning',
    'ui-design': 'ui-design',
    'frontend-dev': 'frontend-dev',
    'backend-dev': 'backend-dev',
    'database': 'database',
    'api-design': 'api-design',
    'devops': 'devops',
    'testing': 'testing',
    'security': 'security',
    'monitoring': 'monitoring',
    'release': 'release',
    'tech-architecture': 'tech-architecture',
    'b2b-saas': 'b2b-saas',
    'general': 'general',
    'patterns': 'patterns',
}

# Skill 角色映射
SKILL_ROLES = {
    'product-planner': 'product-planning',
    'requirements-designer': 'req-analysis',
    'ui-designer': 'ui-design',
    'tech-architect': 'tech-architecture',
    'system-architect': 'tech-architecture',
    'api-designer': 'api-design',
    'frontend-developer': 'frontend-dev',
    'backend-developer': 'backend-dev',
    'database-architect': 'database',
    'devops-engineer': 'devops',
    'qa-engineer': 'testing',
    'release-manager': 'release',
    'security-engineer': 'security',
    'sre-engineer': 'monitoring',
}

# 学习质量阈值配置
QUALITY_THRESHOLDS = {
    "min_quality": float(os.environ.get("MIN_QUALITY", "0.6")),
    "max_learn_count": int(os.environ.get("MAX_LEARN_COUNT", "3")),
    "refresh_days": int(os.environ.get("REFRESH_DAYS", "30")),
    "excellent_threshold": 0.8,
    "good_threshold": 0.6,
    "acceptable_threshold": 0.4,
}

# 日志配置
LOGGING = {
    "level": os.environ.get("LOG_LEVEL", "INFO"),
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": os.environ.get("LOG_FILE", os.path.join(PATHS["output_dir"], "auto-learner.log")),
}

# 获取当前年份 - 用于搜索查询
CURRENT_YEAR = datetime.now().year


def load_json(file_path: str, default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """安全加载 JSON 文件"""
    if default is None:
        default = {}
    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Failed to load {file_path}: {e}")
            return default
    return default


def save_json(file_path: str, data: Dict[str, Any]) -> None:
    """安全保存 JSON 文件"""
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_output_dir(date_str: Optional[str] = None) -> str:
    """获取输出目录"""
    if date_str:
        return os.path.join(PATHS["output_dir"], f"daily_{date_str}")
    return PATHS["output_dir"]


def init_dirs() -> None:
    """初始化所有目录"""
    for path in PATHS.values():
        if isinstance(path, str) and os.path.isdir(path):
            os.makedirs(path, exist_ok=True)


# 中文到英文的查询映射
QUERY_TRANSLATION = {
    "产品规划": "product planning",
    "需求分析": "requirements analysis",
    "需求分析方法论": "requirements analysis methodology",
    "产品规划与立项": "product planning and initiation",
    "B2B SaaS 需求分析": "B2B SaaS requirements analysis",
    "AI产品需求分析": "AI product requirements analysis",
    "UI设计": "UI design",
    "UX设计": "UX design",
    "原型设计": "prototype design",
    "技术栈选型": "tech stack selection",
    "系统架构设计": "system architecture design",
    "API设计": "API design",
    "前端开发": "frontend development",
    "后端开发": "backend development",
    "数据库设计": "database design",
    "DevOps": "DevOps",
    "CI/CD": "CI/CD",
    "测试": "testing",
    "单元测试": "unit testing",
    "集成测试": "integration testing",
    "E2E测试": "E2E testing",
    "压力测试": "load testing",
    "性能测试": "performance testing",
    "安全测试": "security testing",
    "监控": "monitoring",
    "日志": "logging",
    "灰度发布": "canary release",
    "A/B测试": "A/B testing",
}


def translate_query(query: str) -> str:
    """将中文查询翻译为英文"""
    # 直接匹配
    if query in QUERY_TRANSLATION:
        return QUERY_TRANSLATION[query]
    
    # 模糊匹配
    for cn, en in QUERY_TRANSLATION.items():
        if cn in query:
            return en
    
    # 如果没有匹配，返回原查询
    return query


# ============================================================
# v4.2 优化配置 - 质量保障、反馈闭环、知识刷新、来源追踪
# ============================================================

# 质量保障配置
QUALITY_ASSURANCE = {
    "enabled": os.environ.get("QUALITY_ASSURANCE_ENABLED", "true").lower() == "true",
    "min_quality_score": float(os.environ.get("MIN_QUALITY_SCORE", "0.4")),
    "max_refine_attempts": int(os.environ.get("MAX_REFINE_ATTEMPTS", "3")),
    "refine_threshold": float(os.environ.get("REFINE_THRESHOLD", "0.6")),
    "auto_refine": os.environ.get("AUTO_REFINE", "true").lower() == "true",
    "quality_config_file": PATHS["quality_config_file"],
}

# 来源追踪配置
SOURCE_TRACKING = {
    "enabled": os.environ.get("SOURCE_TRACKING_ENABLED", "true").lower() == "true",
    "record_sources": os.environ.get("RECORD_SOURCES", "true").lower() == "true",
    "source_weights_file": os.path.join(SKILL_DIR, "references", "source_weights.json"),
    "min_source_quality": float(os.environ.get("MIN_SOURCE_QUALITY", "0.5")),
    "max_sources_per_entity": int(os.environ.get("MAX_SOURCES_PER_ENTITY", "5")),
}

# 反馈闭环配置
FEEDBACK_LOOP = {
    "enabled": os.environ.get("FEEDBACK_LOOP_ENABLED", "true").lower() == "true",
    "collect_usage": os.environ.get("COLLECT_USAGE", "true").lower() == "true",
    "collect_rating": os.environ.get("COLLECT_RATING", "true").lower() == "true",
    "confidence_update_threshold": float(os.environ.get("CONFIDENCE_UPDATE_THRESHOLD", "0.1")),
    "low_confidence_threshold": float(os.environ.get("LOW_CONFIDENCE_THRESHOLD", "0.3")),
    "min_feedback_count": int(os.environ.get("MIN_FEEDBACK_COUNT", "3")),
    "feedback_storage_file": os.path.join(PATHS["output_dir"], "feedback_data.json"),
}

# 知识刷新配置
KNOWLEDGE_REFRESH = {
    "enabled": os.environ.get("KNOWLEDGE_REFRESH_ENABLED", "true").lower() == "true",
    "refresh_interval_days": int(os.environ.get("REFRESH_INTERVAL_DAYS", "7")),
    "auto_refresh": os.environ.get("AUTO_REFRESH", "false").lower() == "true",
    "decay_rate_daily": float(os.environ.get("DECAY_RATE_DAILY", "0.001")),
    "priority_thresholds": {
        "critical": float(os.environ.get("REFRESH_CRITICAL_THRESHOLD", "0.9")),
        "high": float(os.environ.get("REFRESH_HIGH_THRESHOLD", "0.7")),
        "medium": float(os.environ.get("REFRESH_MEDIUM_THRESHOLD", "0.5")),
        "low": float(os.environ.get("REFRESH_LOW_THRESHOLD", "0.3")),
    },
    "max_refresh_per_run": int(os.environ.get("MAX_REFRESH_PER_RUN", "10")),
    "refresh_queue_file": os.path.join(PATHS["output_dir"], "refresh_queue.json"),
}

# 初始化
init_dirs()
