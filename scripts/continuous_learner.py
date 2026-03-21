#!/usr/bin/env python3
"""
Auto-Learner 持续学习脚本
持续处理所有主题直到指定时间
"""
import json
import os
import sys
import time
import glob
import traceback
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Event

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))

from config import PATHS, LLM, LEARNING
from logger import logger
from knowledge_graph import KnowledgeGraph
from llm_client import get_llm_client, close_llm_client
from search_manager import SearchManager

OUTPUT_DIR = PATHS["output_dir"]
GRAPH_FILE = PATHS["graph_file"]
TOPICS_FILE = PATHS["topics_file"]
CACHE_DIR = LEARNING.get("cache_dir", os.path.join(OUTPUT_DIR, "_cache"))

DEADLINE_HOUR = int(os.environ.get('DEADLINE_HOUR', 8))   # 从环境变量读取或默认8点
DEADLINE_NEXT_DAY = True

processed_count = 0
failed_count = 0
skipped_count = 0
stop_event = Event()


def is_deadline_reached():
    """检查是否到达截止时间"""
    now = datetime.now()
    deadline = now.replace(hour=DEADLINE_HOUR, minute=0, second=0, microsecond=0)
    if now.hour >= DEADLINE_HOUR:
        deadline += timedelta(days=1)
    remaining = (deadline - now).total_seconds()
    return remaining <= 0


