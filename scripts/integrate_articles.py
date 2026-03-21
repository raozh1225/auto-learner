#!/usr/bin/env python3
"""
文章知识整合器
将高频学习积累的文章整合到知识图谱
"""

import json
import os
import sys
import time
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
TOPICS_FILE = os.path.join(SKILL_DIR, "references", "topics.json")
PROGRESS_FILE = os.path.join(SKILL_DIR, "references", "learning_progress.json")
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")


def load_topics():
    """加载主题配置"""
    with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_progress():
    """加载学习进度"""
    with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_graph():
    """加载知识图谱"""
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_graph(graph):
    """保存知识图谱"""
    graph['last_updated'] = datetime.now().isoformat()
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)


def get_topic_category(topic_id: str, topics_data: dict) -> str:
    """获取主题对应的分类"""
    topics = topics_data.get("topics", [])
    
    for topic in topics:
        if topic.get("id") == topic_id:
            target_skill = topic.get("target_skill", "")
            if target_skill:
                return target_skill
    
    # 根据topic_id推断分类
    topic_lower = topic_id.lower()
    
    if any(k in topic_lower for k in ["product", "planning", "roadmap", "mvp", "立项"]):
        return "product-planning"
    elif any(k in topic_lower for k in ["req", "requirement", "需求", "brd", "prd"]):
        return "req-analysis"
    elif any(k in topic_lower for k in ["api", "接口"]):
        return "api-design"
    elif any(k in topic_lower for k in ["ui", "ux", "design", "原型"]):
        return "ui-design"
    elif any(k in topic_lower for k in ["test", "测试", "qa"]):
        return "testing"
    elif any(k in topic_lower for k in ["frontend", "前端"]):
        return "frontend-dev"
    elif any(k in topic_lower for k in ["backend", "后端"]):
        return "backend-dev"
    elif any(k in topic_lower for k in ["security", "安全"]):
        return "security"
    elif any(k in topic_lower for k in ["tech", "arch", "技术", "架构"]):
        return "tech-architecture"
    elif any(k in topic_lower for k in ["database", "db", "数据库"]):
        return "database"
    elif any(k in topic_lower for k in ["devops", "ci", "cd"]):
        return "devops"
    elif any(k in topic_lower for k in ["release", "灰度", "ab"]):
        return "release"
    elif any(k in topic_lower for k in ["monitor", "log", "监控", "日志"]):
        return "monitoring"
    
    return "general"


def extract_knowledge_from_articles(topic_name: str, articles: list, llm_client) -> dict:
    """从文章中提取知识"""
    
    if not articles:
        return None
    
    # 取前5篇高质量文章作为样本
    sample_articles = articles[:5]
    
    # 组合文章内容
    content_parts = []
    for article in sample_articles:
        title = article.get('title', '')[:100]
        content = article.get('content', '')[:500]
        if content:
            content_parts.append(f"【{title}】\n{content}")
    
    combined = "\n\n".join(content_parts)
    
    # 调用LLM提取知识
    result = llm_client.extract_knowledge(combined, topic_name)
    
    if result and result.get("success"):
        return result.get("extracted", {})
    
    return None


def merge_topic_data(existing_topic: dict, new_data: dict) -> dict:
    """合并主题数据"""
    merged = existing_topic.copy()
    
    # 合并concepts
    existing_concepts = set(existing_topic.get('concepts', []))
    new_concepts = set(new_data.get('concepts', []))
    merged['concepts'] = list(existing_concepts | new_concepts)[:30]  # 最多30个
    
    # 合并practices
    existing_practices = set(existing_topic.get('practices', []))
    new_practices = set(new_data.get('practices', []))
    merged['practices'] = list(existing_practices | new_practices)[:30]
    
    # 更新提取时间
    merged['extracted_at'] = datetime.now().isoformat()
    
    return merged


