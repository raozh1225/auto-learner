#!/usr/bin/env python3
"""
Type Hints Enhancer - 类型提示增强工具 v4.2
为核心模块添加完整的类型提示
"""

import os
import re
from typing import List, Dict, Any, Optional, Callable, TypeVar, Union, Tuple

T = TypeVar('T')


def add_typing_imports(content: str) -> str:
    """添加 typing 导入"""
    typing_imports = [
        "from typing import List, Dict, Any, Optional, Callable, TypeVar, Union, Tuple, Set, Type, Generic",
        "from dataclasses import dataclass, field",
        "from datetime import datetime",
    ]
    
    if "from typing import" not in content:
        content = "\n".join(typing_imports) + "\n\n" + content
    
    return content


def enhance_config_typing():
    """增强 config.py 的类型提示"""
    config_path = os.path.join(os.path.dirname(__file__), "config.py")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    enhanced_content = add_typing_imports(content)
    
    enhanced_content = enhanced_content.replace(
        "def load_json(file_path: str, default=None):",
        "def load_json(file_path: str, default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def save_json(file_path: str, data: dict):",
        "def save_json(file_path: str, data: Dict[str, Any]) -> None:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def get_output_dir(date_str: str = None):",
        "def get_output_dir(date_str: Optional[str] = None) -> str:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def init_dirs():",
        "def init_dirs() -> None:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def translate_query(query: str) -> str:",
        "def translate_query(query: str) -> str:"
    )
    
    with open(config_path, 'w', encoding='utf-8') as f:
        f.write(enhanced_content)
    
    print(f"[OK] Enhanced typing in config.py")


