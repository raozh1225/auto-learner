#!/usr/bin/env python3
"""
知识图谱去重工具
处理跨主题重复的概念和实践
"""

import json
import os
from collections import Counter, defaultdict
from datetime import datetime

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")


def load_graph():
    """加载知识图谱"""
    with open(GRAPH_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_graph(graph):
    """保存知识图谱"""
    with open(GRAPH_FILE, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)


def find_duplicate_concepts(graph):
    """找出跨主题重复的概念"""
    concept_locations = defaultdict(list)
    
    for cat_id, category in graph.get("categories", {}).items():
        for topic in category.get("topics", []):
            topic_name = topic.get("name", "")
            for concept in topic.get("concepts", []):
                concept_locations[concept].append({
                    "category": cat_id,
                    "topic": topic_name
                })
    
    duplicates = {c: locs for c, locs in concept_locations.items() if len(locs) > 1}
    return duplicates


def find_duplicate_practices(graph):
    """找出跨主题重复的实践"""
    practice_locations = defaultdict(list)
    
    for cat_id, category in graph.get("categories", {}).items():
        for topic in category.get("topics", []):
            topic_name = topic.get("name", "")
            for practice in topic.get("practices", []):
                practice_locations[practice].append({
                    "category": cat_id,
                    "topic": topic_name
                })
    
    duplicates = {p: locs for p, locs in practice_locations.items() if len(locs) > 1}
    return duplicates


def deduplicate_concepts(graph):
    """去重概念 - 保留第一个出现的主题中的概念"""
    concept_locations = defaultdict(list)
    
    for cat_id, category in graph.get("categories", {}).items():
        for topic in category.get("topics", []):
            topic_name = topic.get("name", "")
            for concept in topic.get("concepts", []):
                concept_locations[concept].append({
                    "category": cat_id,
                    "topic_name": topic_name,
                    "topic": topic
                })
    
    seen_concepts = set()
    stats = {"removed": 0, "kept": 0}
    
    for cat_id, category in graph.get("categories", {}).items():
        for topic in category.get("topics", []):
            original_count = len(topic.get("concepts", []))
            cleaned_concepts = []
            
            for concept in topic.get("concepts", []):
                if concept not in seen_concepts:
                    seen_concepts.add(concept)
                    cleaned_concepts.append(concept)
                    stats["kept"] += 1
                else:
                    stats["removed"] += 1
            
            topic["concepts"] = cleaned_concepts
    
    return stats


def deduplicate_practices(graph):
    """去重实践 - 保留第一个出现的主题中的实践"""
    seen_practices = set()
    stats = {"removed": 0, "kept": 0}
    
    for cat_id, category in graph.get("categories", {}).items():
        for topic in category.get("topics", []):
            cleaned_practices = []
            
            for practice in topic.get("practices", []):
                if practice not in seen_practices:
                    seen_practices.add(practice)
                    cleaned_practices.append(practice)
                    stats["kept"] += 1
                else:
                    stats["removed"] += 1
            
            topic["practices"] = cleaned_practices
    
    return stats


def main():
    print("=" * 60)
    print("知识图谱去重工具")
    print("=" * 60)
    
    if not os.path.exists(GRAPH_FILE):
        print(f"File not found: {GRAPH_FILE}")
        return
    
    graph = load_graph()
    
    print("\n[1] Analyzing duplicates...")
    dup_concepts = find_duplicate_concepts(graph)
    dup_practices = find_duplicate_practices(graph)
    
    print(f"  Duplicate concepts: {len(dup_concepts)}")
    for concept, locs in list(dup_concepts.items())[:5]:
        print(f"    - \"{concept}\": appears in {len(locs)} topics")
    
    print(f"  Duplicate practices: {len(dup_practices)}")
    for practice, locs in list(dup_practices.items())[:5]:
        print(f"    - \"{practice[:40]}...\": appears in {len(locs)} topics")
    
    print("\n[2] Deduplicating concepts...")
    concept_stats = deduplicate_concepts(graph)
    print(f"  Kept: {concept_stats['kept']}, Removed: {concept_stats['removed']}")
    
    print("\n[3] Deduplicating practices...")
    practice_stats = deduplicate_practices(graph)
    print(f"  Kept: {practice_stats['kept']}, Removed: {practice_stats['removed']}")
    
    backup_file = GRAPH_FILE + f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(load_graph.__self__ if hasattr(load_graph, '__self__') else {}, f, indent=2, ensure_ascii=False)
    
    print(f"\n[4] Creating backup...")
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)
    print(f"  Backup saved: {backup_file}")
    
    print("\n[5] Saving deduplicated graph...")
    graph["deduplicated_at"] = datetime.now().isoformat()
    save_graph(graph)
    print(f"  Saved: {GRAPH_FILE}")
    
    print("\n" + "=" * 60)
    print("Deduplication complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
