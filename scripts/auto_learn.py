#!/usr/bin/env python3
"""
Auto-Learner 主脚本 - 完整版
执行完整自学习流程：选择主题 → 搜索 → 分析 → 更新 Skill

工作流：
1. 加载配置和知识库
2. 选择学习主题（跳过近期已学）
3. 执行搜索获取资料
4. 生成学习报告
5. 更新目标 Skill
6. 记录到知识库
"""

import json
import os
import subprocess
import sys
import glob
from datetime import datetime, timedelta

# Fix Windows console encoding
import os
import sys

# Set SearXNG URL if not already set
os.environ.setdefault("SEARXNG_URL", "http://localhost:18452")

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
SEARXNG_BASE = os.path.join(os.path.dirname(os.path.dirname(SKILL_DIR)), "skills")
TOPICS_FILE = os.path.join(SKILL_DIR, "references", "topics.json")
KB_FILE = os.path.join(SKILL_DIR, "references", "knowledge_base.json")
OUTPUT_DIR = os.path.join(SKILL_DIR, "output")


def find_searxng_script():
    """动态查找 SearXNG script"""
    pattern = os.path.join(SEARXNG_BASE, "searxng-*", "scripts", "searxng.py")
    matches = glob.glob(pattern)
    if matches:
        return matches[0]
    raise FileNotFoundError("SearXNG skill not found")