def integrate_articles_to_graph(topic_id: str, articles: list, llm_client) -> dict:
    """将文章整合到知识图谱"""
    
    topics_data = load_topics()
    graph = load_graph()
    
    # 找到对应主题名
    topic_name = None
    for topic in topics_data.get("topics", []):
        if topic.get("id") == topic_id:
            topic_name = topic.get("name", "")
            break
    
    if not topic_name:
        # 从topic_id推断名称
        topic_name = topic_id.replace('-', ' ').replace('_', ' ').title()
    
    category = get_topic_category(topic_id, topics_data)
    
    print(f"\n📖 整合主题: {topic_name}")
    print(f"   分类: {category}")
    print(f"   文章数: {len(articles)}")
    
    # 从文章提取知识
    print(f"   调用LLM提取知识...")
    extracted = extract_knowledge_from_articles(topic_name, articles, llm_client)
    
    if not extracted:
        print(f"   ❌ 提取失败")
        return {"status": "failed", "reason": "extraction_failed"}
    
    print(f"   提取结果: concepts={len(extracted.get('concepts', []))}, practices={len(extracted.get('practices', []))}")
    
    # 更新知识图谱
    if category not in graph.get('categories', {}):
        graph['categories'][category] = {
            'name': category,
            'topics': [],
            'learnings': []
        }
    
    cat_data = graph['categories'][category]
    topics = cat_data.get('topics', [])
    
    # 查找或创建主题
    normalized_id = topic_id.replace('/', '-').lower().strip('-')
    existing_idx = None
    
    for i, t in enumerate(topics):
        t_id = t.get('id', '').replace('/', '-').lower().strip('-')
        if t_id == normalized_id:
            existing_idx = i
            break
    
    if existing_idx is not None:
        # 合并到现有主题
        topics[existing_idx] = merge_topic_data(topics[existing_idx], extracted)
        print(f"   ✅ 合并到现有主题")
    else:
        # 创建新主题
        new_topic = {
            'id': normalized_id,
            'name': topic_name,
            'english_topic': topic_name.lower(),
            'keywords': [],
            'extracted_at': datetime.now().isoformat(),
            'concepts': extracted.get('concepts', []),
            'practices': extracted.get('practices', []),
            'templates': extracted.get('templates', []),
            'patterns': extracted.get('patterns', [])
        }
        topics.append(new_topic)
        print(f"   ✅ 添加新主题")
    
    cat_data['topics'] = topics
    
    # 更新learnings列表
    learnings = cat_data.get('learnings', [])
    if normalized_id not in learnings:
        learnings.append(normalized_id)
        cat_data['learnings'] = learnings
    
    # 保存
    save_graph(graph)
    
    return {
        "status": "success",
        "category": category,
        "topic_id": normalized_id,
        "extracted": extracted
    }


def run_integration():
    """运行整合流程"""
    from llm_client import get_llm_client, close_llm_client
    
    print("="*60)
    print("📚 文章知识整合器")
    print("="*60)
    
    # 加载进度
    progress = load_progress()
    topic_articles = progress.get("topic_articles", {})
    
    if not topic_articles:
        print("❌ 没有积累的文章")
        return
    
    print(f"\n📊 待整合主题: {len(topic_articles)} 个")
    
    # 获取LLM客户端
    llm_client = get_llm_client()
    
    success_count = 0
    fail_count = 0
    
    for topic_id, articles in topic_articles.items():
        article_count = len(articles)
        
        if article_count < 5:
            print(f"\n⏭️ 跳过 {topic_id}: 只有 {article_count} 篇文章")
            continue
        
        print(f"\n{'='*50}")
        print(f"📝 主题: {topic_id} ({article_count} 篇文章)")
        
        result = integrate_articles_to_graph(topic_id, articles, llm_client)
        
        if result.get("status") == "success":
            success_count += 1
        else:
            fail_count += 1
        
        time.sleep(2)  # 避免请求过快
    
    # 关闭LLM客户端
    close_llm_client()
    
    print(f"\n{'='*60}")
    print(f"✅ 整合完成!")
    print(f"   成功: {success_count}")
    print(f"   失败: {fail_count}")
    print(f"{'='*60}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="文章知识整合器")
    parser.add_argument("--topic", help="指定整合单个主题")
    parser.add_argument("--status", action="store_true", help="显示整合状态")
    
    args = parser.parse_args()
    
    if args.status:
        progress = load_progress()
        topic_articles = progress.get("topic_articles", {})
        
        print("📚 文章积累状态:")
        for topic_id, articles in topic_articles.items():
            print(f"  - {topic_id}: {len(articles)} 篇")
    else:
        run_integration()


if __name__ == "__main__":
    main()
