#!/usr/bin/env python3
"""
高频学习调度器
每小时自动学习一个主题，不断积累文章直到达到大师级别
"""

import os
import sys
import time
import json
import subprocess
from datetime import datetime, timedelta
from threading import Timer

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 配置路径
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TOPICS_FILE = os.path.join(os.path.dirname(SCRIPT_DIR), "references", "topics.json")
PROGRESS_FILE = os.path.join(os.path.dirname(SCRIPT_DIR), "references", "learning_progress.json")
CONFIG_FILE = os.path.join(SCRIPT_DIR, "high_freq_config.json")


class HighFreqScheduler:
    """高频学习调度器"""
    
    def __init__(self):
        self.hourly_limit = 1  # 每小时学习主题数
        self.articles_per_topic = 50  # 每个主题目标文章数
        self.mastery_threshold = 50  # 大师级别阈值
        
        self.progress = self._load_progress()
        self.config = self._load_config()
        
    def _load_progress(self) -> dict:
        """加载学习进度"""
        if os.path.exists(PROGRESS_FILE):
            with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            "topic_articles": {},  # topic_id -> 已积累的文章列表
            "topic_mastery": {},    # topic_id -> 大师级别进度 (0-100)
            "last_updated": {},
            "hourly_schedule": {},  # 每小时学习的主题
            "total_articles": 0,
            "total_topics_mastered": 0
        }
    
    def _save_progress(self):
        """保存学习进度"""
        self.progress["last_updated"] = datetime.now().isoformat()
        with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.progress, f, ensure_ascii=False, indent=2)
    
    def _load_config(self) -> dict:
        """加载配置"""
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            "hourly_limit": 1,
            "articles_per_topic": 50,
            "mastery_threshold": 50,
            "run_interval_hours": 1
        }
    
    def _save_config(self):
        """保存配置"""
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)
    
    def get_topics_to_master(self) -> list:
        """获取需要提升到大师级别的主题"""
        topics_data = self._load_topics()
        topics = topics_data.get("topics", [])
        
        result = []
        for topic in topics:
            topic_id = topic.get("id", "")
            current_articles = len(self.progress["topic_articles"].get(topic_id, []))
            mastery = self.progress["topic_mastery"].get(topic_id, 0)
            
            if mastery < 100:  # 还未达到大师级别
                result.append({
                    "topic": topic,
                    "current_articles": current_articles,
                    "target_articles": self.articles_per_topic,
                    "mastery_percent": mastery,
                    "articles_needed": max(0, self.articles_per_topic - current_articles)
                })
        
        # 排序：优先文章数少的
        result.sort(key=lambda x: x["current_articles"])
        return result
    
    def _load_topics(self) -> dict:
        """加载主题配置"""
        if os.path.exists(TOPICS_FILE):
            with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"topics": [], "skill_domains": {}}
    
    def get_next_topic_to_learn(self) -> dict:
        """获取下一个要学习的主题"""
        topics = self.get_topics_to_master()
        
        if not topics:
            return None
        
        # 优先选择文章数最少的主题
        return topics[0]
    
    def get_status_report(self) -> str:
        """获取状态报告"""
        topics = self.get_topics_to_master()
        
        lines = [
            "=" * 60,
            "📊 高频学习状态报告",
            "=" * 60,
            f"⏰ 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"🎯 目标: 每个主题 {self.articles_per_topic} 篇文章",
            "",
            "📚 主题大师进度:",
        ]
        
        for item in topics[:10]:  # 显示前10个
            t = item["topic"]
            mastery = item["mastery_percent"]
            current = item["current_articles"]
            target = item["target_articles"]
            
            # 进度条
            bar_len = 20
            filled = int(bar_len * mastery / 100)
            bar = "█" * filled + "░" * (bar_len - filled)
            
            lines.append(f"  {t.get('name', t.get('id'))}")
            lines.append(f"    [{bar}] {mastery}% ({current}/{target}篇)")
        
        if len(topics) > 10:
            lines.append(f"  ... 还有 {len(topics) - 10} 个主题")
        
        mastered = sum(1 for t in topics if t["mastery_percent"] >= 100)
        lines.extend([
            "",
            f"✅ 已达到大师级别: {mastered}/{len(topics)} 个主题",
            f"📈 总积累文章: {self.progress.get('total_articles', 0)} 篇",
            "=" * 60,
        ])
        
        return "\n".join(lines)
    
    def record_articles(self, topic_id: str, new_articles: list):
        """记录新获取的文章"""
        if topic_id not in self.progress["topic_articles"]:
            self.progress["topic_articles"][topic_id] = []
        
        existing_urls = {a.get("url") for a in self.progress["topic_articles"][topic_id]}
        
        # 只添加不重复的文章
        added = 0
        for article in new_articles:
            url = article.get("url", "")
            if url and url not in existing_urls:
                self.progress["topic_articles"][topic_id].append(article)
                existing_urls.add(url)
                added += 1
        
        # 更新文章数量和大师进度
        total = len(self.progress["topic_articles"][topic_id])
        self.progress["topic_articles"][topic_id] = self.progress["topic_articles"][topic_id][:100]  # 保留最多100篇
        
        # 大师进度 = min(100, 文章数 / 目标文章数 * 100)
        mastery = min(100, int(total / self.articles_per_topic * 100))
        self.progress["topic_mastery"][topic_id] = mastery
        
        self.progress["total_articles"] += added
        
        # 检查是否达到大师级别
        if mastery >= 100 and topic_id not in self.progress.get("mastered_topics", []):
            self.progress.setdefault("mastered_topics", []).append(topic_id)
            self.progress["total_topics_mastered"] = len(self.progress["mastered_topics"])
        
        self._save_progress()
        
        return added, total, mastery


