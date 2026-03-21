#!/usr/bin/env python3
"""
knowledge_dedup.py - 知识去重模块 v2.0

分层去重策略:
1. 主题内去重 - 必须执行
2. 分类内去重 - 标记共享，可选合并
3. 全局去重 - 仅针对核心概念
4. 来源追踪 - 记录每条知识的来源
"""

import json
import os
import sys
from typing import List, Dict, Set, Tuple, Optional
from datetime import datetime
from difflib import SequenceMatcher
from collections import Counter

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ==================== 配置 ====================

DEDUP_CONFIG = {
    # 主题内去重 (必须)
    "within_topic": {
        "enabled": True,
        "semantic_threshold": 0.85,  # 相似度阈值
        "limits": {
            "concepts": 50,
            "practices": 30,
            "templates": 20,
            "patterns": 10
        }
    },
    
    # 分类内去重
    "within_category": {
        "enabled": True,
        "mark_shared": True,           # 标记共享概念
        "merge_optional": False         # 是否合并，默认保留
    },
    
    # 全局去重 (仅核心概念)
    "global_dedup": {
        "enabled": True,
        "core_threshold": 0.95,         # 核心概念使用高阈值
        "core_keywords": [               # 核心概念关键词
            "api", "database", "server", "client",
            "http", "https", "rest", "graphql",
            "sql", "nosql", "cache", "queue",
            "auth", "security", "performance",
            "microservice", "docker", "kubernetes",
            "ci", "cd", "deploy", "test"
        ]
    },
    
    # 重复处理规则
    "duplicate_handling": {
        "exact_match": "merge",           # 完全重复: 合并
        "semantic_similar": "merge",       # 语义相似: 合并
        "cross_category": "keep_both",     # 跨分类: 保留两份
        "core_term": "merge_global"        # 核心术语: 全局合并
    }
}


# ==================== 字符串处理 ====================

class StringNormalizer:
    """字符串规范化"""
    
    @staticmethod
    def normalize(s: str) -> str:
        """规范化字符串用于比较"""
        if not s:
            return ""
        return s.lower().strip()
    
    @staticmethod
    def tokenize(s: str) -> Set[str]:
        """分词"""
        import re
        # 移除标点，分割为词集合
        words = re.sub(r'[^\w\s]', ' ', s.lower()).split()
        return set(words)
    
    @staticmethod
    def is_core_term(s: str, core_keywords: List[str]) -> bool:
        """判断是否为核心术语"""
        s_lower = s.lower()
        return any(kw in s_lower for kw in core_keywords)


# ==================== 相似度计算 ====================

class SimilarityCalculator:
    """相似度计算器"""
    
    def __init__(self, config: dict = None):
        self.config = config or DEDUP_CONFIG
    
    def exact_match(self, s1: str, s2: str) -> bool:
        """精确匹配"""
        return StringNormalizer.normalize(s1) == StringNormalizer.normalize(s2)
    
    def levenshtein_ratio(self, s1: str, s2: str) -> float:
        """编辑距离相似度"""
        if not s1 or not s2:
            return 0.0
        return SequenceMatcher(None, s1, s2).ratio()
    
    def keyword_overlap(self, s1: str, s2: str) -> float:
        """关键词重叠度"""
        words1 = StringNormalizer.tokenize(s1)
        words2 = StringNormalizer.tokenize(s2)
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        return intersection / union if union > 0 else 0.0
    
    def semantic_similarity(self, s1: str, s2: str) -> float:
        """语义相似度"""
        # 综合评分: 序列匹配 60% + 关键词重叠 40%
        seq_sim = self.levenshtein_ratio(s1, s2)
        kw_sim = self.keyword_overlap(s1, s2)
        return seq_sim * 0.6 + kw_sim * 0.4
    
    def is_similar(self, s1: str, s2: str, threshold: float = 0.85) -> bool:
        """判断两个字符串是否相似"""
        if self.exact_match(s1, s2):
            return True
        return self.semantic_similarity(s1, s2) >= threshold
    
    def get_best_representation(self, items: List[str]) -> str:
        """从相似项中选择最佳代表"""
        if not items:
            return ""
        if len(items) == 1:
            return items[0]
        
        def score(s: str) -> float:
            # 长度分数: 20-100字符为最佳
            length = len(s)
            if 20 <= length <= 100:
                len_score = 1.0
            elif length < 20:
                len_score = length / 20
            else:
                len_score = max(0, 1 - (length - 100) / 200)
            
            # 关键词分数
            kw_keywords = ['best', 'practice', 'guide', 'method', 'principle', 
                          'design', 'pattern', 'standard', '规范', '最佳实践']
            kw_score = sum(1 for kw in kw_keywords if kw in s.lower()) / len(kw_keywords)
            
            return len_score * 0.6 + kw_score * 0.4
        
        return max(items, key=score)


