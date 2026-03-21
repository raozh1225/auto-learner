#!/usr/bin/env python3
"""
知识图谱管理模块
统一管理知识的加载、保存、合并和去重
"""

import json
import os
import threading
from datetime import datetime
from typing import Dict, List, Any, Optional

from config import PATHS, KNOWLEDGE_GRAPH, load_json, save_json
from logger import logger


class KnowledgeGraph:
    """知识图谱管理器"""
    
    def __init__(self, graph_file: str = None) -> None:
        """
        初始化知识图谱
        
        Args:
            graph_file: 图谱文件路径，默认使用配置中的路径
        """
        self.graph_file = graph_file or PATHS["graph_file"]
        self.data = self._load()
        self._lock = threading.RLock()
    
    def _load(self) -> Dict[str, Any]:
        """加载知识图谱"""
        default = {
            "schema_version": KNOWLEDGE_GRAPH["schema_version"],
            "domain": KNOWLEDGE_GRAPH["domain"],
            "categories": {},
            "entities": {
                "templates": [],
                "patterns": [],
                "checklists": [],
                "glossary": []
            },
            "skills": [],
            "created_at": datetime.now().isoformat()
        }
        
        return load_json(self.graph_file, default)
    
    def save(self) -> None:
        """保存知识图谱（线程安全）"""
        with self._lock:
            self.data["last_updated"] = datetime.now().isoformat()
            save_json(self.graph_file, self.data)
            logger.debug(f"知识图谱已保存到 {self.graph_file}")
    
    def add_category(self, category_id: str, name: str) -> bool:
        """添加分类"""
        if category_id not in self.data["categories"]:
            self.data["categories"][category_id] = {
                "name": name,
                "topics": [],
                "learnings": []
            }
    
    def add_topic(self, category_id: str, topic: Dict):
        """添加主题"""
        self.add_category(category_id, topic.get("name", ""))
        
        topics = self.data["categories"][category_id]["topics"]
        topic_id = topic.get("id", "")
        
        # 检查是否已存在
        for i, existing in enumerate(topics):
            if existing.get("id") == topic_id:
                # 更新已有主题的 extracted 数据
                if topic.get("concepts"):
                    topics[i]["concepts"] = topic["concepts"]
                if topic.get("practices"):
                    topics[i]["practices"] = topic["practices"]
                if topic.get("templates"):
                    topics[i]["templates"] = topic["templates"]
                if topic.get("patterns"):
                    topics[i]["patterns"] = topic["patterns"]
                topics[i]["extracted_at"] = topic.get("extracted_at")
                logger.info(f"Topic {topic_id} updated with extracted data")
                return False
        
        # 新主题
        topics.append(topic)
        
        if topic_id not in self.data["categories"][category_id]["learnings"]:
            self.data["categories"][category_id]["learnings"].append(topic_id)
        
        return True
    
    def _deduplicate_entities(self, entity_type: str, new_items: List[Dict]) -> List[Dict]:
        """去重实体"""
        existing = self.data["entities"].get(entity_type, [])
        
        existing_names = set()
        
        for e in existing:
            if isinstance(e, dict):
                if entity_type == "checklists":
                    existing_names.add(self._normalize_name(e.get("item", "")))
                else:
                    existing_names.add(self._normalize_name(e.get("name", "")))
            elif isinstance(e, str):
                existing_names.add(self._normalize_name(e))
        
        unique_items = []
        for item in new_items:
            if isinstance(item, dict):
                if entity_type == "checklists":
                    name = item.get("item", "")
                else:
                    name = item.get("name", "")
            elif isinstance(item, str):
                name = item
            else:
                continue
            
            normalized = self._normalize_name(name)
            
            if normalized and normalized not in existing_names:
                unique_items.append(item)
                existing_names.add(normalized)
        
        return unique_items
    
    def _normalize_name(self, name: str) -> str:
        """标准化名称用于比较"""
        return name.strip().lower().replace(" ", "")
    
    def add_templates(self, templates: List[Dict], source: str = "llm"):
        """添加模板，带去重"""
        unique = self._deduplicate_entities("templates", templates)
        
        for t in unique:
            t["source"] = source
            t["added_at"] = datetime.now().isoformat()
        
        self.data["entities"]["templates"].extend(unique)
        
        if unique:
            logger.info(f"Added {len(unique)} new templates")
        
        return len(unique)
    
    def add_patterns(self, patterns: List[Dict], source: str = "llm"):
        """添加设计模式，带去重"""
        unique = self._deduplicate_entities("patterns", patterns)
        
        for p in unique:
            p["source"] = source
            p["added_at"] = datetime.now().isoformat()
        
        self.data["entities"]["patterns"].extend(unique)
        
        if unique:
            logger.info(f"Added {len(unique)} new patterns")
        
        return len(unique)
    
    def add_checklists(self, checklists: List[Dict], source: str = "llm"):
        """添加检查清单，带去重"""
        existing_checklists = self.data["entities"].get("checklists", {})
        
        if not isinstance(existing_checklists, dict):
            existing_checklists = {}
            self.data["entities"]["checklists"] = existing_checklists
        
        unique_count = 0
        for c in checklists:
            if isinstance(c, dict):
                name = c.get("item", "")
            elif isinstance(c, str):
                name = c
            else:
                continue
            
            normalized = self._normalize_name(name)
            if not normalized:
                continue
            
            is_duplicate = False
            for cat_items in existing_checklists.values():
                if isinstance(cat_items, dict) and cat_items.get("items"):
                    for item in cat_items.get("items", []):
                        if self._normalize_name(item.get("item", "")) == normalized:
                            is_duplicate = True
                            break
            
            if not is_duplicate:
                unique_count += 1
        
        if unique_count > 0:
            logger.info(f"Found {unique_count} new checklists")
        
        return unique_count
    
    def add_glossary(self, glossary_items: List[Dict]):
        """添加术语表，带去重"""
        existing_terms = {g.get("term", "").lower() for g in self.data["entities"]["glossary"]}
        
        unique = []
        for item in glossary_items:
            term = item.get("term", "")
            if term and term.lower() not in existing_terms:
                unique.append(item)
                existing_terms.add(term.lower())
        
        self.data["entities"]["glossary"].extend(unique)
        
        if unique:
            logger.info(f"Added {len(unique)} new glossary terms")
        
        return len(unique)
    
    def merge_knowledge(self, knowledge: Dict) -> Dict:
        """合并知识到图谱（含去重）"""
        with self._lock:
            return self._merge_knowledge_unlocked(knowledge)
    
    def _merge_knowledge_unlocked(self, knowledge: Dict) -> Dict:
        """合并知识（内部无锁版本）"""
        stats = {
            "topics_added": 0,
            "topics_updated": 0,
            "templates_added": 0,
            "patterns_added": 0,
            "checklists_added": 0,
            "glossary_added": 0,
            "deduplicated_concepts": 0,
            "deduplicated_practices": 0
        }
        
        category = knowledge.get("category", "general")
        topic = knowledge.get("topic", {})
        
        if topic:
            topic_name = topic.get("name", "")
            
            existing_topic = self.find_topic_by_name(category, topic_name)
            if existing_topic:
                existing_concepts = set(existing_topic.get("concepts", []))
                existing_practices = set(existing_topic.get("practices", []))
                
                new_concepts = topic.get("concepts", [])
                new_practices = topic.get("practices", [])
                
                dedup_concepts = [c for c in new_concepts if c not in existing_concepts]
                dedup_practices = [p for p in new_practices if p not in existing_practices]
                
                stats["deduplicated_concepts"] = len(new_concepts) - len(dedup_concepts)
                stats["deduplicated_practices"] = len(new_practices) - len(dedup_practices)
                
                topic["concepts"] = list(existing_concepts) + dedup_concepts
                topic["practices"] = list(existing_practices) + dedup_practices
                topic["updated_at"] = datetime.now().isoformat()
                
                stats["topics_updated"] = 1
            else:
                if self.add_topic(category, topic):
                    stats["topics_added"] = 1
        
        extracted = knowledge.get("extracted", {})
        
        if extracted.get("templates"):
            count = self.add_templates(
                [{"name": t} for t in extracted.get("templates", [])],
                source="llm"
            )
            stats["templates_added"] = count
        
        if extracted.get("patterns"):
            count = self.add_patterns(
                [{"name": p} for p in extracted.get("patterns", [])],
                source="llm"
            )
            stats["patterns_added"] = count
        
        if extracted.get("checklists"):
            count = self.add_checklists(
                [{"item": c} for c in extracted.get("checklists", [])],
                source="llm"
            )
            stats["checklists_added"] = count
        
        if extracted.get("glossary"):
            count = self.add_glossary(extracted.get("glossary", []))
            stats["glossary_added"] = count
        
        return stats
    
    def find_topic_by_name(self, category: str, topic_name: str) -> Optional[Dict]:
        """根据名称查找主题"""
        cat_data = self.data.get("categories", {}).get(category)
        if not cat_data:
            return None
        
        for topic in cat_data.get("topics", []):
            if topic.get("name") == topic_name:
                return topic
        
        return None
    
    def get_summary(self) -> Dict:
        """获取图谱摘要"""
        return {
            "categories": len(self.data["categories"]),
            "topics": sum(len(c.get("topics", [])) for c in self.data["categories"].values()),
            "templates": len(self.data["entities"]["templates"]),
            "patterns": len(self.data["entities"]["patterns"]),
            "checklists": len(self.data["entities"]["checklists"]),
            "glossary": len(self.data["entities"]["glossary"]),
            "skills": len(self.data.get("skills", []))
        }
    
    def generate_summary_md(self) -> str:
        """生成 Markdown 摘要"""
        summary = self.get_summary()
        
        lines = [
            "# 知识图谱摘要",
            f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**schema版本**: {self.data.get('schema_version')}",
            f"**领域**: {self.data.get('domain')}",
            "",
            "## 知识分类",
        ]
        
        for cat_id, cat in self.data.get("categories", {}).items():
            topics = cat.get("topics", [])
            lines.append(f"- **{cat.get('name', cat_id)}**: {len(topics)} 个主题")
        
        lines.extend([
            "",
            "## 实体统计",
            f"- 模板: {summary['templates']}",
            f"- 模式: {summary['patterns']}",
            f"- 检查清单: {summary['checklists']}",
            f"- 术语表: {summary['glossary']}",
        ])
        
        return "\n".join(lines)
    
    
    def clean_low_quality_entities(self) -> Dict:
        """清理低质量的实体数据
        
        移除：
        - "模板 X", "模式 X", "清单 X" 格式的占位符
        - 包含 "Implied", "inferred" 等模糊描述
        - 过于简短的模板名称
        """
        low_quality_patterns = [
            r'^模板\s*\d+$',
            r'^模式\s*\d+$', 
            r'^清单\s*\d+$',
            r'.*Implied.*',
            r'.*inferred.*',
            r'^\[.*\]$',
            r'^Implicit.*',
            r'^Template \d+$',
            r'^Pattern \d+$',
        ]
        
        import re
        
        compiled_patterns = [re.compile(p, re.IGNORECASE) for p in low_quality_patterns]
        stats = {"removed": 0}
        
        for entity_type in ["templates", "patterns"]:
            original_count = len(self.data["entities"].get(entity_type, []))
            cleaned = []
            
            for entity in self.data["entities"].get(entity_type, []):
                if isinstance(entity, dict):
                    name = entity.get("name", "") or entity.get("item", "")
                elif isinstance(entity, str):
                    name = entity
                else:
                    continue
                
                is_low_quality = False
                for pattern in compiled_patterns:
                    if pattern.search(name):
                        is_low_quality = True
                        break
                
                if len(name) < 3:
                    is_low_quality = True
                
                if not is_low_quality:
                    cleaned.append(entity)
                else:
                    stats["removed"] += 1
            
            self.data["entities"][entity_type] = cleaned
            logger.info(f"清理 {entity_type}: {original_count} -> {len(cleaned)} (移除 {stats['removed']})")
        
        return stats


def get_graph() -> KnowledgeGraph:
    """获取知识图谱实例"""
    return KnowledgeGraph()
