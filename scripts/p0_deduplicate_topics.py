#!/usr/bin/env python3
"""
P0任务: 主题去重合并
基于名称相似度合并重复主题，保留最完整的数据
"""

import json
import os
import re
import sys
from difflib import SequenceMatcher

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

GRAPH_FILE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace\auto-learner\references\knowledge_graph.json"

# 相似度阈值
SIMILARITY_THRESHOLD = 0.7


def normalize_text(text: str) -> str:
    """标准化文本用于比较"""
    # 转小写，移除空格和特殊字符
    text = text.lower().strip()
    # 移除中英文标点
    text = re.sub(r'[\s\.\,\/\-\_\(\)\（\）]', '', text)
    return text


def calculate_similarity(text1: str, text2: str) -> float:
    """计算两个文本的相似度"""
    if not text1 or not text2:
        return 0.0
    
    # 使用SequenceMatcher
    return SequenceMatcher(None, normalize_text(text1), normalize_text(text2)).ratio()


def find_similar_topics(topics: list) -> list:
    """找出相似主题组"""
    similar_groups = []
    used = set()
    
    for i, topic1 in enumerate(topics):
        if i in used:
            continue
        
        name1 = topic1.get('name', topic1.get('id', ''))
        group = [topic1]
        used.add(i)
        
        for j, topic2 in enumerate(topics):
            if j in used:
                continue
            
            name2 = topic2.get('name', topic2.get('id', ''))
            
            # 计算相似度
            sim = calculate_similarity(name1, name2)
            
            if sim >= SIMILARITY_THRESHOLD:
                group.append(topic2)
                used.add(j)
        
        if len(group) > 1:
            similar_groups.append(group)
    
    return similar_groups


def merge_topics(topics: list) -> list:
    """合并相似主题"""
    # 找出相似组
    similar_groups = find_similar_topics(topics)
    
    if not similar_groups:
        return topics
    
    print(f"\n发现 {len(similar_groups)} 组相似主题:")
    
    used_indices = set()
    result = []
    
    for group in similar_groups:
        print(f"\n  相似主题组 ({len(group)}个):")
        for t in group:
            name = t.get('name', t.get('id', ''))
            concepts_count = len(t.get('concepts', []))
            practices_count = len(t.get('practices', []))
            print(f"    - {name}: {concepts_count}概念, {practices_count}实践")
        
        # 选择最佳主题作为基础
        # 优先选择concepts和practices最多的
        best = max(group, key=lambda t: len(t.get('concepts', [])) + len(t.get('practices', [])) * 2)
        
        print(f"  选择保留: {best.get('name', best.get('id'))}")
        
        # 合并知识
        merged = best.copy()
        all_concepts = set()
        all_practices = set()
        all_templates = []
        all_patterns = []
        
        for t in group:
            all_concepts.update(t.get('concepts', []))
            all_practices.update(t.get('practices', []))
            
            # 合并模板
            for tmpl in t.get('templates', []):
                tmpl_name = tmpl if isinstance(tmpl, str) else tmpl.get('name', '')
                existing = [t if isinstance(t, str) else t.get('name', '') for t in all_templates]
                if tmpl_name and tmpl_name not in existing:
                    all_templates.append(tmpl)
            
            # 合并模式
            for pat in t.get('patterns', []):
                pat_name = pat if isinstance(pat, str) else pat.get('name', '')
                existing = [p if isinstance(p, str) else p.get('name', '') for p in all_patterns]
                if pat_name and pat_name not in existing:
                    all_patterns.append(pat)
        
        merged['concepts'] = list(all_concepts)
        merged['practices'] = list(all_practices)
        merged['templates'] = all_templates
        merged['patterns'] = all_patterns
        
        # 选择第一个主题的ID作为标准ID
        first_id = group[0].get('id', '')
        merged['id'] = first_id
        
        print(f"  合并后: {len(all_concepts)}概念, {len(all_practices)}实践, {len(all_templates)}模板")
        
        result.append(merged)
        
        # 记录已使用的主题索引
        for i, t in enumerate(topics):
            if t in group:
                used_indices.add(i)
    
    # 添加不重复的主题
    for i, topic in enumerate(topics):
        if i not in used_indices:
            result.append(topic)
    
    return result


def main():
    print("="*60)
    print("P0-2: 主题去重合并")
    print("="*60)
    
    # 加载图谱
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    total_merged = 0
    
    print(f"\n📊 开始去重...")
    
    # 处理每个分类
    for cat_id, category in graph.get('categories', {}).items():
        topics = category.get('topics', [])
        original_count = len(topics)
        
        if original_count <= 1:
            continue
        
        print(f"\n📁 分类: {cat_id}")
        print(f"   原始主题数: {original_count}")
        
        # 去重合并
        merged_topics = merge_topics(topics)
        new_count = len(merged_topics)
        
        if new_count < original_count:
            print(f"   去重后主题数: {new_count}")
            print(f"   合并主题数: {original_count - new_count}")
            total_merged += original_count - new_count
        
        category['topics'] = merged_topics
        
        # 更新learnings列表
        learnings = list({t.get('id', '') for t in merged_topics if t.get('id')})
        category['learnings'] = learnings
    
    # 保存
    graph['last_updated'] = __import__('datetime').datetime.now().isoformat()
    graph['deduplication_note'] = 'P0-2: 基于名称相似度去重合并'
    
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n{'='*60}")
    print("✅ 去重完成!")
    print(f"{'='*60}")
    print(f"  总共合并主题: {total_merged}")
    print(f"\n📁 保存到: {GRAPH_FILE}")


if __name__ == "__main__":
    main()
