#!/usr/bin/env python3
"""
Knowledge Extractor - 知识提取器
支持 LLM 提取和规则提取两种模式
"""

import json
import os
import re
import sys
import httpx
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(SKILL_DIR, "references", "quality_config.json")


_config_cache = None


def load_config():
    global _config_cache
    if _config_cache is None:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            _config_cache = json.load(f)
    return _config_cache


def classify_source(url: str) -> str:
    """根据 URL 分类来源权威性"""
    config = load_config()
    domains = config["source_quality_rules"]["authoritative_domains"]
    
    url_lower = url.lower()
    
    for level, patterns in domains.items():
        for pattern in patterns:
            if pattern in url_lower:
                return level
    
    return "未知"


def calculate_quality_score(result: dict) -> float:
    """计算结果质量分数"""
    score = 0.0
    
    url = result.get("url", "")
    engines = result.get("engines", [])
    title = result.get("title", "")
    
    # 来源权威性
    source_level = classify_source(url)
    score += {"顶级": 1.0, "高": 0.8, "中": 0.5, "低": 0.2, "未知": 0.1}.get(source_level, 0.1)
    
    # 多引擎聚合
    score += min(len(engines) * 0.1, 0.5)
    
    # 标题质量（包含技术术语）
    tech_keywords = ["best practices", "tutorial", "guide", "documentation", "official"]
    if any(kw in title.lower() for kw in tech_keywords):
        score += 0.2
    
    return min(score, 2.0)


def filter_quality_results(results: list, min_score: float = 0.6) -> list:
    """过滤高质量结果"""
    scored = []
    for r in results:
        score = calculate_quality_score(r)
        scored.append({**r, "quality_score": score})
    
    filtered = [r for r in scored if r["quality_score"] >= min_score]
    filtered.sort(key=lambda x: x["quality_score"], reverse=True)
    
    return filtered


def get_llm_config():
    """从环境变量或配置获取 LLM 配置"""
    # 尝试从 config.py 导入
    try:
        sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))
        from config import LLM
        return {
            "base_url": LLM.get("base_url", "http://localhost:1234/v1"),
            "api_key": LLM.get("api_key", ""),
            "model": LLM.get("model", "qwen3.5-35b-a3b"),
            "timeout": LLM.get("timeout", 300),
        }
    except ImportError:
        # 回退到环境变量
        return {
            "base_url": os.environ.get("LLM_BASE_URL", "http://localhost:1234/v1"),
            "api_key": os.environ.get("LLM_API_KEY", ""),
            "model": os.environ.get("LLM_MODEL", "qwen3.5-35b-a3b"),
            "timeout": int(os.environ.get("LLM_TIMEOUT", "300")),
        }


def extract_with_llm(results: list, api_key: str = None, model: str = None, use_local: bool = True) -> dict:
    """使用 LLM 提取知识要点
    
    优化策略：
    1. 精简 prompt，减少 token
    2. 只取 2 个高质量结果
    3. 短内容摘要
    """
    
    # 获取 LLM 配置
    llm_config = get_llm_config()
    
    # 确定使用哪个 LLM
    if use_local:
        base_url = llm_config["base_url"]
        api_key = api_key or llm_config["api_key"]
        model_name = model or llm_config["model"]
        timeout = llm_config.get("timeout", 300)
    else:
        if not api_key:
            api_key = os.getenv("OPENAI_API_KEY")
        base_url = "https://api.openai.com/v1"
        model_name = model or "gpt-3.5-turbo"
        timeout = 60
    
    if not api_key:
        return {"error": "No API key provided", "extracted": []}
    
    # 只取 Top 2 高质量结果（优化 token）
    top_results = []
    for r in results[:6]:  # 从前6个中选2个高质量的
        if len(top_results) >= 2:
            break
        # 精简内容
        top_results.append({
            "title": r.get("title", "")[:50],
            "content": r.get("content", "")[:100]  # 缩短内容
        })
    
    # 精简 prompt
    extraction_template = """从以下技术文章提取关键知识，输出JSON：

文章1：{t1}
内容：{c1}

文章2：{t2}
内容：{c2}

输出格式（只输出JSON）：
{{"核心概念":["..."],"最佳实践":["..."],"模板清单":["..."]}}"""
    
    # 精简 prompt
    t1 = top_results[0].get("title", "") if len(top_results) > 0 else ""
    c1 = top_results[0].get("content", "") if len(top_results) > 0 else ""
    t2 = top_results[1].get("title", "") if len(top_results) > 1 else ""
    c2 = top_results[1].get("content", "") if len(top_results) > 1 else ""
    
    prompt = extraction_template.format(t1=t1, c1=c1, t2=t2, c2=c2)
    
    try:
        response = httpx.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": model_name,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3
            },
            timeout=timeout
        )
        
        if response.status_code == 200:
            content = response.json()["choices"][0]["message"]["content"]
            
            # 清理思考过程标签和代码块标记
            import re
            content = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL)
            content = content.strip()
            
            # 清理 JSON 代码块标记
            if content.startswith("```"):
                content = re.sub(r'^```\w*\n?', '', content)
                content = re.sub(r'\n?```$', '', content)
            
            content = content.strip()
            
            # 尝试解析 JSON
            try:
                extracted = json.loads(content)
                return {"success": True, "extracted": extracted, "sources": top_results}
            except:
                return {"success": False, "error": "Failed to parse JSON", "raw": content[:500]}
        else:
            return {"success": False, "error": f"API error: {response.status_code}", "detail": response.text[:200]}
            
    except Exception as e:
        return {"success": False, "error": str(e)}


