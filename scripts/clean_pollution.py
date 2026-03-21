#!/usr/bin/env python3
"""
清理知识图谱中的污染数据
使用增强后的验证器过滤低质量内容
"""

import json
import os
import re
import sys
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")

LLM_ARTIFACT_PATTERNS = [
    r'The user wants',
    r'The user wants me to',
    r'Extract key knowledge',
    r'analysis request',
    r'analyze request',
    r'JSON output',
    r'please extract',
    r'Based on the',
    r'here is',
    r'Here are',
    r'\d+\.\s*(concepts|practices|templates)',
    r'^The .* concepts:',
    r'^The .* practices:',
    r'\*\*.*\*\*:\s*$',
    r'^\d+\)\s*$',
    r'^\[',
    r'^\]',
]

LOW_QUALITY_PATTERNS = [
    r'^模板\s*\d+$',
    r'^模式\s*\d+$', 
    r'^清单\s*\d+$',
    r'.*Implied.*',
    r'.*inferred.*',
    r'^Implicit.*',
    r'^\[.*\]$',
    r'^无$',
    r'^暂无$',
    r'^none$',
    r'^null$',
    r'^\s*$',
    r'^A$',
    r'^B$',
    r'^X$',
    r'^Y$',
    r'^:\[$',
    r'^\.\.\.$',
    r'^API/General:',
    r'\. \(Maybe',
    r'Arge anglais',
    r'Larousse',
    r'Traduction',
    r'pip freeze',
    r'用户要求从搜索结果中',
    r'持续思考：用户要求',
]

INCOMPLETE_PATTERNS = [
    r'而非\S*$',
    r'以确保\S*$',
    r'等等\S*$',
    r'通用\S*$',
]

SUSPICIOUS_KEYWORDS = [
    "placeholder", "example", "样例", "示例",
    "待补充", "待填写", "TODO", "TBD",
]


def is_clean(item: str) -> tuple:
    """检查内容是否干净，返回 (是否干净, 问题描述)"""
    if not item or not isinstance(item, str):
        return False, "空值或非字符串"
    
    item = item.strip()
    if not item:
        return False, "空白字符串"
    
    if len(item) < 2:
        return False, "过短"
    
    for pattern in LLM_ARTIFACT_PATTERNS:
        if re.search(pattern, item, re.IGNORECASE):
            return False, f"LLM指令泄露: {pattern}"
    
    for pattern in LOW_QUALITY_PATTERNS:
        if re.search(pattern, item, re.IGNORECASE):
            return False, f"低质量模式: {pattern}"
    
    for kw in SUSPICIOUS_KEYWORDS:
        if kw.lower() in item.lower():
            return False, f"可疑关键词: {kw}"
    
    return True, ""


def clean_concepts(concepts: list) -> list:
    """清理概念列表"""
    cleaned = []
    removed = []
    
    for c in concepts:
        is_clean_item, reason = is_clean(c)
        if is_clean_item:
            cleaned.append(c)
        else:
            removed.append((c, reason))
    
    return cleaned, removed


def clean_practices(practices: list) -> list:
    """清理实践列表"""
    cleaned = []
    removed = []
    
    for p in practices:
        is_clean_item, reason = is_clean(p)
        
        if not is_clean_item:
            removed.append((p, reason))
            continue
        
        # 检查不完整结尾
        for pattern in INCOMPLETE_PATTERNS:
            if re.search(pattern, p):
                removed.append((p, f"incomplete ending: {pattern}"))
                is_clean_item = False
                break
        
        if not is_clean_item:
            continue
        
        if len(p) < 12:
            removed.append((p, "too short (<12 chars)"))
            continue
        
        cleaned.append(p)
    
    return cleaned, removed


