#!/usr/bin/env python3
"""
Mass Learning - 大规模学习系统
每日学习 100+ 篇文章，深度扩展知识点，构建完整知识体系
"""

import json
import os
import sys
import glob
import subprocess
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

os.environ.setdefault("SEARXNG_URL", "http://localhost:18452")

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEARXNG_BASE = os.path.join(os.path.dirname(os.path.dirname(SKILL_DIR)), "skills")
OUTPUT_DIR = os.path.join(SKILL_DIR, "output")
DAILY_DIR = os.path.join(OUTPUT_DIR, f"daily_{datetime.now().strftime('%Y%m%d')}")


def find_searxng_script():
    """动态查找 SearXNG script"""
    pattern = os.path.join(SEARXNG_BASE, "searxng-*", "scripts", "searxng.py")
    matches = glob.glob(pattern)
    if matches:
        return matches[0]
    raise FileNotFoundError("SearXNG skill not found")


def search_once(query: str, limit: int = 10) -> list:
    """执行单次搜索"""
    searxng = find_searxng_script()
    try:
        result = subprocess.run(
            ["python", searxng, "search", query, "-n", str(limit), "-f", "json"],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            return data.get("results", [])
    except Exception as e:
        logger.warning(f"Unexpected error in mass_learning.py:50: {e}")
    return []


def batch_search(queries: list, max_workers: int = 3) -> list:
    """批量搜索 - 降低并发避免超时"""
    all_results = []
    
    print(f"   并发数: {max_workers}")
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(search_once, q, 10): q for q in queries}
        
        completed = 0
        for future in as_completed(futures):
            completed += 1
            if completed % 5 == 0:
                print(f"   进度: {completed}/{len(queries)}")
            try:
                results = future.result(timeout=35)
                all_results.extend(results)
            except Exception as e:
                print(f"   ⚠️ 搜索失败: {str(e)[:50]}")
    
    return all_results


def extract_all_topics(results: list) -> list:
    """从所有结果中提取知识点"""
    import re
    
    keywords = [
        "PRD", "User Story", "Acceptance Criteria", "MVP", "B2B SaaS",
        "multi-tenant", "API Design", "RESTful", "GraphQL", "DDD",
        "Microservices", "Agile", "Scrum", "Kanban", "UML", "流程图",
        "Data Model", "ERD", "SLA", "Performance", "Security",
        "OKR", "Roadmap", "Stakeholder", "Prioritization",
        "Requirements", "Design Pattern", "Architecture",
        "Database", "SQL", "NoSQL", "Redis", "MongoDB", "PostgreSQL",
        "Docker", "Kubernetes", "CI/CD", "GitOps",
        "Testing", "Unit Test", "E2E", "Integration Test",
        "Load Testing", "Security Test", "Penetration Testing",
        "Monitoring", "Logging", "Alerting",
        "灰度发布", "A/B Test", "Feature Flag",
    ]
    
    found = set()
    for r in results[:100]:
        content = (r.get("title", "") + " " + r.get("content", "")).lower()
        
        for kw in keywords:
            if kw.lower() in content:
                found.add(kw)
    
    return list(found)


def generate_mass_queries(base_topic: str, keywords: list) -> list:
    """生成海量查询"""
    queries = []
    
    # 基础查询（不使用年份以获得更广泛的结果）
    queries.append(f"{base_topic} best practices")
    queries.append(f"{base_topic} methodology")
    queries.append(f"{base_topic} tutorial")
    queries.append(f"{base_topic} guide")
    queries.append(f"{base_topic} patterns")
    
    # 扩展查询
    for kw in keywords[:20]:
        queries.append(f"{base_topic} {kw}")
        queries.append(f"{kw} best practices")
        queries.append(f"{kw} implementation")
    
    # 长尾查询
    for kw in keywords[:10]:
        queries.append(f"how to {kw}")
        queries.append(f"{kw} examples")
        queries.append(f"{kw} vs alternatives")
    
    return list(dict.fromkeys(queries))[:50]


def deduplicate_results(results: list) -> list:
    """去重"""
    seen = set()
    unique = []
    
    for r in results:
        url = r.get("url", "")
        if url and url not in seen:
            seen.add(url)
            unique.append(r)
    
    return unique