def extract_with_rules(results: list, topic: str = "") -> dict:
    """使用规则提取知识要点（无需 LLM）"""
    
    config = load_config()
    keywords = config.get("extraction_keywords", {})
    
    extracted = {
        "core_concepts": [],
        "best_practices": [],
        "templates": [],
        "key_takeaways": []
    }
    
    for result in results[:5]:
        content = result.get("content", "") + " " + result.get("title", "")
        
        # 提取最佳实践
        if "best practice" in content.lower() or "最佳实践" in content:
            extracted["best_practices"].append(result.get("title", "")[:100])
        
        # 提取模板
        if "template" in content.lower() or "模板" in content:
            extracted["templates"].append(result.get("title", "")[:100])
        
        # 提取检查清单
        if "checklist" in content.lower() or "检查清单" in content:
            extracted["templates"].append(result.get("title", "")[:100])
    
    # 去重
    for key in extracted:
        extracted[key] = list(dict.fromkeys(extracted[key]))
    
    return {"success": True, "extracted": extracted, "mode": "rules"}


def generate_knowledge_report(topic: str, results: list, extracted: dict) -> str:
    """生成结构化知识报告"""
    
    report = f"""# {topic} 知识要点

## 来源权威性分析

| 来源 | 标题 | 质量分 |
|------|------|--------|
"""
    
    for r in results[:5]:
        score = r.get("quality_score", 0)
        title = r.get("title", "")[:40]
        report += f"| {r.get('url', '')[:30]}... | {title}... | {score:.1f} |\n"
    
    extracted_data = extracted.get("extracted", {})
    
    if extracted_data.get("core_concepts"):
        report += "\n## 核心概念\n\n"
        for concept in extracted_data["core_concepts"]:
            report += f"- {concept}\n"
    
    if extracted_data.get("best_practices"):
        report += "\n## 最佳实践\n\n"
        for practice in extracted_data["best_practices"]:
            report += f"- {practice}\n"
    
    if extracted_data.get("templates"):
        report += "\n## 模板/检查清单\n\n"
        for template in extracted_data["templates"]:
            report += f"- {template}\n"
    
    if extracted_data.get("key_takeaways"):
        report += "\n## 关键要点\n\n"
        for takeaway in extracted_data["key_takeaways"]:
            report += f"- {takeaway}\n"
    
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Knowledge Extractor")
    parser.add_argument("-q", "--query", required=True, help="Search query")
    parser.add_argument("-r", "--results", required=True, help="Results JSON file")
    parser.add_argument("--llm", action="store_true", help="Use LLM extraction")
    parser.add_argument("--local", action="store_true", default=True, help="Use local LLM (default: True)")
    parser.add_argument("--openai", action="store_true", help="Use OpenAI LLM instead of local")
    parser.add_argument("--api-key", help="API key (for OpenAI)")
    parser.add_argument("--model", help="Model name")
    parser.add_argument("-o", "--output", help="Output file")
    
    args = parser.parse_args()
    
    with open(args.results, "r", encoding="utf-8") as f:
        results = json.load(f).get("results", [])
    
    # 过滤高质量结果
    quality_results = filter_quality_results(results)
    print(f"Found {len(quality_results)} quality results (score >= 0.6)")
    
    # 提取知识
    if args.llm:
        use_local = args.local and not args.openai
        if use_local:
            print("Using LOCAL LLM extraction...")
        else:
            print("Using OpenAI LLM extraction...")
        extracted = extract_with_llm(
            quality_results, 
            api_key=args.api_key, 
            model=args.model,
            use_local=use_local
        )
    else:
        print("Using rules extraction...")
        extracted = extract_with_rules(quality_results, args.query)
    
    if extracted.get("success"):
        report = generate_knowledge_report(args.query, quality_results, extracted)
        
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(report)
            print(f"Report saved to: {args.output}")
        else:
            print(report)
    else:
        print(f"Extraction failed: {extracted.get('error')}")
        if extracted.get('raw'):
            print(f"Raw output: {extracted.get('raw')}")


if __name__ == "__main__":
    main()