# ==================== 单项去重器 ====================

class ItemDedup:
    """单项去重器"""
    
    def __init__(self, similarity: SimilarityCalculator, config: dict = None):
        self.similarity = similarity
        self.config = config or DEDUP_CONFIG
    
    def deduplicate(self, items: List[str], limit: int = None, 
                    threshold: float = None) -> List[str]:
        """
        去重方法
        
        Args:
            items: 待去重列表
            limit: 返回数量上限
            threshold: 相似度阈值
        
        Returns:
            去重后的列表
        """
        if not items:
            return []
        
        # 精确去重
        seen = {}
        result = []
        
        threshold = threshold or self.config["within_topic"]["semantic_threshold"]
        
        for item in items:
            normalized = StringNormalizer.normalize(item)
            
            # 检查是否已存在
            is_duplicate = False
            for existing in result:
                if self.similarity.is_similar(normalized, StringNormalizer.normalize(existing), threshold):
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                result.append(item)
                
                if limit and len(result) >= limit:
                    break
        
        return result
    
    def find_duplicates(self, items: List[str], threshold: float = None) -> List[Tuple[int, int, float]]:
        """找出所有相似的项对"""
        duplicates = []
        threshold = threshold or self.config["within_topic"]["semantic_threshold"]
        
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                sim = self.similarity.semantic_similarity(items[i], items[j])
                if sim >= threshold:
                    duplicates.append((i, j, sim))
        
        return duplicates


# ==================== 来源追踪 ====================

class SourceTracker:
    """来源追踪器"""
    
    def __init__(self):
        self.sources: Dict[str, List[str]] = {}  # concept -> [topic_ids]
    
    def add_source(self, item: str, topic_id: str, category: str = None):
        """添加来源"""
        normalized = StringNormalizer.normalize(item)
        key = f"{category}:{normalized}" if category else normalized
        
        if key not in self.sources:
            self.sources[key] = []
        
        if topic_id not in self.sources[key]:
            self.sources[key].append(topic_id)
    
    def get_sources(self, item: str, category: str = None) -> List[str]:
        """获取来源"""
        normalized = StringNormalizer.normalize(item)
        key = f"{category}:{normalized}" if category else normalized
        return self.sources.get(key, [])
    
    def is_shared(self, item: str, category: str = None) -> bool:
        """判断是否来自多个主题"""
        sources = self.get_sources(item, category)
        return len(sources) > 1


# ==================== 分层去重主类 ====================