def run_hourly_learning():
    """执行每小时学习任务"""
    scheduler = HighFreqScheduler()
    
    print(f"\n{'='*60}")
    print(f"🚀 开始每小时学习任务 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    # 获取下一个要学习的主题
    next_topic = scheduler.get_next_topic_to_learn()
    
    if not next_topic:
        print("✅ 所有主题已达到大师级别！")
        print(scheduler.get_status_report())
        return
    
    topic = next_topic["topic"]
    topic_id = topic.get("id", "")
    topic_name = topic.get("name", "")
    current_articles = next_topic["current_articles"]
    needed = next_topic["articles_needed"]
    
    print(f"📖 当前主题: {topic_name}")
    print(f"   已积累: {current_articles} 篇")
    print(f"   还需: {needed} 篇")
    print(f"   大师进度: {next_topic['mastery_percent']}%\n")
    
    # 执行搜索 - 获取更多文章
    try:
        from search_manager import SearchManager
        search_mgr = SearchManager()
        
        # 搜索queries
        search_queries = topic.get("search_queries", [])
        
        print(f"🔍 开始搜索...")
        all_results = []
        
        # 搜索更多结果（每次至少获取20条）
        for query in search_queries[:5]:  # 最多5个查询
            clean_q = clean_search_query(query)
            if clean_q:
                print(f"   查询: {clean_q}")
                results = search_mgr.search_once(clean_q, limit=30)  # 增加到30条
                all_results.extend(results)
                time.sleep(1)  # 避免请求过快
        
        # 去重
        seen = set()
        unique_results = []
        for r in all_results:
            url = r.get("url", "")
            if url and url not in seen:
                seen.add(url)
                unique_results.append(r)
        
        print(f"   获取到 {len(unique_results)} 篇新文章\n")
        
        # 记录文章
        if unique_results:
            added, total, mastery = scheduler.record_articles(topic_id, unique_results)
            print(f"📝 文章记录:")
            print(f"   新增: {added} 篇")
            print(f"   总计: {total} 篇")
            print(f"   大师进度: {mastery}%")
            
            if mastery >= 100:
                print(f"\n🎉 恭喜！主题「{topic_name}」已达到大师级别！")
        
        # 保存到报告文件（供pipeline使用）
        save_topic_report(topic, unique_results, scheduler.progress["topic_articles"][topic_id])
        
    except Exception as e:
        print(f"❌ 搜索失败: {e}")
    
    # 打印状态
    print(f"\n{scheduler.get_status_report()}")


def clean_search_query(query: str) -> str:
    """清理搜索查询"""
    import re
    query = re.sub(r'\b(19|20)\d{2}\b', '', query)
    query = re.sub(r'\b(latest|newest|current)\b', '', query, flags=re.IGNORECASE)
    query = ' '.join(query.split())
    return query.strip()


def save_topic_report(topic: dict, new_articles: list, all_articles: list):
    """保存主题报告（累积模式）"""
    from config import PATHS
    
    topic_name = topic.get("name", "")
    topic_id = topic.get("id", "")
    
    # 保存增量报告（只包含新文章）
    safe_name = topic_name.replace("/", "-").replace(" ", "_")
    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    output_dir = PATHS.get("output_dir", os.path.join(os.path.dirname(SCRIPT_DIR), "output"))
    incremental_dir = os.path.join(output_dir, "incremental")
    os.makedirs(incremental_dir, exist_ok=True)
    
    # 新文章报告
    incremental_file = os.path.join(incremental_dir, f"{safe_name}_{date_str}.json")
    with open(incremental_file, 'w', encoding='utf-8') as f:
        json.dump({
            "topic": topic_name,
            "topic_id": topic_id,
            "is_incremental": True,
            "articles": new_articles,
            "total_articles": len(all_articles),
            "saved_at": datetime.now().isoformat()
        }, f, ensure_ascii=False, indent=2)
    
    # 全量报告（所有积累的文章）
    full_file = os.path.join(incremental_dir, f"{safe_name}_FULL.json")
    with open(full_file, 'w', encoding='utf-8') as f:
        json.dump({
            "topic": topic_name,
            "topic_id": topic_id,
            "is_full": True,
            "articles": all_articles,
            "total_articles": len(all_articles),
            "saved_at": datetime.now().isoformat()
        }, f, ensure_ascii=False, indent=2)


def run_scheduler(interval_hours: int = 1):
    """运行调度器"""
    scheduler = HighFreqScheduler()
    
    print("=" * 60)
    print("⏰ 高频学习调度器启动")
    print(f"📅 运行间隔: 每 {interval_hours} 小时")
    print(f"🎯 每个主题目标: {scheduler.articles_per_topic} 篇文章")
    print("=" * 60)
    print()
    
    # 先执行一次
    run_hourly_learning()
    
    # 然后每小时执行一次
    while True:
        # 计算下次执行时间
        now = datetime.now()
        next_hour = (now + timedelta(hours=interval_hours)).replace(
            minute=0, second=0, microsecond=0
        )
        wait_seconds = (next_hour - now).total_seconds()
        
        print(f"\n⏳ 下次执行: {next_hour.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏳ 等待 {int(wait_seconds)} 秒...\n")
        
        time.sleep(wait_seconds)
        run_hourly_learning()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="高频学习调度器")
    parser.add_argument("--once", action="store_true", help="只执行一次，不循环")
    parser.add_argument("--interval", type=int, default=1, help="运行间隔小时数(默认1)")
    parser.add_argument("--articles", type=int, default=50, help="每个主题目标文章数(默认50)")
    parser.add_argument("--status", action="store_true", help="显示状态")
    
    args = parser.parse_args()
    
    scheduler = HighFreqScheduler()
    
    # 更新配置
    if args.articles != 50:
        scheduler.config["articles_per_topic"] = args.articles
        scheduler.articles_per_topic = args.articles
        scheduler._save_config()
    
    if args.status:
        print(scheduler.get_status_report())
    elif args.once:
        run_hourly_learning()
    else:
        run_scheduler(interval_hours=args.interval)


if __name__ == "__main__":
    main()