def load_topics():
    with open(TOPICS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_knowledge_base():
    if os.path.exists(KB_FILE):
        with open(KB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"learnings": [], "stats": {"total_topics_learned": 0}}


def save_knowledge_base(kb):
    with open(KB_FILE, "w", encoding="utf-8") as f:
        json.dump(kb, f, indent=2, ensure_ascii=False)


def get_recent_topics(kb, window_days=7):
    """获取近期已学习的主题"""
    recent = []
    cutoff = datetime.now() - timedelta(days=window_days)
    
    for learning in kb.get("learnings", []):
        try:
            learned_at = datetime.fromisoformat(learning.get("learned_at", ""))
            if learned_at > cutoff:
                recent.append(learning.get("topic_id"))
        except Exception as e:
            logger.warning(f"Unexpected error in auto_learn.py:78: {e}")
    
    return recent


def select_topic(topics, recent_topics):
    """选择学习主题 - 优先选择近期未学习的"""
    for topic in topics.get("topics", []):
        if topic.get("priority") == "high" and topic.get("id") not in recent_topics:
            return topic
    
    for topic in topics.get("topics", []):
        if topic.get("id") not in recent_topics:
            return topic
    
    return topics["topics"][0]


def get_search_queries(topic):
    """获取搜索查询"""
    if topic.get("search_queries"):
        return topic["search_queries"]
    
    from datetime import datetime
    current_year = datetime.now().year
    
    keywords = topic.get("keywords", [])
    depth = topic.get("depth", "advanced")
    
    return [
        f"{keywords[0]} {depth} {current_year}",
        f"{' '.join(keywords[:2])} best practices",
        f"{keywords[0]} tutorial"
    ]


def execute_search(query, limit=10):
    """执行单次搜索"""
    searxng = find_searxng_script()
    
    result = subprocess.run(
        ["python", searxng, "search", query, "-n", str(limit), "-f", "json"],
        capture_output=True,
        text=True,
        timeout=60
    )
    
    if result.returncode == 0:
        try:
            return json.loads(result.stdout)
        except:
            return {"error": "Parse error", "results": []}
    else:
        return {"error": result.stderr, "results": []}


def search_topic(queries):
    """搜索主题相关资料"""
    all_results = []
    
    print(f"\n{'='*50}")
    print(f"🔍 执行搜索...")
    print(f"{'='*50}")
    
    for query in queries:
        print(f"\n📡 Searching: {query}")
        data = execute_search(query)
        
        if "error" in data:
            print(f"   ❌ Error: {data['error']}")
            continue
        
        results = data.get("results", [])
        print(f"   ✅ Found {len(results)} results")
        
        for r in results[:3]:
            title = r.get("title", "N/A")[:60]
            url = r.get("url", "")[:50]
            engines = ", ".join(r.get("engines", [])[:3])
            print(f"      - {title}...")
            print(f"        [{engines}]")
        
        all_results.extend(results)
    
    return all_results


def generate_report(topic, search_results):
    """生成学习报告"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    date_str = datetime.now().strftime("%Y%m%d")
    report_file = os.path.join(OUTPUT_DIR, f"learn_report_{date_str}.md")
    
    keywords = ", ".join(topic.get("keywords", []))
    description = topic.get("description", "")
    target = topic.get("target_skill", "N/A")
    depth = topic.get("depth", "advanced").upper()
    
    sources = []
    for r in search_results[:10]:
        sources.append({
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "engines": r.get("engines", []),
            "content": r.get("content", "")[:200]
        })
    
    content = f"""# 学习报告 - {topic['name']}

**日期**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**主题 ID**: {topic.get('id', 'N/A')}
**深度**: {depth}
**目标 Skill**: {target}
**关键词**: {keywords}

---

## 📚 主题描述
{description}

---

## 🔍 搜索结果
共获取 {len(search_results)} 条结果，展示前 10 条：

"""
    for i, s in enumerate(sources, 1):
        content += f"### {i}. {s['title']}\n"
        content += f"- **来源**: {s['url'][:60]}...\n"
        content += f"- **引擎**: {', '.join(s['engines'][:3])}\n"
        content += f"- **摘要**: {s['content']}...\n\n"
    
    content += f"""---

## 📝 学习任务

请根据上述搜索结果，完成以下任务：

1. **深入阅读**：选取 3-5 篇高质量文章深入阅读
2. **提取知识**：总结至少 5 个核心知识点
3. **实践建议**：提取可直接使用的模板/检查清单
4. **Skill 改进**：识别可以融入 {target} 的具体改进点

### 输出要求

在下方追加以下内容到本报告：

```
## 📖 核心知识要点
（填写你的学习总结）

## 🛠️ 实践建议
（填写可直接使用的模板）

## 🎯 Skill 改进建议
（填写对目标 Skill 的具体改进）
```
"""
    
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(content)
    
    return report_file


def update_skill(topic, report_file):
    """调用 Skill 更新器"""
    target = topic.get("target_skill")
    if not target:
        print("⚠️ 未指定目标 Skill，跳过更新")
        return None
    
    updater = os.path.join(SCRIPTS_DIR, "skill_updater.py")
    
    result = subprocess.run(
        ["python", updater, "-r", report_file, "-s", target, "--topic-id", topic.get("id", "")],
        capture_output=True,
        text=True
    )
    
    return result.stdout


def record_learning(kb, topic, search_results):
    """记录学习历史"""
    kb["learnings"].append({
        "topic_id": topic.get("id"),
        "topic_name": topic.get("name"),
        "target_skill": topic.get("target_skill"),
        "depth": topic.get("depth"),
        "keywords": topic.get("keywords"),
        "results_count": len(search_results),
        "learned_at": datetime.now().isoformat()
    })
    
    kb["stats"]["total_topics_learned"] = len(kb["learnings"])
    kb["last_updated"] = datetime.now().isoformat()
    
    save_knowledge_base(kb)


def main():
    print("""
╔══════════════════════════════════════════════════════╗
║         🤖 Auto-Learner 自学习系统 v2.0              ║
╚══════════════════════════════════════════════════════╝
""")
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print("📂 加载配置...")
    topics = load_topics()
    kb = load_knowledge_base()
    
    recent_topics = get_recent_topics(kb)
    print(f"📋 近期已学习主题: {recent_topics or '无'}")
    
    topic = select_topic(topics, recent_topics)
    print(f"\n✅ 选择主题: {topic['name']}")
    print(f"   深度: {topic.get('depth', 'advanced').upper()}")
    print(f"   目标: {topic.get('target_skill', 'N/A')}")
    
    queries = get_search_queries(topic)
    search_results = search_topic(queries)
    
    # 保存搜索结果到 JSON（供 LLM 提取使用）
    results_json_file = os.path.join(OUTPUT_DIR, "search_results_temp.json")
    with open(results_json_file, "w", encoding="utf-8") as f:
        json.dump({"results": search_results, "topic": topic}, f, indent=2, ensure_ascii=False)
    print(f"📄 搜索结果已保存: {results_json_file}")
    
    report_file = generate_report(topic, search_results)
    print(f"\n✅ 学习报告已生成: {report_file}")
    
    update_result = update_skill(topic, report_file)
    if update_result:
        print(f"\n{update_result}")
    
    record_learning(kb, topic, search_results)
    print(f"\n📚 学习记录已保存到知识库")
    
    print(f"""
╔══════════════════════════════════════════════════════╗
║  学习流程完成！下一步：                               ║
║  1. 阅读生成的报告                                   ║
║  2. 补充核心知识要点和实践建议                       ║
║  3. 运行 skill_updater.py 更新目标 Skill            ║
╚══════════════════════════════════════════════════════╝
""")


if __name__ == "__main__":
    main()
