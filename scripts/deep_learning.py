#!/usr/bin/env python3
"""
Deep Learning - 深度学习模块
根据初始搜索结果中的关键知识点，进行扩展搜索和深度学习
"""

import json
import os
import sys
import glob

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEARXNG_BASE = os.path.join(os.path.dirname(os.path.dirname(SKILL_DIR)), "skills")


def find_searxng_script():
    """动态查找 SearXNG script"""
    pattern = os.path.join(SEARXNG_BASE, "searxng-*", "scripts", "searxng.py")
    matches = glob.glob(pattern)
    if matches:
        return matches[0]
    raise FileNotFoundError("SearXNG skill not found")


def extract_key_topics_from_results(results: list) -> list:
    """从搜索结果中提取关键知识点作为扩展主题"""
    key_topics = []
    
    for r in results[:15]:
        title = r.get("title", "")
        content = r.get("content", "")
        
        # 提取可能的技术术语和概念 - 扩展中英文模式
        import re
        
        # 常见知识模式 - 中英文
        patterns = [
            # 英文模式
            r'\b(PRD|Product Requirements Document)\b',
            r'\b(User Story|User Stories)\b',
            r'\b(Acceptance Criteria)\b',
            r'\b(MVP|Minimum Viable Product)\b',
            r'\b(B2B SaaS|SaaS)\b',
            r'\b(multi-tenant|Multi-Tenant)\b',
            r'\b(API Design|RESTful API|GraphQL)\b',
            r'\b(DDD|Domain Driven Design)\b',
            r'\b(Microservices|Micro-service)\b',
            r'\b(Agile|Scrum|Kanban)\b',
            r'\b(UML|Diagram|Flowchart)\b',
            r'\b(Data Model|ERD|Entity)\b',
            r'\b(SLA|Performance|Security)\b',
            r'\b(OKR|Objectives and Key Results)\b',
            r'\b(Roadmap|Product Strategy)\b',
            r'\b(Stakeholder|利益相关者)\b',
            r'\b(Prioritization|Priority)\b',
            r'\b(Use Case)\b',
            # 中文模式
            r'需求分析',
            r'产品规划',
            r'用户故事',
            r'验收标准',
            r'最小可行产品',
            r'多租户',
            r'微服务',
            r'系统设计',
            r'架构设计',
            r'数据库设计',
            r'API设计',
            r'接口设计',
            r'测试用例',
            r'性能测试',
            r'安全测试',
            r'灰度发布',
            r'监控日志',
        ]
        
        combined = title + " " + content
        found = set()
        
        for pattern in patterns:
            matches = re.findall(pattern, combined, re.IGNORECASE)
            for m in matches:
                if isinstance(m, tuple):
                    for item in m:
                        if item:
                            found.add(item.strip())
                else:
                    found.add(m.strip())
        
        for topic in found:
            if topic and len(topic) > 1:
                key_topics.append(topic)
    
    # 去重并返回
    return list(dict.fromkeys(key_topics))[:10]


def generate_expand_queries(base_topic: str, key_topics: list) -> list:
    """生成扩展搜索查询"""
    queries = []
    
    for topic in key_topics[:5]:
        queries.append(f"{base_topic} {topic} best practices")
        queries.append(f"{topic} methodology")
    
    return queries


def deep_search(base_topic: str, initial_results: list, max_expand: int = 3) -> dict:
    """深度搜索：初始搜索 + 扩展搜索"""
    searxng = find_searxng_script()
    
    # 1. 提取关键知识点
    key_topics = extract_key_topics_from_results(initial_results)
    print(f"\n📌 识别关键知识点: {key_topics[:5]}")
    
    # 2. 生成扩展查询
    expand_queries = generate_expand_queries(base_topic, key_topics)
    print(f"\n🔍 生成扩展搜索查询: {len(expand_queries)} 个")
    
    # 3. 执行扩展搜索
    all_results = list(initial_results)
    import subprocess
    
    for i, query in enumerate(expand_queries[:max_expand * 2]):
        print(f"   [{i+1}] {query[:50]}...")
        try:
            result = subprocess.run(
                ["python", searxng, "search", query, "-n", "5", "-f", "json"],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                results = data.get("results", [])
                all_results.extend(results)
                print(f"       ✅ +{len(results)} results")
        except Exception as e:
            print(f"       ❌ {str(e)[:30]}")
    
    # 4. 去重
    seen = set()
    unique_results = []
    for r in all_results:
        url = r.get("url", "")
        if url and url not in seen:
            seen.add(url)
            unique_results.append(r)
    
    return {
        "base_topic": base_topic,
        "key_topics": key_topics,
        "expand_queries": expand_queries[:max_expand * 2],
        "total_results": len(unique_results),
        "results": unique_results[:30]
    }


def save_deep_learning_report(deep_data: dict, output_file: str):
    """保存深度学习报告"""
    content = f"""# 深度学习报告 - {deep_data['base_topic']}

## 关键知识点（从初始搜索中识别）

"""
    for i, topic in enumerate(deep_data["key_topics"], 1):
        content += f"{i}. {topic}\n"
    
    content += f"""
## 扩展搜索

共执行 {len(deep_data['expand_queries'])} 个扩展查询

"""
    for i, query in enumerate(deep_data["expand_queries"], 1):
        content += f"{i}. {query}\n"
    
    content += f"""
## 搜索结果

共获取 {deep_data['total_results']} 条结果（去重后）

"""
    for i, r in enumerate(deep_data["results"][:15], 1):
        title = r.get("title", "")[:60]
        url = r.get("url", "")[:50]
        content += f"### {i}. {title}\n"
        content += f"- {url}...\n\n"
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(content)
    
    return output_file


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Deep Learning")
    parser.add_argument("-t", "--topic", required=True, help="Base topic")
    parser.add_argument("-r", "--results", required=True, help="Initial results JSON")
    parser.add_argument("-m", "--max", type=int, default=3, help="Max expansions")
    parser.add_argument("-o", "--output", help="Output file")
    
    args = parser.parse_args()
    
    # 加载初始结果
    with open(args.results, "r", encoding="utf-8") as f:
        data = json.load(f)
        initial_results = data.get("results", [])
    
    print(f"\n{'='*50}")
    print(f"  深度学习: {args.topic}")
    print(f"  初始结果: {len(initial_results)} 条")
    print(f"{'='*50}\n")
    
    # 执行深度搜索
    deep_data = deep_search(args.topic, initial_results, max_expand=args.max)
    
    # 保存报告
    output_file = args.output or f"auto-learner/output/deep_learn_{args.topic}.md"
    save_deep_learning_report(deep_data, output_file)
    
    print(f"\n{'='*50}")
    print(f"✅ 深度学习完成!")
    print(f"   关键知识点: {len(deep_data['key_topics'])}")
    print(f"   总搜索结果: {deep_data['total_results']}")
    print(f"   报告: {output_file}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
