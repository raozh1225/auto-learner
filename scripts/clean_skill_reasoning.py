#!/usr/bin/env python3
"""
清理skill中的reasoning内容
"""

import os
import sys
import json
import re

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

SKILLS_DIR = 'C:/Users/Administrator/.openclaw-autoclaw/workspace/skills'

REASONING_PATTERNS = [
    r'analysis \(from',
    r'context:',
    r'Mentions\]',
    r'\[\d+\] context',
    r'\(Linguistic/Definition\)',
    r'Linguistic\) \d+',
    r'Learn .* from scratch',
    r'\d+\.\s+\[\d+\]',
    r'Strategic Goals',
    r'High-level concepts',
    r'Ref\. Mentions:',
    r'Difference between',
    r'commodity, goods, product',
]

def is_reasoning(text: str) -> bool:
    """检测是否为reasoning内容"""
    if not text or len(text) < 10:
        return False
    
    text_lower = text.lower()
    
    for pattern in REASONING_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    
    if 'from [' in text and 'context' in text_lower:
        return True
    
    if text.count('(') > 2 or text.count('[') > 2:
        return True
    
    return False

def clean_skill(skill_name: str):
    """清理skill内容"""
    skill_dir = os.path.join(SKILLS_DIR, skill_name)
    knowledge_file = os.path.join(skill_dir, 'references', 'knowledge.json')
    
    if not os.path.exists(knowledge_file):
        print(f"  跳过: {skill_name} (无knowledge.json)")
        return False
    
    with open(knowledge_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    original_count = {
        'practices': len(data.get('practices', [])),
        'concepts': len(data.get('concepts', [])),
    }
    
    cleaned_practices = []
    for p in data.get('practices', []):
        if isinstance(p, str):
            if not is_reasoning(p):
                cleaned_practices.append(p)
        elif isinstance(p, dict):
            name = p.get('name', '')
            if not is_reasoning(name):
                cleaned_practices.append(p)
    
    data['practices'] = cleaned_practices
    
    cleaned_concepts = []
    for c in data.get('concepts', []):
        if isinstance(c, str):
            if not is_reasoning(c):
                cleaned_concepts.append(c)
        elif isinstance(c, dict):
            name = c.get('name', '')
            if not is_reasoning(name):
                cleaned_concepts.append(c)
    
    data['concepts'] = cleaned_concepts
    
    new_count = {
        'practices': len(data.get('practices', [])),
        'concepts': len(data.get('concepts', [])),
    }
    
    if original_count != new_count:
        with open(knowledge_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"  清理: {skill_name}")
        print(f"    practices: {original_count['practices']} -> {new_count['practices']}")
        print(f"    concepts: {original_count['concepts']} -> {new_count['concepts']}")
        return True
    else:
        print(f"  正常: {skill_name}")
        return False

def main():
    """主函数"""
    print("="*60)
    print("清理skill中的reasoning内容")
    print("="*60)
    
    skills = [d for d in os.listdir(SKILLS_DIR) if os.path.isdir(os.path.join(SKILLS_DIR, d))]
    
    cleaned_count = 0
    for skill in skills:
        if clean_skill(skill):
            cleaned_count += 1
    
    print()
    print(f"清理完成: {cleaned_count}/{len(skills)} 个skill")

if __name__ == '__main__':
    main()
