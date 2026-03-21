#!/usr/bin/env python3
"""
P0任务: 修复LLM污染数据
清理knowledge_graph中所有主题的concepts/practices字段
"""

import json
import os
import re
import sys

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

GRAPH_FILE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace\auto-learner\references\knowledge_graph.json"

# 污染数据模式
POLLUTION_PATTERNS = [
    r'.*验证.*',
    r'.*标签.*',
    r'.*INSERT.*',
    r'.*SELECT.*',
    r'.*CREATE.*',
    r'.*UPDATE.*',
    r'.*DELETE.*',
    r'.*FROM.*WHERE.*',
    r'.*\{.*\}.*',
    r'^\[.*\]',
    r"^A1['\"]?",
    r'^news\\\\',
    r'^news/',
    r"^Some['\"]?",
    r'^验证标签',
    r'^新闻时效性',
    r'^验证工具',
    r'^\{tag\}',
    r'性验证工具',
    r'\.__init__',
    r'def\s+\w+\(',
    r'import\s+\w+',
    r'# -*- coding:',
    r'^\s*$',
    r'^None$',
    r'^null$',
    r'^undefined$',
]


def is_polluted(text: str) -> bool:
    """检查文本是否为污染数据"""
    if not text or not isinstance(text, str):
        return True
    
    text = text.strip()
    if not text:
        return True
    
    # 检查污染模式
    for pattern in POLLUTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    
    return False


def is_valid_concept(text: str) -> bool:
    """验证是否为有效的概念"""
    if is_polluted(text):
        return False
    
    text = text.strip()
    
    # 长度检查: 2-50字符
    if len(text) < 2 or len(text) > 50:
        return False
    
    # 必须包含中文或英文
    has_chinese = bool(re.search(r'[\u4e00-\u9fff]', text))
    has_english = bool(re.search(r'[a-zA-Z]', text))
    
    if not (has_chinese or has_english):
        return False
    
    # 不应包含代码符号
    code_symbols = ['{', '}', '()', '[]', '<>', '=>', '->', '::', 
                    'import', 'def ', 'class ', 'return ', 'if ', 'for ']
    for symbol in code_symbols:
        if symbol in text:
            # 排除正常使用的符号
            if symbol in ['{}'] and ('{' in text or '}' in text):
                # 检查是否像JSON
                if text.count('{') == 1 or text.count('}') == 1:
                    return False
            else:
                return False
    
    return True


def is_valid_practice(text: str) -> bool:
    """验证是否为有效的实践"""
    if is_polluted(text):
        return False
    
    text = text.strip()
    
    # 长度检查: 10-200字符
    if len(text) < 10 or len(text) > 200:
        return False
    
    # 检查是否像代码
    code_indicators = ['{', '}', '()', '[]', '=>', '->', '::', 
                       'INSERT', 'SELECT', 'def ', 'class ']
    for indicator in code_indicators:
        if indicator.lower() in text.lower():
            return False
    
    # 实践通常是完整的句子，以动词开头
    action_verbs = [
        '使用', '采用', '通过', '进行', '创建', '定义', '实现',
        '确保', '遵循', '应用', '收集', '分析', '设计', '规划',
        '制定', '建立', '执行', '评估', '优化', '监控', '验证',
        '确认', '完成', '提供', '支持', '管理', '协调', '沟通'
    ]
    
    starts_with_verb = any(text.startswith(v) for v in action_verbs)
    
    # 或者包含完整动作描述
    has_action = any(v in text for v in ['执行', '进行', '制定', '完成', '实现', '确认', '验证'])
    
    return starts_with_verb or has_action


def clean_concepts(concepts: list) -> tuple:
    """清理概念列表，返回(清理后列表, 删除数量)"""
    if not isinstance(concepts, list):
        return [], 0
    
    cleaned = []
    removed = 0
    
    for concept in concepts:
        if isinstance(concept, str):
            if is_valid_concept(concept):
                if concept not in cleaned:  # 去重
                    cleaned.append(concept)
            else:
                removed += 1
        elif isinstance(concept, dict) and concept.get('name'):
            name = concept['name']
            if is_valid_concept(name):
                # 检查是否已存在
                existing_names = [c if isinstance(c, str) else c.get('name', '') for c in cleaned]
                if name not in existing_names:
                    cleaned.append(concept)
            else:
                removed += 1
    
    return cleaned, removed


def clean_practices(practices: list) -> tuple:
    """清理实践列表，返回(清理后列表, 删除数量)"""
    if not isinstance(practices, list):
        return [], 0
    
    cleaned = []
    removed = 0
    
    for practice in practices:
        if isinstance(practice, str):
            if is_valid_practice(practice):
                if practice not in cleaned:  # 去重
                    cleaned.append(practice)
            else:
                removed += 1
        elif isinstance(practice, dict) and practice.get('name'):
            name = practice['name']
            if is_valid_practice(name):
                existing = [p if isinstance(p, str) else p.get('name', '') for p in cleaned]
                if name not in existing:
                    cleaned.append(practice)
            else:
                removed += 1
    
    return cleaned, removed


def clean_topic(topic: dict) -> dict:
    """清理单个主题"""
    cleaned = topic.copy()
    
    # 清理concepts
    concepts = topic.get('concepts', [])
    cleaned['concepts'], concepts_removed = clean_concepts(concepts)
    
    # 清理practices
    practices = topic.get('practices', [])
    cleaned['practices'], practices_removed = clean_practices(practices)
    
    return cleaned, concepts_removed, practices_removed


def main():
    print("="*60)
    print("P0-1: 修复LLM污染数据")
    print("="*60)
    
    # 加载图谱
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    total_concepts_removed = 0
    total_practices_removed = 0
    total_topics_cleaned = 0
    
    print(f"\n📊 开始清理...")
    
    # 清理每个分类
    for cat_id, category in graph.get('categories', {}).items():
        topics = category.get('topics', [])
        cleaned_topics = []
        
        for topic in topics:
            cleaned, c_removed, p_removed = clean_topic(topic)
            
            if c_removed > 0 or p_removed > 0:
                print(f"\n  清理主题: {topic.get('name', topic.get('id'))}")
                print(f"    concepts: {len(topic.get('concepts', []))} -> {len(cleaned['concepts'])} (移除 {c_removed})")
                print(f"    practices: {len(topic.get('practices', []))} -> {len(cleaned['practices'])} (移除 {p_removed})")
                
                # 显示被移除的内容示例
                if c_removed > 0:
                    polluted = [c for c in topic.get('concepts', []) if not is_valid_concept(c)][:3]
                    print(f"    被移除concepts示例: {polluted[:2]}")
                
                total_topics_cleaned += 1
            
            total_concepts_removed += c_removed
            total_practices_removed += p_removed
            
            cleaned_topics.append(cleaned)
        
        category['topics'] = cleaned_topics
    
    # 保存
    graph['last_updated'] = __import__('datetime').datetime.now().isoformat()
    graph['cleaned_at'] = __import__('datetime').datetime.now().isoformat()
    graph['cleaning_note'] = 'P0-1: 清理LLM污染数据'
    
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n{'='*60}")
    print("✅ 清理完成!")
    print(f"{'='*60}")
    print(f"  清理主题数: {total_topics_cleaned}")
    print(f"  移除concepts: {total_concepts_removed}")
    print(f"  移除practices: {total_practices_removed}")
    print(f"\n📁 保存到: {GRAPH_FILE}")


if __name__ == "__main__":
    main()