def get_time_remaining_str():
    """获取剩余时间字符串"""
    now = datetime.now()
    deadline = now.replace(hour=DEADLINE_HOUR, minute=0, second=0, microsecond=0)
    if now.hour >= DEADLINE_HOUR:
        deadline += timedelta(days=1)
    remaining = deadline - now
    hours = int(remaining.total_seconds() // 3600)
    minutes = int((remaining.total_seconds() % 3600) // 60)
    return f"{hours}h{minutes}m"


def load_topics():
    with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_processed_topic_ids():
    """获取已处理的主题ID（知识图谱中有数据的）"""
    processed = set()
    if os.path.exists(GRAPH_FILE):
        try:
            with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
                graph_data = json.load(f)
                for category in graph_data.get("categories", {}).values():
                    for topic in category.get("topics", []):
                        tid = topic.get("id", "")
                        concepts = topic.get("concepts", [])
                        practices = topic.get("practices", [])
                        if tid and (concepts or practices):
                            normalized = tid.replace('/', '-').replace('_', '-').replace(' ', '-').lower().strip('-')
                            processed.add(normalized)
        except Exception as e:
            print(f"Warning: Failed to load graph: {e}")
    return processed


def get_topic_status():
    """获取所有主题的处理状态"""
    topics_data = load_topics()
    topics = topics_data.get("topics", [])
    processed = get_processed_topic_ids()
    
    status = []
    for topic in topics:
        tid = topic.get("id", "")
        normalized = tid.replace('/', '-').replace('_', '-').replace(' ', '-').lower().strip('-')
        
        has_report = False
        reports = glob.glob(os.path.join(OUTPUT_DIR, "daily_*", f"*{topic.get('name', '')}*.json"))
        if reports:
            try:
                with open(reports[0], 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    has_report = len(data.get("results", [])) >= 10
            except Exception as e:
                logger.warning(f"Unexpected error in continuous_learner.py:109: {e}")
        
        is_processed = normalized in processed or (
            any(tid.replace('_', '-').lower() == normalized for tid in processed)
        )
        
        status.append({
            "topic": topic,
            "has_report": has_report,
            "is_processed": is_processed,
            "learned_count": topic.get("learned_count", 0),
            "quality_score": topic.get("quality_score", 0.0)
        })
    
    return status


def get_topics_to_process(max_per_run=10):
    """获取待处理的主题列表"""
    status = get_topic_status()
    
    pending = []
    
    for s in status:
        topic = s["topic"]
        
        if not s["has_report"]:
            pending.append({
                "topic": topic,
                "reason": "no_report",
                "priority": 0
            })
        elif not s["is_processed"]:
            pending.append({
                "topic": topic,
                "reason": "no_graph",
                "priority": 1
            })
        elif s["quality_score"] < 0.5 and s["learned_count"] < 3:
            pending.append({
                "topic": topic,
                "reason": f"low_quality_{s['quality_score']:.2f}",
                "priority": 2
            })
    
    pending.sort(key=lambda x: x["priority"])
    return pending[:max_per_run]


def search_single_topic(topic):
    """搜索单个主题"""
    topic_name = topic.get("name", "")
    keywords = topic.get("keywords", [])
    search_queries = topic.get("search_queries", [])
    topic_id = topic.get("id", "")
    
    try:
        search_mgr = SearchManager()
        all_results = []
        
        for query in search_queries[:5]:
            query = query.strip()
            if query:
                results = search_mgr.search_once(query, limit=20)
                all_results.extend(results)
                time.sleep(0.5)
        
        seen = set()
        unique_results = []
        for r in all_results:
            url = r.get("url", "")
            if url and url not in seen:
                seen.add(url)
                unique_results.append(r)
        
        date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = topic_name.replace("/", "-").replace(" ", "_").replace("|", "-")
        output_file = os.path.join(
            OUTPUT_DIR,
            f"daily_{datetime.now().strftime('%Y%m%d')}",
            f"{safe_name}_{date_str}.json"
        )
        
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                "topic": topic_name,
                "topic_id": topic_id,
                "keywords": keywords,
                "results": unique_results,
                "search_queries": search_queries,
                "searched_at": datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)
        
        return {
            "status": "success" if len(unique_results) >= 10 else "insufficient",
            "topic": topic_name,
            "file": output_file,
            "results_count": len(unique_results)
        }
    except Exception as e:
        return {
            "status": "error",
            "topic": topic_name,
            "error": str(e)
        }


def process_single_topic_llm(topic_name, report_file, force=True, use_cache=True):
    """用LLM处理单个主题报告"""
    try:
        from llm_client import get_llm_client
        from knowledge_graph import KnowledgeGraph
        
        with open(report_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        results = data.get("results", [])
        if len(results) < 10:
            return {"status": "skipped", "reason": "insufficient_results", "topic": topic_name}
        
        client = get_llm_client()
        
        search_content = ""
        for i, r in enumerate(results[:15]):
            title = r.get('title', '')
            content = r.get('content', '')[:400]
            url = r.get('url', '')
            search_content += f"\n{i+1}. {title}\n   {content}\n   来源: {url}\n"
        
        topic_id = data.get('topic_id', topic_name)
        category = topic_id.rsplit('-', 1)[0] if '-' in topic_id else topic_id
        
        extracted = client.extract_knowledge(
            content=search_content,
            topic=topic_name,
            category=category
        )
        
        if not extracted.get("success"):
            error_msg = extracted.get("error", "unknown")
            return {
                "status": "error",
                "topic": topic_name,
                "error": f"LLM extract failed: {error_msg}"
            }
        
        validated = extracted.get("extracted", {})
        quality = extracted.get("quality_score", 0.5)
        
        knowledge = {
            "category": category,
            "topic": {
                "id": topic_id,
                "name": topic_name,
                "description": data.get("keywords", [])[:5]
            },
            "concepts": validated.get("concepts", []),
            "practices": validated.get("practices", []),
            "templates": validated.get("templates", []),
            "checklists": validated.get("checklists", []),
            "sources": [{"title": r.get("title", ""), "url": r.get("url", "")} for r in results[:5]]
        }
        
        graph = load_knowledge_graph()
        graph.merge_knowledge(knowledge)
        save_knowledge_graph(graph)
        
        return {
            "status": "success",
            "topic": topic_name,
            "concepts": len(knowledge["concepts"]),
            "practices": len(knowledge["practices"]),
            "quality": quality
        }
    except Exception as e:
        import traceback
        return {
            "status": "error",
            "topic": topic_name,
            "error": f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()[-300:]}"
        }


def save_knowledge_graph(graph):
    """保存知识图谱"""
    os.makedirs(os.path.dirname(GRAPH_FILE), exist_ok=True)
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph.data, f, ensure_ascii=False, indent=2)


def load_knowledge_graph():
    """加载知识图谱"""
    graph = KnowledgeGraph()
    if os.path.exists(GRAPH_FILE):
        try:
            with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
                graph.data = json.load(f)
        except Exception as e:
            logger.warning(f"Unexpected error in continuous_learner.py:309: {e}")
    return graph


def update_topic_quality(topic_name, quality):
    """更新主题质量评分"""
    topics_data = load_topics()
    for topic in topics_data.get("topics", []):
        if topic.get("name") == topic_name:
            topic["quality_score"] = quality
            topic["avg_quality_score"] = (
                (topic.get("avg_quality_score", 0) * topic.get("learned_count", 0) + quality)
                / (topic.get("learned_count", 0) + 1)
            )
            topic["learned_count"] = topic.get("learned_count", 0) + 1
            topic["last_learned"] = datetime.now().isoformat()
            break
    
    with open(TOPICS_FILE, 'w', encoding='utf-8') as f:
        json.dump(topics_data, f, ensure_ascii=False, indent=2)


def run_continuous_learning(max_workers=2):
    """持续学习主循环"""
    global processed_count, failed_count, skipped_count
    
    print(f"""
╔══════════════════════════════════════════════════════════╗
║        Auto-Learner 持续学习系统 v1.0                   ║
║        运行至: 明天 {DEADLINE_HOUR}:00                                     ║
╚══════════════════════════════════════════════════════════╝
""")
    
    round_num = 0
    
    while not is_deadline_reached():
        round_num += 1
        remaining = get_time_remaining_str()
        
        status = get_topic_status()
        total = len(status)
        processed = sum(1 for s in status if s["is_processed"])
        has_report = sum(1 for s in status if s["has_report"])
        no_report = sum(1 for s in status if not s["has_report"])
        no_graph = sum(1 for s in status if s["has_report"] and not s["is_processed"])
        
        print(f"\n{'='*60}")
        print(f"📊 第 {round_num} 轮 | 剩余时间: {remaining}")
        print(f"   总主题: {total} | 已处理: {processed} | 搜索待处理: {no_report} | 提取待处理: {no_graph}")
        print(f"   本次成功: {processed_count} | 失败: {failed_count} | 跳过: {skipped_count}")
        
        if processed >= total * 0.95 and no_report == 0:
            print(f"   ✅ 几乎所有主题已处理完成!")
            break
        
        topics_batch = get_topics_to_process(max_per_run=max_workers * 2)
        
        if not topics_batch:
            print(f"   ✅ 所有主题已处理完毕!")
            break
        
        print(f"\n   📋 本批待处理 {len(topics_batch)} 个主题:")
        for item in topics_batch[:10]:
            print(f"      - {item['topic'].get('name', '')} [{item['reason']}]")
        
        print(f"\n   🔍 Step 1: 搜索阶段...")
        search_results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(search_single_topic, item["topic"]): item["topic"]
                for item in topics_batch
            }
            for future in as_completed(futures):
                result = future.result()
                search_results.append(result)
                topic_name = result.get("topic", "")
                if result["status"] == "success":
                    print(f"      ✅ {topic_name}: {result.get('results_count', 0)} 条结果")
                elif result["status"] == "insufficient":
                    print(f"      ⚠️ {topic_name}: 结果不足({result.get('results_count', 0)})")
                else:
                    print(f"      ❌ {topic_name}: {result.get('error', 'unknown')[:40]}")
        
        time.sleep(2)
        
        print(f"\n   🧠 Step 2: LLM 提取阶段 (并发{max_workers})...")
        
        # 准备提取任务
        extract_tasks = []
        for result in search_results:
            if result["status"] != "success":
                continue
            topic_name = result.get("topic", "")
            report_file = result.get("file", "")
            if os.path.exists(report_file):
                extract_tasks.append((topic_name, report_file))
        
        # 并行执行 LLM 提取
        llm_results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(process_single_topic_llm, topic, report): topic
                for topic, report in extract_tasks
            }
            for future in as_completed(futures):
                topic_name = futures[future]
                try:
                    llm_result = future.result()
                    llm_results.append(llm_result)
                    
                    if llm_result["status"] == "success":
                        print(f"      ✅ {topic_name}: concepts={llm_result.get('concepts', 0)}, q={llm_result.get('quality', 0):.2f}")
                        update_topic_quality(topic_name, llm_result.get("quality", 0.5))
                        processed_count += 1
                    elif llm_result["status"] == "skipped":
                        print(f"      ⚠️ {topic_name}: 跳过")
                        skipped_count += 1
                    else:
                        print(f"      ❌ {topic_name}: {llm_result.get('error', 'unknown')[:50]}")
                        failed_count += 1
                except Exception as e:
                    print(f"      ❌ {topic_name}: {str(e)[:50]}")
                    failed_count += 1
        
        print(f"\n   📊 本轮完成: 成功{sum(1 for r in llm_results if r['status']=='success')}, 失败{sum(1 for r in llm_results if r['status']=='error')}, 跳过{sum(1 for r in llm_results if r['status']=='skipped')}")
        
        if is_deadline_reached():
            print(f"\n   ⏰ 到达截止时间({DEADLINE_HOUR}:00), 退出")
            break
        
        time.sleep(3)
    
    print(f"""
╔══════════════════════════════════════════════════════════╗
║        ✅ 持续学习完成!                                 ║
╚══════════════════════════════════════════════════════════╝
   总成功: {processed_count} | 总失败: {failed_count} | 总跳过: {skipped_count}
""")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Auto-Learner 持续学习")
    parser.add_argument("-w", "--workers", type=int, default=2, help="并行工作数")
    args = parser.parse_args()
    
    try:
        run_continuous_learning(max_workers=args.workers)
    except KeyboardInterrupt:
        print("\n\n用户中断，已保存当前进度")
    except Exception as e:
        print(f"\n\n严重错误: {e}")
        traceback.print_exc()
    finally:
        close_llm_client()