def clean_graph(graph: dict) -> dict:
    """清理知识图谱"""
    stats = {
        "categories_processed": 0,
        "topics_processed": 0,
        "concepts_removed": 0,
        "practices_removed": 0,
        "removed_items": []
    }
    
    categories = graph.get("categories", {})
    
    for cat_id, category in categories.items():
        stats["categories_processed"] += 1
        topics = category.get("topics", [])
        cleaned_topics = []
        
        for topic in topics:
            stats["topics_processed"] += 1
            topic_name = topic.get("name", "Unknown")
            
            concepts = topic.get("concepts", [])
            cleaned_concepts, removed_concepts = clean_concepts(concepts)
            topic["concepts"] = cleaned_concepts
            stats["concepts_removed"] += len(removed_concepts)
            
            for item, reason in removed_concepts:
                stats["removed_items"].append({
                    "type": "concept",
                    "topic": topic_name,
                    "item": item[:50],
                    "reason": reason
                })
            
            practices = topic.get("practices", [])
            cleaned_practices, removed_practices = clean_practices(practices)
            topic["practices"] = cleaned_practices
            stats["practices_removed"] += len(removed_practices)
            
            for item, reason in removed_practices:
                stats["removed_items"].append({
                    "type": "practice",
                    "topic": topic_name,
                    "item": item[:50],
                    "reason": reason
                })
            
            if cleaned_concepts or cleaned_practices:
                cleaned_topics.append(topic)
        
        category["topics"] = cleaned_topics
    
    entities = graph.get("entities", {})
    for field in ["templates", "patterns", "checklists"]:
        if field in entities and isinstance(entities[field], list):
            original_count = len(entities[field])
            cleaned_items = []
            for item in entities[field]:
                if isinstance(item, dict):
                    name = item.get("name", "") or item.get("item", "")
                else:
                    name = str(item)
                
                is_clean_item, _ = is_clean(name)
                if is_clean_item:
                    cleaned_items.append(item)
                else:
                    stats["removed_items"].append({
                        "type": field.rstrip("s"),
                        "item": name[:50],
                        "reason": "低质量"
                    })
            
            entities[field] = cleaned_items
    
    return graph, stats


def main():
    print("="*60)
    print("知识图谱污染清理工具")
    print("="*60)
    
    if not os.path.exists(GRAPH_FILE):
        print(f"❌ 文件不存在: {GRAPH_FILE}")
        return
    
    with open(GRAPH_FILE, "r", encoding="utf-8") as f:
        graph = json.load(f)
    
    print(f"\n📊 清理前统计:")
    total_concepts = 0
    total_practices = 0
    for cat in graph.get("categories", {}).values():
        for topic in cat.get("topics", []):
            total_concepts += len(topic.get("concepts", []))
            total_practices += len(topic.get("practices", []))
    print(f"   主题数: {len(graph.get('categories', {}))}")
    print(f"   概念总数: {total_concepts}")
    print(f"   实践总数: {total_practices}")
    
    print("\n🔄 开始清理...")
    cleaned_graph, stats = clean_graph(graph)
    
    print(f"\n📊 清理后统计:")
    print(f"   处理分类: {stats['categories_processed']}")
    print(f"   处理主题: {stats['topics_processed']}")
    print(f"   移除概念: {stats['concepts_removed']}")
    print(f"   移除实践: {stats['practices_removed']}")
    
    if stats['removed_items']:
        print(f"\n⚠️ 移除的污染项 (前20条):")
        for item in stats['removed_items'][:20]:
            item_type = item.get('type', 'unknown')
            item_topic = item.get('topic', 'N/A')
            item_text = item.get('item', '')
            item_reason = item.get('reason', '')
            print(f"   - [{item_type}] {item_topic}: {item_text}... ({item_reason})")
        if len(stats['removed_items']) > 20:
            print(f"   ... 还有 {len(stats['removed_items']) - 20} 条")
    
    backup_file = GRAPH_FILE + f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)
    print(f"\n💾 备份已保存: {backup_file}")
    
    cleaned_graph["cleaned_at"] = datetime.now().isoformat()
    with open(GRAPH_FILE, "w", encoding="utf-8") as f:
        json.dump(cleaned_graph, f, indent=2, ensure_ascii=False)
    print(f"✅ 清理完成: {GRAPH_FILE}")
    
    report_file = os.path.join(SKILL_DIR, "output", "cleanup_report.md")
    os.makedirs(os.path.dirname(report_file), exist_ok=True)
    
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(f"# 知识图谱清理报告\n\n")
        f.write(f"**清理时间**: {datetime.now().isoformat()}\n\n")
        f.write(f"## 统计\n\n")
        f.write(f"- 处理分类: {stats['categories_processed']}\n")
        f.write(f"- 处理主题: {stats['topics_processed']}\n")
        f.write(f"- 移除概念: {stats['concepts_removed']}\n")
        f.write(f"- 移除实践: {stats['practices_removed']}\n\n")
        f.write(f"## 移除项详情\n\n")
        for item in stats['removed_items']:
            item_type = item.get('type', 'unknown')
            item_topic = item.get('topic', 'N/A')
            item_text = item.get('item', '')
            item_reason = item.get('reason', '')
            f.write(f"- [{item_type}] {item_topic}: {item_text} ({item_reason})\n")
    
    print(f"📄 报告已保存: {report_file}")


if __name__ == "__main__":
    main()
