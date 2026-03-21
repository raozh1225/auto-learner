#!/usr/bin/env python3
"""
同步 topics.json 到 knowledge_graph.json
将 topics.json 中已定义但 knowledge_graph.json 中缺失的主题同步过来
"""

import json
import os
import sys
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

WORKSPACE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace"
SKILL_DIR = os.path.join(WORKSPACE, "auto-learner")
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")
TOPICS_FILE = os.path.join(SKILL_DIR, "references", "topics.json")
BACKUP_DIR = os.path.join(SKILL_DIR, "references", "backups")


def get_category_from_topic_id(topic_id: str) -> str:
    """根据 topic_id 确定分类"""
    prefix = topic_id.split('-')[0]
    
    mapping = {
        'req': 'req-analysis',
        'product': 'product-planning',
        'ui': 'ui-design',
        'frontend': 'frontend-dev',
        'backend': 'backend-dev',
        'database': 'database',
        'api': 'api-design',
        'devops': 'devops',
        'testing': 'testing',
        'qa': 'testing',
        'security': 'security',
        'monitoring': 'monitoring',
        'release': 'release',
        'tech': 'tech-architecture',
        'system': 'general',
        'pattern': 'patterns',
        'b2b': 'b2b-saas',
        'data': 'database',
    }
    
    return mapping.get(prefix, 'general')


def create_empty_topic(topic_id: str, topic_name: str, target_skill: str) -> dict:
    """创建空主题条目"""
    return {
        'id': topic_id,
        'name': topic_name,
        'english_topic': topic_name,
        'keywords': [],
        'extracted_at': datetime.now().isoformat(),
        'concepts': [],
        'practices': [],
        'templates': [],
        'patterns': []
    }


def sync_topics():
    """同步主题"""
    
    # 加载文件
    print("加载文件...")
    with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
        topics_data = json.load(f)
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 确保 categories 存在
    if 'categories' not in graph:
        graph['categories'] = {}
    
    # 创建备份
    os.makedirs(BACKUP_DIR, exist_ok=True)
    backup_file = os.path.join(BACKUP_DIR, f"knowledge_graph_sync_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(backup_file, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    print(f"已备份到: {backup_file}")
    
    # 获取现有主题ID
    existing_ids = set()
    for cat in graph['categories'].values():
        for topic in cat.get('topics', []):
            existing_ids.add(topic['id'])
    
    # 统计
    stats = {
        'total_topics': len(topics_data['topics']),
        'existing': len(existing_ids),
        'to_sync': 0,
        'synced': 0,
        'skipped': 0,
        'by_category': {}
    }
    
    # 按分类组织要同步的主题
    topics_to_add = {cat_id: [] for cat_id in set(graph['categories'].keys())}
    topics_to_add['new_categories'] = {}
    
    for topic in topics_data['topics']:
        topic_id = topic['id']
        
        if topic_id in existing_ids:
            stats['skipped'] += 1
            continue
        
        stats['to_sync'] += 1
        category_id = get_category_from_topic_id(topic_id)
        
        new_topic = create_empty_topic(
            topic_id=topic_id,
            topic_name=topic.get('name', topic_id),
            target_skill=topic.get('target_skill', '')
        )
        
        if category_id in topics_to_add:
            topics_to_add[category_id].append(new_topic)
        else:
            topics_to_add['new_categories'][category_id] = [new_topic]
        
        # 统计
        if category_id not in stats['by_category']:
            stats['by_category'][category_id] = 0
        stats['by_category'][category_id] += 1
    
    # 添加到对应分类
    for category_id, topics in topics_to_add.items():
        if category_id == 'new_categories':
            for new_cat_id, new_topics in topics.items():
                if new_topics:
                    graph['categories'][new_cat_id] = {
                        'name': new_cat_id,
                        'topics': new_topics
                    }
                    print(f"  新增分类: {new_cat_id} ({len(new_topics)} 主题)")
        else:
            if category_id not in graph['categories']:
                graph['categories'][category_id] = {
                    'name': category_id,
                    'topics': []
                }
            graph['categories'][category_id]['topics'].extend(topics)
            stats['synced'] += len(topics)
    
    # 保存
    print("保存更新...")
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    return stats


def print_stats(stats):
    """打印统计"""
    print("\n" + "="*60)
    print("同步完成统计")
    print("="*60)
    print(f"topics.json 总主题: {stats['total_topics']}")
    print(f"原 knowledge_graph 主题: {stats['existing']}")
    print(f"跳过(已存在): {stats['skipped']}")
    print(f"待同步: {stats['to_sync']}")
    print(f"已同步: {stats['synced']}")
    
    if stats['by_category']:
        print("\n按分类同步:")
        for cat, count in sorted(stats['by_category'].items(), key=lambda x: -x[1]):
            print(f"  {cat}: +{count}")
    
    # 重新统计总数
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    total_in_graph = sum(len(cat.get('topics', [])) for cat in graph['categories'].values())
    print(f"\n同步后 knowledge_graph 总主题: {total_in_graph}")
    print(f"覆盖率: {total_in_graph / stats['total_topics'] * 100:.1f}%")


def main():
    print("="*60)
    print("topics.json → knowledge_graph.json 同步")
    print("="*60)
    print()
    
    stats = sync_topics()
    print_stats(stats)
    
    print("\n✅ 同步完成!")
    print(f"\n提示: 新同步的主题(concepts/practices为空)需要后续学习填充内容。")


if __name__ == "__main__":
    main()