def save_daily_report(topic: str, queries: list, results: list, keywords: list):
    """保存每日学习报告"""
    os.makedirs(DAILY_DIR, exist_ok=True)
    
    report = {
        "topic": topic,
        "date": datetime.now().isoformat(),
        "queries_count": len(queries),
        "results_count": len(results),
        "keywords": keywords,
        "results": [
            {
                "title": r.get("title", "")[:100],
                "url": r.get("url", ""),
                "content": r.get("content", "")[:200],
                "engines": r.get("engines", [])
            }
            for r in results[:100]
        ]
    }
    
    filename = f"{topic.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = os.path.join(DAILY_DIR, filename)
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    # 生成 Markdown 摘要
    md_file = filepath.replace(".json", ".md")
    with open(md_file, "w", encoding="utf-8") as f:
        f.write(f"# {topic} 每日学习报告\n\n")
        f.write(f"**日期**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"## 统计\n\n")
        f.write(f"- 查询数: {len(queries)}\n")
        f.write(f"- 获取文章: {len(results)}\n")
        f.write(f"- 关键词: {len(keywords)}\n\n")
        f.write(f"## 识别关键词\n\n")
        for kw in keywords:
            f.write(f"- {kw}\n")
        f.write(f"\n## 文章列表\n\n")
        for i, r in enumerate(results[:50], 1):
            f.write(f"### {i}. {r.get('title', '')[:60]}\n")
            f.write(f"- URL: {r.get('url', '')}\n")
            f.write(f"- 引擎: {', '.join(r.get('engines', [])[:3])}\n\n")
    
    return filepath, md_file


def mass_learn(topic: str, target_articles: int = 100):
    """大规模学习主函数"""
    
    print(f"""
╔══════════════════════════════════════════════════════╗
║         📚 大规模学习系统 v1.0                     ║
║         目标: {target_articles}+ 篇文章                              ║
╚══════════════════════════════════════════════════════╝
""")
    
    os.makedirs(DAILY_DIR, exist_ok=True)
    
    # Step 1: 初始搜索
    print(f"\n📡 Step 1: 初始搜索...")
    initial_queries = [
        f"{topic} best practices",
        f"{topic} methodology",
        f"{topic} guide",
        f"{topic} patterns",
        f"{topic} tutorial"
    ]
    
    initial_results = []
    for q in initial_queries:
        print(f"   Searching: {q[:40]}...")
        results = search_once(q, 15)
        initial_results.extend(results)
        print(f"       +{len(results)} results")
    
    print(f"   初始获取: {len(initial_results)} 条")
    
    # Step 2: 提取关键词
    print(f"\n📌 Step 2: 提取关键词...")
    keywords = extract_all_topics(initial_results)
    print(f"   识别关键词: {len(keywords)} 个")
    for kw in keywords[:10]:
        print(f"      - {kw}")
    
    # Step 3: 生成海量查询
    print(f"\n🔍 Step 3: 生成批量查询...")
    mass_queries = generate_mass_queries(topic, keywords)
    print(f"   生成查询: {len(mass_queries)} 个")
    
    # Step 4: 批量搜索
    print(f"\n📚 Step 4: 批量搜索中...")
    batch_results = batch_search(mass_queries[:50], max_workers=4)
    print(f"   获取结果: {len(batch_results)} 条")
    
    # Step 5: 合并去重
    print(f"\n🔧 Step 5: 合并去重...")
    all_results = deduplicate_results(initial_results + batch_results)
    print(f"   去重后: {len(all_results)} 条")
    
    # Step 6: 深度扩展（可选）
    if len(all_results) >= 50:
        print(f"\n🚀 Step 6: 深度扩展...")
        
        # 从高质量结果中再提取关键词
        extra_keywords = extract_all_topics(all_results[:50])
        extra_queries = generate_mass_queries(topic, extra_keywords)
        
        extra_results = batch_search(extra_queries[:30], max_workers=3)
        all_results = deduplicate_results(all_results + extra_results)
        
        print(f"   扩展后总计: {len(all_results)} 条")
    
    # Step 7: 保存报告
    print(f"\n💾 Step 7: 保存报告...")
    json_file, md_file = save_daily_report(topic, mass_queries, all_results, keywords)
    
    print(f"""
╔══════════════════════════════════════════════════════╗
║         ✅ 大规模学习完成！                        ║
╚══════════════════════════════════════════════════════╝

📊 统计:
   - 查询次数: {len(mass_queries)}
   - 获取文章: {len(all_results)}
   - 关键词: {len(keywords)}

📁 输出:
   - JSON: {json_file}
   - Markdown: {md_file}

📂 每日目录: {DAILY_DIR}
""")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Mass Learning")
    parser.add_argument("-t", "--topic", required=True, help="学习主题")
    parser.add_argument("-n", "--number", type=int, default=100, help="目标文章数")
    parser.add_argument("-w", "--workers", type=int, default=8, help="并发数")
    
    args = parser.parse_args()
    
    mass_learn(args.topic, args.number)


if __name__ == "__main__":
    main()
