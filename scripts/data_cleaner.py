#!/usr/bin/env python3
"""
Data Cleaner - 数据清理工具 v4.2

清理知识图谱中的损坏数据:
  - 格式错误的内容
  - 无意义的占位符
  - 过短的概念和实践
  - 重复数据
"""

import os
import re
import json
from typing import Dict, List, Any, Tuple


class DataCleaner:
    """数据清理器"""
    
    POLLUTION_PATTERNS = [
        r'^模板\s*\d+$',
        r'^模式\s*\d+$',
        r'^无$',
        r'^暂无$',
        r'^无内容$',
        r'^无相关',
        r'^暂无相关',
        r'^None$',
        r'^NULL$',
        r'^undefined$',
        r'^The user wants',
        r'^Extract key knowledge',
        r'^\s*\}[\]\}]\s*$',
        r'^API\s*[\]\}]{',
        r'^Multi-head Attention\)\s*,?\s*$',
    ]
    
    MIN_CONCEPT_LENGTH = 2
    MIN_PRACTICE_LENGTH = 10
    
    SUSPICIOUS_PATTERNS = [
        r'^\s*\}\s*',  
        r'\s*\}\s*$',
        r'^\s*\]\s*',
        r'\s*\]\s*$',
        r'^\s*,\s*$',
        r'^\s*\)\s*,?\s*$',
        r'^include extend$',
        r'^multi vs\. multi$',
        r'use 认证授权协议e',
        r'^\d+\s*}$',
        r'^\d+\s*\]$',
    ]
    
    def __init__(self):
        self.stats = {
            "concepts_removed": 0,
            "practices_removed": 0,
            "topics_cleaned": 0,
            "corrupted_found": 0
        }
        self._compiled_pollution = [re.compile(p, re.IGNORECASE) for p in self.POLLUTION_PATTERNS]
        self._compiled_suspicious = [re.compile(p, re.IGNORECASE) for p in self.SUSPICIOUS_PATTERNS]
    
    def is_polluted(self, text: str) -> bool:
        """检查是否为污染数据"""
        text = text.strip()
        
        for pattern in self._compiled_pollution:
            if pattern.search(text):
                return True
        
        for pattern in self._compiled_suspicious:
            if pattern.search(text):
                return True
        
        return False
    
    def is_too_short(self, text: str, min_length: int) -> bool:
        """检查是否过短"""
        return len(text.strip()) < min_length
    
    def is_corrupted(self, text: str) -> bool:
        """检查是否损坏"""
        text = text.strip()
        
        if text.startswith('[') or text.startswith('{'):
            return False
        
        if text.endswith(']') or text.endswith('}') or text.endswith(')'):
            if not any(text.startswith(p) for p in ['(', '[']):
                return True
        
        if re.search(r'[\]\}]{2,}', text):
            return True
        
        if re.search(r'^[^a-zA-Z\u4e00-\u9fff]*$', text):
            if len(text) < 5:
                return True
        
        return False
    
    def clean_concepts(self, concepts: List[str]) -> List[str]:
        """清理概念列表"""
        cleaned = []
        
        for concept in concepts:
            concept = concept.strip()
            
            if not concept:
                continue
            
            if self.is_polluted(concept):
                self.stats["concepts_removed"] += 1
                continue
            
            if self.is_too_short(concept, self.MIN_CONCEPT_LENGTH):
                self.stats["concepts_removed"] += 1
                continue
            
            if self.is_corrupted(concept):
                self.stats["concepts_removed"] += 1
                self.stats["corrupted_found"] += 1
                continue
            
            cleaned.append(concept)
        
        return list(dict.fromkeys(cleaned))
    
    def clean_practices(self, practices: List[str]) -> List[str]:
        """清理实践列表"""
        cleaned = []
        
        for practice in practices:
            practice = practice.strip()
            
            if not practice:
                continue
            
            if self.is_polluted(practice):
                self.stats["practices_removed"] += 1
                continue
            
            if self.is_too_short(practice, self.MIN_PRACTICE_LENGTH):
                self.stats["practices_removed"] += 1
                continue
            
            if self.is_corrupted(practice):
                self.stats["practices_removed"] += 1
                self.stats["corrupted_found"] += 1
                continue
            
            cleaned.append(practice)
        
        return list(dict.fromkeys(cleaned))
    
    def clean_topic(self, topic: Dict[str, Any]) -> Tuple[Dict[str, Any], bool]:
        """清理单个主题"""
        original_concepts = topic.get("concepts", [])
        original_practices = topic.get("practices", [])
        
        cleaned_concepts = self.clean_concepts(original_concepts)
        cleaned_practices = self.clean_practices(original_practices)
        
        changed = (
            len(cleaned_concepts) != len(original_concepts) or
            len(cleaned_practices) != len(original_practices)
        )
        
        if changed:
            self.stats["topics_cleaned"] += 1
        
        topic["concepts"] = cleaned_concepts
        topic["practices"] = cleaned_practices
        
        return topic, changed
    
    def clean_knowledge_graph(self, graph: Dict[str, Any]) -> Dict[str, Any]:
        """清理知识图谱"""
        categories = graph.get("categories", {})
        
        for cat_id, cat_data in categories.items():
            topics = cat_data.get("topics", [])
            
            for topic in topics:
                topic, _ = self.clean_topic(topic)
        
        return graph
    
    def get_stats(self) -> Dict[str, Any]:
        """获取清理统计"""
        return self.stats.copy()


