#!/usr/bin/env python3
"""
从 structured_practices 提取设计模式并补充到各个主题
"""

import json
import os
from datetime import datetime

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")

DOMAIN_PATTERN_KEYWORDS = {
    'product-planning': ['路线图', 'OKR', '产品规划', '目标设定', '里程碑'],
    'req-analysis': ['需求', '用户故事', '需求评审', '需求获取', '需求分析'],
    'api-design': ['API', '接口', 'REST', '版本控制'],
    'frontend-dev': ['组件', '状态管理', '性能', 'React', 'Vue'],
    'backend-dev': ['后端', 'API', '认证', '业务逻辑'],
    'database': ['数据库', 'SQL', '索引', '查询优化'],
    'devops': ['CI/CD', '部署', '容器', '自动化'],
    'testing': ['测试', '用例', '测试策略', '自动化测试'],
    'security': ['安全', '漏洞', '加固', '认证'],
    'tech-architecture': ['架构', '微服务', 'DDD', '设计模式'],
    'monitoring': ['监控', '日志', '告警', '可观测性'],
    'release': ['发布', '灰度', '回滚', '版本'],
    'b2b-saas': ['SaaS', '多租户', 'RBAC', 'SSO'],
    'ui-design': ['UI', 'UX', '原型', '交互', '设计系统'],
}


def extract_patterns_from_structured_practices(graph):
    """从 structured_practices 提取设计模式"""
    patterns_by_domain = {}
    
    structured_practices = graph.get("entities", {}).get("structured_practices", {})
    
    for domain, data in structured_practices.items():
        if domain == "meta":
            continue
        
        practices = data.get("practices", {})
        domain_patterns = []
        
        for name, info in practices.items():
            description = info.get("description", "")
            pitfalls = info.get("pitfalls", [])
            steps = info.get("steps", [])
            
            pattern = {
                "name": name,
                "description": description[:100] if description else "",
                "steps_count": len(steps) if steps else 0,
                "pitfalls_count": len(pitfalls) if pitfalls else 0
            }
            domain_patterns.append(pattern)
        
        patterns_by_domain[domain] = domain_patterns
    
    return patterns_by_domain


def add_patterns_to_topics(graph, patterns_by_domain):
    """将设计模式添加到相关主题"""
    added_count = 0
    
    for cat_id, category in graph.get("categories", {}).items():
        domain_patterns = patterns_by_domain.get(cat_id, [])
        
        if not domain_patterns:
            domain_keywords = DOMAIN_PATTERN_KEYWORDS.get(cat_id, [])
            for other_domain, patterns in patterns_by_domain.items():
                if any(kw in patterns[0].get("name", "") if patterns else False for kw in domain_keywords):
                    domain_patterns.extend(patterns)
                    break
        
        if domain_patterns and category.get("topics"):
            first_topic = category["topics"][0]
            if "patterns" not in first_topic:
                first_topic["patterns"] = []
            
            for pattern in domain_patterns[:3]:
                pattern_name = pattern.get("name", "")
                if pattern_name and pattern_name not in first_topic.get("patterns", []):
                    first_topic["patterns"].append(pattern_name)
                    added_count += 1
    
    return added_count


def main():
    print("=" * 60)
    print("Extract Patterns from Structured Practices")
    print("=" * 60)
    
    with open(GRAPH_FILE, "r", encoding="utf-8") as f:
        graph = json.load(f)
    
    print("\n[1] Extracting patterns...")
    patterns_by_domain = extract_patterns_from_structured_practices(graph)
    
    for domain, patterns in patterns_by_domain.items():
        print(f"  {domain}: {len(patterns)} patterns")
    
    print("\n[2] Adding patterns to topics...")
    added = add_patterns_to_topics(graph, patterns_by_domain)
    print(f"  Added {added} patterns to topics")
    
    print("\n[3] Saving...")
    graph["patterns_extracted_at"] = datetime.now().isoformat()
    
    backup_file = GRAPH_FILE + f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)
    print(f"  Backup: {backup_file}")
    
    with open(GRAPH_FILE, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)
    print(f"  Saved: {GRAPH_FILE}")
    
    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)


if __name__ == "__main__":
    main()
