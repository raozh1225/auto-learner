#!/usr/bin/env python3
"""
Search Executor - 搜索执行器
实际执行 SearXNG 搜索，返回结构化结果
"""

import json
import os
import subprocess
import glob
from datetime import datetime

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEARXNG_BASE = os.path.join(os.path.dirname(os.path.dirname(SKILL_DIR)), "skills")

def find_searxng_script():
    """动态查找 SearXNG script 路径"""
    pattern = os.path.join(SEARXNG_BASE, "searxng-*", "scripts", "searxng.py")
    matches = glob.glob(pattern)
    if matches:
        return matches[0]
    raise FileNotFoundError("SearXNG skill not found")


def search_with_searxng(query: str, limit: int = 10, category: str = "general") -> dict:
    """执行 SearXNG 搜索"""
    searxng_script = find_searxng_script()
    
    try:
        result = subprocess.run(
            ["python", searxng_script, "search", query, "-n", str(limit), "-c", category, "-f", "json"],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            return {
                "success": True,
                "query": query,
                "results": data.get("results", []),
                "total": data.get("number_of_results", 0),
                "timestamp": datetime.now().isoformat()
            }
        else:
            return {"success": False, "error": result.stderr, "query": query}
    except Exception as e:
        return {"success": False, "error": str(e), "query": query}


def batch_search(queries: list, limit_per_query: int = 10) -> list:
    """批量搜索多个查询"""
    all_results = []
    
    for query in queries:
        print(f"🔍 Searching: {query}")
        result = search_with_searxng(query, limit=limit_per_query)
        
        if result.get("success"):
            print(f"   ✅ Found {len(result.get('results', []))} results")
            all_results.append(result)
        else:
            print(f"   ❌ Error: {result.get('error', 'Unknown')}")
    
    return all_results


def filter_quality_results(results: list, min_engines: int = 2) -> list:
    """过滤高质量结果（多引擎聚合）"""
    filtered = []
    for result in results:
        engines = result.get("results", [])
        quality_items = [r for r in engines if len(r.get("engines", [])) >= min_engines]
        if quality_items:
            filtered.extend(quality_items[:3])
    return filtered[:10]


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Search Executor")
    parser.add_argument("query", nargs="+", help="Search query")
    parser.add_argument("-n", "--limit", type=int, default=10, help="Results limit")
    parser.add_argument("-c", "--category", default="general", help="Search category")
    parser.add_argument("-o", "--output", help="Output JSON file")
    
    args = parser.parse_args()
    query = " ".join(args.query)
    
    result = search_with_searxng(query, limit=args.limit, category=args.category)
    
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"✅ Results saved to: {args.output}")
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