def clean_knowledge_graph_file(input_file: str, output_file: str = None) -> Dict[str, Any]:
    """
    清理知识图谱文件
    
    Args:
        input_file: 输入文件路径
        output_file: 输出文件路径，默认覆盖原文件
    
    Returns:
        清理统计
    """
    if output_file is None:
        output_file = input_file
    
    with open(input_file, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    cleaner = DataCleaner()
    cleaned_graph = cleaner.clean_knowledge_graph(graph)
    
    backup_file = input_file + ".backup"
    with open(backup_file, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(cleaned_graph, f, ensure_ascii=False, indent=2)
    
    return cleaner.get_stats()


def analyze_knowledge_graph(input_file: str) -> Dict[str, Any]:
    """
    分析知识图谱问题
    
    Returns:
        问题分析报告
    """
    with open(input_file, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    cleaner = DataCleaner()
    
    issues = {
        "polluted_concepts": [],
        "polluted_practices": [],
        "short_concepts": [],
        "short_practices": [],
        "corrupted": [],
        "empty_topics": []
    }
    
    categories = graph.get("categories", {})
    
    for cat_id, cat_data in categories.items():
        topics = cat_data.get("topics", [])
        
        for topic in topics:
            topic_name = topic.get("name", "Unknown")
            topic_id = topic.get("id", "Unknown")
            
            concepts = topic.get("concepts", [])
            practices = topic.get("practices", [])
            
            for concept in concepts:
                if cleaner.is_polluted(concept):
                    issues["polluted_concepts"].append({
                        "category": cat_id,
                        "topic_id": topic_id,
                        "topic_name": topic_name,
                        "concept": concept[:50]
                    })
                if cleaner.is_too_short(concept, cleaner.MIN_CONCEPT_LENGTH):
                    issues["short_concepts"].append({
                        "category": cat_id,
                        "topic_id": topic_id,
                        "topic_name": topic_name,
                        "concept": concept[:50]
                    })
                if cleaner.is_corrupted(concept):
                    issues["corrupted"].append({
                        "category": cat_id,
                        "topic_id": topic_id,
                        "topic_name": topic_name,
                        "type": "concept",
                        "value": concept[:50]
                    })
            
            for practice in practices:
                if cleaner.is_polluted(practice):
                    issues["polluted_practices"].append({
                        "category": cat_id,
                        "topic_id": topic_id,
                        "topic_name": topic_name,
                        "practice": practice[:50]
                    })
                if cleaner.is_too_short(practice, cleaner.MIN_PRACTICE_LENGTH):
                    issues["short_practices"].append({
                        "category": cat_id,
                        "topic_id": topic_id,
                        "topic_name": topic_name,
                        "practice": practice[:50]
                    })
                if cleaner.is_corrupted(practice):
                    issues["corrupted"].append({
                        "category": cat_id,
                        "topic_id": topic_id,
                        "topic_name": topic_name,
                        "type": "practice",
                        "value": practice[:50]
                    })
            
            if not concepts and not practices:
                issues["empty_topics"].append({
                    "category": cat_id,
                    "topic_id": topic_id,
                    "topic_name": topic_name
                })
    
    return {
        "total_issues": (
            len(issues["polluted_concepts"]) +
            len(issues["polluted_practices"]) +
            len(issues["short_concepts"]) +
            len(issues["short_practices"]) +
            len(issues["corrupted"])
        ),
        "details": issues
    }


if __name__ == "__main__":
    import sys
    
    SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")
    
    print("=" * 60)
    print("Knowledge Graph Data Cleaner v4.2")
    print("=" * 60)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--analyze":
        print("\nAnalyzing knowledge graph...")
        report = analyze_knowledge_graph(GRAPH_FILE)
        
        print(f"\nAnalysis Results:")
        print(f"  Polluted concepts: {len(report['details']['polluted_concepts'])}")
        print(f"  Polluted practices: {len(report['details']['polluted_practices'])}")
        print(f"  Short concepts: {len(report['details']['short_concepts'])}")
        print(f"  Short practices: {len(report['details']['short_practices'])}")
        print(f"  Corrupted items: {len(report['details']['corrupted'])}")
        print(f"  Empty topics: {len(report['details']['empty_topics'])}")
        print(f"\nTotal issues: {report['total_issues']}")
        
        if report['details']['corrupted']:
            print("\nSample corrupted items:")
            for item in report['details']['corrupted'][:5]:
                print(f"  [{item['category']}] {item['topic_name']}: {item['value']}")
    else:
        print("\nCleaning knowledge graph...")
        stats = clean_knowledge_graph_file(GRAPH_FILE)
        
        print(f"\nCleaning Results:")
        print(f"  Concepts removed: {stats['concepts_removed']}")
        print(f"  Practices removed: {stats['practices_removed']}")
        print(f"  Topics cleaned: {stats['topics_cleaned']}")
        print(f"  Corrupted found: {stats['corrupted_found']}")
        print(f"\nBackup saved to: {GRAPH_FILE}.backup")
    
    print("=" * 60)