class HierarchicalDedup:
    """
    分层去重主类
    
    去重策略:
    1. 主题内去重 - 必须执行，去除主题内的重复
    2. 分类内去重 - 标记共享概念，不强制合并
    3. 全局去重 - 仅针对核心概念（高阈值）
    4. 来源追踪 - 记录每条知识的来源和共享情况
    """
    
    def __init__(self, config: dict = None):
        self.config = config or DEDUP_CONFIG
        self.similarity = SimilarityCalculator(self.config)
        self.item_dedup = ItemDedup(self.similarity, self.config)
        self.source_tracker = SourceTracker()
        
        self.limits = self.config["within_topic"]["limits"]
        self.core_keywords = self.config["global_dedup"]["core_keywords"]
    
    def _is_core_term(self, s: str) -> bool:
        """判断是否为核心术语"""
        return StringNormalizer.is_core_term(s, self.core_keywords)
    
    def _should_global_dedup(self, s: str) -> bool:
        """判断是否应该全局去重"""
        return (self.config["global_dedup"]["enabled"] and 
                self._is_core_term(s))
    
    # ==================== Level 1: 主题内去重 ====================
    
    def dedup_within_topic(self, items: List[str], field_type: str) -> List[str]:
        """
        Level 1: 主题内去重
        
        - 精确匹配去重
        - 语义相似去重
        - 数量限制
        """
        limit = self.limits.get(field_type, 50)
        return self.item_dedup.deduplicate(items, limit=limit)
    
    # ==================== Level 2: 分类内去重 ====================
    
    def find_shared_in_category(self, category_topics: List[dict], 
                                concepts: List[str]) -> Dict[str, List[str]]:
        """
        Level 2: 找出同一分类下的共享概念
        
        Returns:
            {concept: [topic_id1, topic_id2, ...]}
        """
        shared = {}
        
        for topic in category_topics:
            topic_concepts = topic.get("concepts", [])
            for concept in concepts:
                for tc in topic_concepts:
                    if self.similarity.is_similar(concept, tc, threshold=0.9):
                        if concept not in shared:
                            shared[concept] = []
                        shared[concept].append(topic["id"])
                        break
        
        # 只保留真正共享的（来自多个主题）
        return {k: v for k, v in shared.items() if len(v) > 1}
    
    # ==================== Level 3: 全局去重（核心概念）====================
    
    def dedup_globally(self, all_core_terms: List[str]) -> List[str]:
        """
        Level 3: 全局去重（仅核心概念）
        
        核心概念使用高阈值去重
        """
        threshold = self.config["global_dedup"]["core_threshold"]
        return self.item_dedup.deduplicate(all_core_terms, threshold=threshold)
    
    # ==================== 主题去重 ====================
    
    def deduplicate_topic(self, topic: dict, category_id: str = None,
                          category_topics: List[dict] = None) -> dict:
        """
        对单个主题去重
        
        Args:
            topic: 主题数据
            category_id: 分类ID
            category_topics: 同一分类下的其他主题（用于查找共享）
        
        Returns:
            去重后的主题（包含去重统计和共享标记）
        """
        result = {**topic}
        
        # Level 1: 主题内去重
        concepts_before = len(topic.get("concepts", []))
        practices_before = len(topic.get("practices", []))
        templates_before = len(topic.get("templates", []))
        
        result["concepts"] = self.dedup_within_topic(
            topic.get("concepts", []), "concepts"
        )
        result["practices"] = self.dedup_within_topic(
            topic.get("practices", []), "practices"
        )
        result["templates"] = self.dedup_within_topic(
            topic.get("templates", []), "templates"
        )
        result["patterns"] = self.dedup_within_topic(
            topic.get("patterns", []), "patterns"
        )
        
        # Level 2: 分类内共享标记
        if category_topics and self.config["within_category"]["mark_shared"]:
            shared = self.find_shared_in_category(
                category_topics, result["concepts"]
            )
            result["_shared_concepts"] = shared
        
        # 记录来源
        topic_id = topic.get("id", "")
        for concept in result["concepts"]:
            self.source_tracker.add_source(concept, topic_id, category_id)
        
        # 去重统计
        result["_dedup_stats"] = {
            "concepts_before": concepts_before,
            "concepts_after": len(result["concepts"]),
            "practices_before": practices_before,
            "practices_after": len(result["practices"]),
            "templates_before": templates_before,
            "templates_after": len(result["templates"]),
            "dedup_time": datetime.now().isoformat()
        }
        
        return result
    
    # ==================== 全图去重 ====================
    
    def deduplicate_graph(self, graph: dict) -> dict:
        """
        对整个知识图谱去重
        
        去重策略:
        1. 主题内去重
        2. 分类内共享标记
        3. 全局核心概念去重
        """
        result = {**graph, "categories": {}}
        
        all_stats = {
            "topics_processed": 0,
            "concepts_removed": 0,
            "practices_removed": 0,
            "shared_concepts": 0,
            "global_core_terms": 0
        }
        
        all_core_terms = []
        
        for category_id, category in graph.get("categories", {}).items():
            category_topics = category.get("topics", [])
            processed_topics = []
            
            for topic in category_topics:
                # 主题内去重
                deduped = self.deduplicate_topic(
                    topic, category_id, category_topics
                )
                processed_topics.append(deduped)
                
                # 统计
                stats = deduped.get("_dedup_stats", {})
                all_stats["topics_processed"] += 1
                all_stats["concepts_removed"] += stats.get("concepts_before", 0) - stats.get("concepts_after", 0)
                all_stats["practices_removed"] += stats.get("practices_before", 0) - stats.get("practices_after", 0)
                
                # 收集核心概念
                if self.config["global_dedup"]["enabled"]:
                    for concept in deduped.get("concepts", []):
                        if self._is_core_term(concept):
                            all_core_terms.append(concept)
                
                # 统计共享概念
                shared = deduped.get("_shared_concepts", {})
                all_stats["shared_concepts"] += len(shared)
            
            result["categories"][category_id] = {
                **category,
                "topics": processed_topics
            }
        
        # Level 3: 全局核心概念去重
        if self.config["global_dedup"]["enabled"] and all_core_terms:
            deduped_core = self.dedup_globally(all_core_terms)
            all_stats["global_core_terms"] = len(all_core_terms) - len(deduped_core)
        
        # 计算去重率
        total_before = (
            all_stats["concepts_removed"] + 
            all_stats["practices_removed"] +
            sum(len(t.get("concepts", [])) + len(t.get("practices", [])) 
                for cats in graph.get("categories", {}).values()
                for t in cats.get("topics", []))
        )
        
        if total_before > 0:
            all_stats["dedup_rate"] = (
                (all_stats["concepts_removed"] + all_stats["practices_removed"]) / 
                total_before * 100
            )
        
        all_stats["dedup_time"] = datetime.now().isoformat()
        result["_dedup_summary"] = all_stats
        
        return result


