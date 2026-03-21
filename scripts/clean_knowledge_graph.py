#!/usr/bin/env python3
"""
清理知识图谱中的重复和错误数据
"""

import json
import os
import re
import sys

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from config import PATHS
GRAPH_FILE = PATHS.get("graph_file", "references/knowledge_graph.json")

LOW_QUALITY_PATTERNS = [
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
    r'正在从多个标签',
    r'.*tag.*验证',
    r'.*SQL.*',
    r'.*INSERT.*',
    r'.*SELECT.*',
    r'^\{.*\}$',
    r'^验证标签',
    r'^新闻时效性',
]

def is_low_quality(text: str) -> bool:
    """检查文本是否低质量"""
    if not text or not isinstance(text, str):
        return True
    
    text = text.strip()
    if not text:
        return True
    
    # 检查模式
    for pattern in LOW_QUALITY_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    
    # 检查长度
    if len(text) < 3:
        return True
    
    # 检查是否像代码或SQL
    if any(c in text for c in ['{', '}', 'INSERT', 'SELECT', 'FROM', 'WHERE', '验证工具']):
        if any(kw in text for kw in ['INSERT', 'SELECT', 'CREATE', 'UPDATE', 'DELETE']):
            return True
    
    return False

def normalize_topic_id(topic_id: str) -> str:
    """标准化topic_id"""
    return topic_id.replace('/', '-').replace('_', '-').replace(' ', '-').lower().strip('-')

def clean_topic(topic: dict) -> dict:
    """清理主题数据"""
    cleaned = topic.copy()
    
    # 清理concepts
    concepts = topic.get('concepts', [])
    cleaned['concepts'] = [c for c in concepts if c and not is_low_quality(c)]
    
    # 清理practices
    practices = topic.get('practices', [])
    cleaned['practices'] = [p for p in practices if p and not is_low_quality(p)]
    
    return cleaned

def clean_entities(entities: dict) -> dict:
    """清理实体数据"""
    cleaned = {}
    
    for entity_type, items in entities.items():
        if not isinstance(items, list):
            cleaned[entity_type] = items
            continue
        
        valid_items = []
        for item in items:
            if isinstance(item, dict):
                name = item.get('name', '') or item.get('item', '')
                if not is_low_quality(name):
                    valid_items.append(item)
            elif isinstance(item, str) and not is_low_quality(item):
                valid_items.append(item)
        
        cleaned[entity_type] = valid_items
    
    return cleaned

def deduplicate_topics(topics: list) -> list:
    """去重主题"""
    seen_ids = {}
    result = []
    
    for topic in topics:
        topic_id = topic.get('id', '')
        normalized_id = normalize_topic_id(topic_id)
        
        # 清理主题数据
        cleaned = clean_topic(topic)
        
        # 跳过空主题
        if not cleaned.get('concepts') and not cleaned.get('practices'):
            print(f"  跳过空主题: {topic_id}")
            continue
        
        # 标准化ID
        cleaned['id'] = normalized_id
        
        if normalized_id in seen_ids:
            # 已有该主题，选择数据更多的
            existing = seen_ids[normalized_id]
            existing_concepts = len(existing.get('concepts', []))
            new_concepts = len(cleaned.get('concepts', []))
            
            if new_concepts > existing_concepts:
                print(f"  去重替换: {topic_id} -> {normalized_id}")
                seen_ids[normalized_id] = cleaned
            else:
                print(f"  跳过重复: {topic_id}")
        else:
            seen_ids[normalized_id] = cleaned
            result.append(cleaned)
    
    return result

def main():
    print("="*60)
    print("🧹 清理知识图谱")
    print("="*60)
    
    # 加载
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    print(f"\n📊 原始统计:")
    print(f"   分类数: {len(graph.get('categories', {}))}")
    
    total_topics = 0
    total_entities = 0
    
    # 清理每个分类
    cleaned_categories = {}
    for cat_id, category in graph.get('categories', {}).items():
        print(f"\n📁 分类: {cat_id}")
        
        # 去重主题
        topics = category.get('topics', [])
        print(f"   原始主题: {len(topics)}")
        cleaned_topics = deduplicate_topics(topics)
        print(f"   清理后主题: {len(cleaned_topics)}")
        
        total_topics += len(cleaned_topics)
        
        cleaned_categories[cat_id] = {
            'name': category.get('name', ''),
            'topics': cleaned_topics,
            'learnings': list({normalize_topic_id(t) for t in category.get('learnings', [])})
        }
    
    # 清理实体
    print(f"\n📦 清理实体...")
    original_entities = graph.get('entities', {})
    cleaned_entities = clean_entities(original_entities)
    
    for entity_type, items in original_entities.items():
        cleaned_count = len(cleaned_entities.get(entity_type, []))
        print(f"   {entity_type}: {len(items)} -> {cleaned_count}")
        total_entities += cleaned_count
    
    # 构建清理后的图谱
    cleaned_graph = {
        'schema_version': graph.get('schema_version', '1.0'),
        'domain': graph.get('domain', ''),
        'categories': cleaned_categories,
        'entities': cleaned_entities,
        'skills': graph.get('skills', []),
        'last_updated': graph.get('last_updated', ''),
        'cleaned_at': __import__('datetime').datetime.now().isoformat()
    }
    
    # 保存
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(cleaned_graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 清理完成!")
    print(f"   分类数: {len(cleaned_categories)}")
    print(f"   主题数: {total_topics}")
    print(f"   实体数: {total_entities}")
    print(f"\n📁 保存到: {GRAPH_FILE}")

if __name__ == "__main__":
    main()