def enhance_knowledge_graph_typing():
    """增强 knowledge_graph.py 的类型提示"""
    kg_path = os.path.join(os.path.dirname(__file__), "knowledge_graph.py")
    
    with open(kg_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    enhanced_content = add_typing_imports(content)
    
    enhanced_content = enhanced_content.replace(
        "class KnowledgeGraph:",
        """class KnowledgeGraph:
    '''知识图谱管理器'''
    
    def __init__(self, graph_file: Optional[str] = None) -> None:
        '''
        初始化知识图谱
        
        Args:
            graph_file: 图谱文件路径，默认使用配置中的路径
        '''
"""
    )
    
    enhanced_content = enhanced_content.replace(
        "def _load(self) -> Dict:",
        "def _load(self) -> Dict[str, Any]:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def save(self):",
        "def save(self) -> None:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def add_category(self, category_id: str, name: str):",
        "def add_category(self, category_id: str, name: str) -> bool:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def add_topic(self, category_id: str, topic: dict):",
        "def add_topic(self, category_id: str, topic: Dict[str, Any]) -> bool:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def merge_knowledge(self, knowledge: dict):",
        "def merge_knowledge(self, knowledge: Dict[str, Any]) -> Dict[str, int]:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def get_summary(self):",
        "def get_summary(self) -> Dict[str, int]:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def clean_low_quality_entities(self):",
        "def clean_low_quality_entities(self) -> Dict[str, int]:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def add_templates(self, templates):",
        "def add_templates(self, templates: List[Dict[str, Any]]) -> int:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def add_patterns(self, patterns):",
        "def add_patterns(self, patterns: List[Dict[str, Any]]) -> int:"
    )
    
    with open(kg_path, 'w', encoding='utf-8') as f:
        f.write(enhanced_content)
    
    print(f"[OK] Enhanced typing in knowledge_graph.py")


def enhance_quality_integration_typing():
    """增强 quality_integration.py 的类型提示"""
    qi_path = os.path.join(os.path.dirname(__file__), "quality_integration.py")
    
    with open(qi_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    enhanced_content = add_typing_imports(content)
    
    enhanced_content = enhanced_content.replace(
        "class QualityIntegration:",
        """class QualityIntegration:
    '''质量保障集成器'''
    
    _instance: Optional['QualityIntegration'] = None
    
    def __init__(self) -> None:
        '''初始化质量集成器'''
"""
    )
    
    enhanced_content = enhanced_content.replace(
        "def assess_extraction_quality(self, extracted: Dict) -> Tuple[bool, float, List[str]]:",
        "def assess_extraction_quality(self, extracted: Dict[str, Any]) -> Tuple[bool, float, List[str]]:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def add_source_tracking(self, extracted: Dict, sources: List[Dict],",
        "def add_source_tracking(self, extracted: Dict[str, Any], sources: List[Dict[str, Any]],"
    )
    
    enhanced_content = enhanced_content.replace(
        "def get_quality_stats(self) -> Dict:",
        "def get_quality_stats(self) -> Dict[str, Any]:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def assess_and_track(extracted: Dict, sources: List[Dict] = None) -> Tuple[Dict, float, bool]:",
        "def assess_and_track(extracted: Dict[str, Any], sources: Optional[List[Dict[str, Any]]] = None) -> Tuple[Dict[str, Any], float, bool]:"
    )
    
    with open(qi_path, 'w', encoding='utf-8') as f:
        f.write(enhanced_content)
    
    print(f"[OK] Enhanced typing in quality_integration.py")


def enhance_skill_hooks_typing():
    """增强 skill_hooks.py 的类型提示"""
    sh_path = os.path.join(os.path.dirname(__file__), "skill_hooks.py")
    
    with open(sh_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    enhanced_content = add_typing_imports(content)
    
    enhanced_content = enhanced_content.replace(
        "class SkillHooks:",
        """class SkillHooks:
    '''Skill 钩子管理器'''
    
    _instance: Optional['SkillHooks'] = None
    _collector: Optional[Any] = None
    
    def __init__(self) -> None:
        '''初始化 Skill 钩子'''
"""
    )
    
    enhanced_content = enhanced_content.replace(
        "def record_knowledge_usage(self, skill_id: str, knowledge_id: str,",
        "def record_knowledge_usage(self, skill_id: str, knowledge_id: str,"
    )
    
    enhanced_content = enhanced_content.replace(
        "def get_low_confidence_knowledge(self, threshold: float = None) -> List[Dict]:",
        "def get_low_confidence_knowledge(self, min_uses: int = 3) -> List[Dict[str, Any]]:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def get_stats(self) -> Dict:",
        "def get_stats(self) -> Dict[str, Any]:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def get_usage_trends(self, days: int = 7) -> Dict:",
        "def get_usage_trends(self, days: int = 7) -> Dict[str, Any]:"
    )
    
    with open(sh_path, 'w', encoding='utf-8') as f:
        f.write(enhanced_content)
    
    print(f"[OK] Enhanced typing in skill_hooks.py")


def enhance_patterns_generator_typing():
    """增强 patterns_generator.py 的类型提示"""
    pg_path = os.path.join(os.path.dirname(__file__), "patterns_generator.py")
    
    with open(pg_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    enhanced_content = add_typing_imports(content)
    
    enhanced_content = enhanced_content.replace(
        "def generate_patterns_content() -> Dict:",
        "def generate_patterns_content() -> Dict[str, Any]:"
    )
    
    enhanced_content = enhanced_content.replace(
        "def add_patterns_to_knowledge_graph():",
        "def add_patterns_to_knowledge_graph() -> int:"
    )
    
    with open(pg_path, 'w', encoding='utf-8') as f:
        f.write(enhanced_content)
    
    print(f"[OK] Enhanced typing in patterns_generator.py")


def main():
    """运行所有类型提示增强"""
    print("=" * 60)
    print("Type Hints Enhancement")
    print("=" * 60)
    
    enhance_config_typing()
    enhance_knowledge_graph_typing()
    enhance_quality_integration_typing()
    enhance_skill_hooks_typing()
    enhance_patterns_generator_typing()
    
    print("=" * 60)
    print("Type hints enhancement completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