# ==================== 独立去重函数 ====================

def run_dedup(backup: bool = True) -> dict:
    """运行分层去重"""
    SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")
    BACKUP_DIR = os.path.join(SKILL_DIR, "references", "backups")
    
    # 加载
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 备份
    if backup:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        backup_file = os.path.join(
            BACKUP_DIR,
            f"graph_dedup_v2_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(graph, f, ensure_ascii=False, indent=2)
        print(f"[Backup] Saved: {backup_file}")
    
    # 分层去重
    dedup = HierarchicalDedup()
    result = dedup.deduplicate_graph(graph)
    
    # 保存
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    # 输出统计
    summary = result.get("_dedup_summary", {})
    print(f"\n[Done] 分层去重完成:")
    print(f"  处理主题: {summary.get('topics_processed', 0)}")
    print(f"  移除概念: {summary.get('concepts_removed', 0)}")
    print(f"  移除实践: {summary.get('practices_removed', 0)}")
    print(f"  共享概念: {summary.get('shared_concepts', 0)}")
    print(f"  核心术语去重: {summary.get('global_core_terms', 0)}")
    
    return summary


def analyze_duplicates() -> dict:
    """分析重复情况（不执行去重）"""
    SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    dedup = HierarchicalDedup()
    similarity = SimilarityCalculator()
    
    # 收集统计
    all_concepts = []
    concept_sources = {}  # concept -> [(topic_id, category), ...]
    cross_category_dups = []
    
    for category_id, category in graph.get("categories", {}).items():
        for topic in category.get("topics", []):
            topic_id = topic.get("id", "")
            for concept in topic.get("concepts", []):
                all_concepts.append(concept)
                
                key = StringNormalizer.normalize(concept)
                if key not in concept_sources:
                    concept_sources[key] = []
                concept_sources[key].append((topic_id, category_id))
    
    # 找出跨分类重复
    for key, sources in concept_sources.items():
        if len(sources) > 1:
            categories = set(src[1] for src in sources)
            if len(categories) > 1:
                cross_category_dups.append({
                    "concept": key,
                    "categories": list(categories),
                    "topics": [src[0] for src in sources]
                })
    
    # 找出语义相似
    semantic_similar = []
    dedup_analyzer = ItemDedup(similarity)
    
    for i in range(min(100, len(all_concepts))):  # 限制检查数量
        for j in range(i + 1, min(100, len(all_concepts))):
            sim = similarity.semantic_similarity(all_concepts[i], all_concepts[j])
            if sim >= 0.85:
                semantic_similar.append({
                    "concept1": all_concepts[i],
                    "concept2": all_concepts[j],
                    "similarity": sim
                })
    
    print(f"\n[Analysis] 重复分析:")
    print(f"  总概念数: {len(all_concepts)}")
    print(f"  跨分类重复: {len(cross_category_dups)}")
    print(f"  语义相似: {len(semantic_similar)}")
    
    if cross_category_dups[:5]:
        print(f"\n  跨分类重复示例:")
        for dup in cross_category_dups[:5]:
            print(f"    '{dup['concept']}' <- {dup['categories']}")
    
    return {
        "total_concepts": len(all_concepts),
        "cross_category_duplicates": cross_category_dups,
        "semantic_similar": semantic_similar
    }


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="知识去重 v2.0 - 分层去重")
    parser.add_argument("--analyze", action="store_true", help="仅分析，不去重")
    parser.add_argument("--no-backup", action="store_true", help="不创建备份")
    
    args = parser.parse_args()
    
    if args.analyze:
        analyze_duplicates()
    else:
        run_dedup(backup=not args.no_backup)
