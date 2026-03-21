#!/usr/bin/env python3
"""
Auto-Learner 深度评估分析脚本 v4.1
同步后重新评估知识库状态
"""

import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

WORKSPACE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace"
SKILL_DIR = os.path.join(WORKSPACE, "auto-learner")
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")
TOPICS_FILE = os.path.join(SKILL_DIR, "references", "topics.json")
SKILL_DIR_PATH = r"C:\Users\Administrator\.openclaw-autoclaw\skills"


def analyze_knowledge_graph():
    """分析知识图谱"""
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    stats = {
        'categories': 0,
        'topics': 0,
        'concepts': 0,
        'practices': 0,
        'templates': 0,
        'patterns': 0,
        'empty_topics': 0,  # 无内容的空主题
        'short_practices': 0,
        'high_freq_concepts': 0,
        'polluted_items': 0,
        'by_category': {}
    }
    
    concept_counter = Counter()
    empty_topics_list = []
    polluted_items_list = []
    
    for cat_id, cat in graph.get('categories', {}).items():
        cat_stats = {
            'topics': 0,
            'concepts': 0,
            'practices': 0,
            'templates': 0,
            'empty': 0,
            'short_practices': 0
        }
        
        stats['categories'] += 1
        
        for topic in cat.get('topics', []):
            cat_stats['topics'] += 1
            stats['topics'] += 1
            
            concepts = topic.get('concepts', [])
            practices = topic.get('practices', [])
            templates = topic.get('templates', [])
            
            cat_stats['concepts'] += len(concepts)
            cat_stats['practices'] += len(practices)
            cat_stats['templates'] += len(templates)
            
            stats['concepts'] += len(concepts)
            stats['practices'] += len(practices)
            stats['templates'] += len(templates)
            
            # 统计模式
            patterns = topic.get('patterns', [])
            if patterns:
                stats['patterns'] += len(patterns)
            
            # 检查空主题
            if len(concepts) == 0 and len(practices) == 0:
                stats['empty_topics'] += 1
                cat_stats['empty'] += 1
                empty_topics_list.append(topic['id'])
            
            # 检查短实践
            for p in practices:
                if len(p) < 20:
                    stats['short_practices'] += 1
                    cat_stats['short_practices'] += 1
            
            # 检查污染
            for c in concepts:
                concept_counter[c] += 1
                if any(x in c.lower() for x in ['@', 'wait', '**', 'combat']):
                    stats['polluted_items'] += 1
                    polluted_items_list.append(f"{topic['id']}: {c[:30]}")
            
            for p in practices:
                if any(x in p.lower() for x in ['wait', '**output', '**practices']):
                    stats['polluted_items'] += 1
                    polluted_items_list.append(f"{topic['id']}: {p[:30]}")
        
        stats['by_category'][cat_id] = cat_stats
    
    # 统计高频概念
    for count in concept_counter.values():
        if count > 5:
            stats['high_freq_concepts'] += 1
    
    return stats, concept_counter, empty_topics_list, polluted_items_list


def analyze_skills():
    """分析 Skills"""
    auto_skills = [
        'api-design', 'b2b-saas', 'backend-dev', 'database', 'devops',
        'frontend-dev', 'monitoring', 'product-planning', 'release',
        'req-analysis', 'security', 'tech-architecture', 'testing', 'ui-design'
    ]
    
    skills_stats = []
    
    for skill_id in auto_skills:
        skill_path = os.path.join(SKILL_DIR_PATH, skill_id, 'SKILL.md')
        
        if os.path.exists(skill_path):
            size = os.path.getsize(skill_path)
            skills_stats.append({
                'id': skill_id,
                'installed': True,
                'size': size
            })
        else:
            skills_stats.append({
                'id': skill_id,
                'installed': False,
                'size': 0
            })
    
    return skills_stats


