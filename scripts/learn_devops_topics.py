#!/usr/bin/env python3
"""
学习指定的 DevOps 主题
"""

import json
import os
import subprocess
import sys
import glob
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

os.environ.setdefault("SEARXNG_URL", "http://localhost:18452")

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
SEARXNG_BASE = os.path.join(os.path.dirname(os.path.dirname(SKILL_DIR)), "skills")
TOPICS_FILE = os.path.join(SKILL_DIR, "references", "topics.json")
KB_FILE = os.path.join(SKILL_DIR, "references", "knowledge_base.json")
OUTPUT_DIR = os.path.join(SKILL_DIR, "output")


def find_searxng_script():
    pattern = os.path.join(SEARXNG_BASE, "searxng-*", "scripts", "searxng.py")
    matches = glob.glob(pattern)
    if matches:
        return matches[0]
    raise FileNotFoundError("SearXNG skill not found")


def load_topics():
    with open(TOPICS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def search_topic(queries):
    """使用 SearXNG 搜索主题"""
    searxng = find_searxng_script()
    results = []
    
    for query in queries:
        try:
            result = subprocess.run(
                ["python", searxng, "--query", query, "--limit", "10"],
                capture_output=True,
                text=True,
                timeout=60
            )
            if result.returncode == 0:
                try:
                    data = json.loads(result.stdout)
                    if isinstance(data, list):
                        results.extend(data)
                    elif isinstance(data, dict) and 'results' in data:
                        results.extend(data['results'])
                except:
                    pass
        except Exception as e:
            print(f"  搜索出错: {e}")
    
    seen = set()
    unique_results = []
    for r in results:
        url = r.get('url', '')
        if url and url not in seen:
            seen.add(url)
            unique_results.append(r)
    
    return unique_results[:20]


def generate_report(topic, search_results):
    """生成学习报告"""
    topic_name = topic.get('name', '')
    report_file = os.path.join(OUTPUT_DIR, f"learning_{topic['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    sources = search_results[:10]
    
    content = f"""# {topic_name}

**Topic ID**: {topic.get('id', '')}  
**深度**: {topic.get('depth', 'advanced').upper()}  
**目标 Skill**: {topic.get('target_skill', 'N/A')}

---

## 🔍 搜索结果
共获取 {len(search_results)} 条结果，展示前 10 条：

"""
    for i, s in enumerate(sources, 1):
        content += f"### {i}. {s.get('title', 'N/A')}\n"
        content += f"- **来源**: {s.get('url', 'N/A')[:80]}...\n"
        content += f"- **引擎**: {', '.join(s.get('engines', [])[:3])}\n"
        content += f"- **摘要**: {s.get('content', 'N/A')[:200]}...\n\n"
    
    content += f"""---

## 📖 核心知识要点
（请基于搜索结果填写）

### 1. 关键概念
-

### 2. 最佳实践
-

### 3. 常见陷阱
-

---

## 🛠️ 实践建议

### 可直接使用的模板
-

### 检查清单
-

---

## 📚 参考资源
（已在上方搜索结果中提供）

"""
    
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(content)
    
    return report_file


def extract_to_graph(topic, report_file):
    """使用 structured_extractor 将报告提取到知识图谱"""
    extractor = os.path.join(SCRIPTS_DIR, "structured_extractor.py")
    
    try:
        result = subprocess.run(
            ["python", extractor, "-r", report_file, "--topic-id", topic.get('id', '')],
            capture_output=True,
            text=True,
            timeout=120
        )
        if result.returncode == 0:
            print(f"    ✅ 提取到知识图谱成功")
            return True
        else:
            print(f"    ⚠️ 提取失败: {result.stderr[:200]}")
            return False
    except Exception as e:
        print(f"    ⚠️ 提取出错: {e}")
        return False


def update_topic_learned(topic_id):
    """更新主题学习状态"""
    with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    for topic in data.get('topics', []):
        if topic.get('id') == topic_id:
            topic['learned_count'] = topic.get('learned_count', 0) + 1
            topic['last_learned'] = datetime.now().isoformat()
            print(f"    更新学习计数: {topic_id} -> {topic['learned_count']}")
            break
    
    with open(TOPICS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def main():
    topics_to_learn = [
        'devops-16',
        'devops-17', 
        'devops-18',
        'devops-19',
        'devops-20'
    ]
    
    print("=" * 60)
    print("学习 DevOps 核心主题")
    print("=" * 60)
    
    topics_data = load_topics()
    
    for topic_id in topics_to_learn:
        topic = None
        for t in topics_data.get('topics', []):
            if t.get('id') == topic_id:
                topic = t
                break
        
        if not topic:
            print(f"\n❌ 未找到主题: {topic_id}")
            continue
        
        print(f"\n📚 学习主题: {topic['name']}")
        print(f"   ID: {topic_id}")
        print(f"   深度: {topic.get('depth', 'advanced').upper()}")
        
        queries = topic.get('search_queries', [])
        if not queries:
            print(f"   ⚠️ 无搜索查询，跳过")
            continue
        
        print(f"   🔍 执行搜索 ({len(queries)} 查询)...")
        search_results = search_topic(queries)
        print(f"   ✅ 获取 {len(search_results)} 条结果")
        
        print(f"   📝 生成学习报告...")
        report_file = generate_report(topic, search_results)
        print(f"   ✅ 报告已保存: {report_file}")
        
        print(f"   📦 提取到知识图谱...")
        extract_to_graph(topic, report_file)
        
        update_topic_learned(topic_id)
    
    print("\n" + "=" * 60)
    print("✅ 所有 DevOps 主题学习完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()