def analyze_quality_gaps():
    """分析质量差距"""
    gaps = []
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 1. 空主题分类
    empty_by_cat = defaultdict(int)
    for cat_id, cat in graph.get('categories', {}).items():
        for topic in cat.get('topics', []):
            if len(topic.get('concepts', [])) == 0:
                empty_by_cat[cat_id] += 1
    
    for cat_id, count in sorted(empty_by_cat.items(), key=lambda x: -x[1]):
        if count > 5:
            gaps.append({
                'type': 'empty_topics',
                'category': cat_id,
                'count': count,
                'severity': 'high' if count > 20 else 'medium',
                'description': f'{cat_id} 有 {count} 个空主题待填充'
            })
    
    # 2. 短实践分类
    short_by_cat = defaultdict(int)
    for cat_id, cat in graph.get('categories', {}).items():
        for topic in cat.get('topics', []):
            for p in topic.get('practices', []):
                if len(p) < 20:
                    short_by_cat[cat_id] += 1
    
    for cat_id, count in sorted(short_by_cat.items(), key=lambda x: -x[1]):
        if count > 20:
            gaps.append({
                'type': 'short_practices',
                'category': cat_id,
                'count': count,
                'severity': 'high' if count > 50 else 'medium',
                'description': f'{cat_id} 有 {count} 个短实践待扩展'
            })
    
    # 3. 低覆盖分类
    cat_coverage = {}
    for cat_id, cat in graph.get('categories', {}).items():
        total = len(cat.get('topics', []))
        filled = sum(1 for t in cat.get('topics', []) if len(t.get('concepts', [])) > 0)
        coverage = filled / total if total > 0 else 0
        cat_coverage[cat_id] = {'total': total, 'filled': filled, 'coverage': coverage}
    
    for cat_id, cov in sorted(cat_coverage.items(), key=lambda x: x[1]['coverage']):
        if cov['coverage'] < 0.5 and cov['total'] > 5:
            gaps.append({
                'type': 'low_coverage',
                'category': cat_id,
                'count': cov['filled'],
                'total': cov['total'],
                'coverage': f"{cov['coverage']*100:.1f}%",
                'severity': 'critical' if cov['coverage'] < 0.3 else 'high',
                'description': f'{cat_id} 覆盖率仅 {cov["coverage"]*100:.1f}% ({cov["filled"]}/{cov["total"]})'
            })
    
    return gaps


def generate_report():
    """生成完整报告"""
    
    print("="*70)
    print("Auto-Learner 深度评估分析报告 v4.1")
    print("="*70)
    print(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 1. 知识图谱分析
    print("="*70)
    print("一、知识图谱分析")
    print("="*70)
    
    stats, concept_counter, empty_list, polluted_list = analyze_knowledge_graph()
    
    print(f"""
【核心指标】
- 分类数: {stats['categories']}
- 主题总数: {stats['topics']}
- 概念总数: {stats['concepts']}
- 实践总数: {stats['practices']}
- 模板总数: {stats['templates']}
- 模式总数: {stats['patterns']}

【质量问题】
- 空主题数(无内容): {stats['empty_topics']}
- 短实践数(<20字符): {stats['short_practices']}
- 高频概念(>5次): {stats['high_freq_concepts']}
- 污染数据: {stats['polluted_items']}

【空主题比例】: {stats['empty_topics']/stats['topics']*100:.1f}%
【内容填充率】: {(stats['topics']-stats['empty_topics'])/stats['topics']*100:.1f}%
""")
    
    print("\n【分类详情】")
    print(f"{'分类':<20} {'主题':<6} {'概念':<6} {'实践':<6} {'模板':<6} {'空主题':<6} {'短实践':<6}")
    print("-" * 70)
    
    for cat_id, cat_stats in sorted(stats['by_category'].items(), key=lambda x: -x[1]['topics']):
        print(f"{cat_id:<20} {cat_stats['topics']:<6} {cat_stats['concepts']:<6} "
              f"{cat_stats['practices']:<6} {cat_stats['templates']:<6} "
              f"{cat_stats['empty']:<6} {cat_stats['short_practices']:<6}")
    
    # 2. Skills 分析
    print("\n" + "="*70)
    print("二、Skills 分析")
    print("="*70)
    
    skills = analyze_skills()
    installed = sum(1 for s in skills if s['installed'])
    
    print(f"\n已安装: {installed}/{len(skills)}")
    print()
    
    for skill in skills:
        status = "✅" if skill['installed'] else "❌"
        size_str = f"{skill['size']/1024:.1f}KB" if skill['size'] > 0 else "-"
        print(f"  {status} {skill['id']:<20} {size_str}")
    
    # 3. 质量差距分析
    print("\n" + "="*70)
    print("三、质量差距分析")
    print("="*70)
    
    gaps = analyze_quality_gaps()
    
    critical = [g for g in gaps if g['severity'] == 'critical']
    high = [g for g in gaps if g['severity'] == 'high']
    medium = [g for g in gaps if g['severity'] == 'medium']
    
    print(f"\n严重度分布: {len(critical)} 严重, {len(high)} 高, {len(medium)} 中")
    print()
    
    if critical:
        print("【严重问题】")
        for g in critical:
            print(f"  🔴 {g['description']}")
    
    if high:
        print("\n【高优先级问题】")
        for g in high:
            print(f"  🟠 {g['description']}")
    
    if medium:
        print("\n【中优先级问题】")
        for g in medium:
            print(f"  🟡 {g['description']}")
    
    # 4. 污染数据
    if polluted_list:
        print("\n" + "="*70)
        print("四、污染数据清单")
        print("="*70)
        for item in polluted_list[:10]:
            print(f"  ⚠️ {item}")
        if len(polluted_list) > 10:
            print(f"  ... 还有 {len(polluted_list)-10} 项")
    
    # 5. 空主题清单(按分类)
    print("\n" + "="*70)
    print("五、空主题清单(按分类)")
    print("="*70)
    
    empty_by_cat = defaultdict(list)
    for topic_id in empty_list:
        cat = topic_id.split('-')[0]
        empty_by_cat[cat].append(topic_id)
    
    for cat_id, topics in sorted(empty_by_cat.items(), key=lambda x: -len(x[1])):
        if topics:
            print(f"\n【{cat_id}】{len(topics)} 个空主题")
            for t in topics[:10]:
                print(f"  - {t}")
            if len(topics) > 10:
                print(f"  ... 还有 {len(topics)-10} 个")
    
    # 6. 生成优化建议
    print("\n" + "="*70)
    print("六、优化建议")
    print("="*70)
    
    print("""
【P0 - 紧急任务】
1. 填充空主题内容 - 需要学习系统批量填充 """ + str(stats['empty_topics']) + """ 个空主题
2. 清理污染数据 - """ + str(stats['polluted_items']) + """ 项数据需要清理

【P1 - 高优先级任务】
1. 扩展短实践 - """ + str(stats['short_practices']) + """ 个实践需要扩展
2. 提高低覆盖分类 - 部分分类覆盖率低于 50%

【P2 - 中优先级任务】
1. 完善模式内容 - 当前仅有 """ + str(stats['patterns']) + """ 个模式
2. 平衡分类分布 - 头部和尾部差异较大
""")
    
    return {
        'stats': stats,
        'skills_installed': installed,
        'skills_total': len(skills),
        'gaps': {
            'critical': len(critical),
            'high': len(high),
            'medium': len(medium)
        },
        'empty_topics': stats['empty_topics'],
        'short_practices': stats['short_practices'],
        'polluted_items': len(polluted_list)
    }


if __name__ == "__main__":
    results = generate_report()
    
    # 保存结果到文件
    report_file = os.path.join(SKILL_DIR, "output", f"DEEP_ANALYSIS_v4.1_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    os.makedirs(os.path.dirname(report_file), exist_ok=True)
    
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n\n📄 分析结果已保存到: {report_file}")
