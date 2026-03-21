#!/usr/bin/env python3
"""
Feedback Loop - 使用反馈闭环模块 v4.0

功能：
1. 记录 Skill 调用时的知识使用情况
2. 根据实际使用结果调整知识置信度
3. 自动识别低质量知识并触发重学
"""

import json
import os
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict

from config import PATHS
from logger import logger


@dataclass
class UsageRecord:
    """使用记录"""
    skill_id: str
    knowledge_id: str
    knowledge_type: str  # concept, practice, template
    success: bool
    user_rating: Optional[int] = None  # 1-5
    feedback: str = ""
    used_at: str = ""
    context: str = ""  # 使用场景描述


@dataclass
class KnowledgeFeedback:
    """知识反馈"""
    knowledge_id: str
    knowledge_name: str
    item_type: str
    success_count: int = 0
    failure_count: int = 0
    total_rating: float = 0.0
    rating_count: int = 0
    avg_rating: float = 0.0
    success_rate: float = 0.5
    confidence_adjustment: float = 0.0
    last_adjusted: str = ""
    needs_refresh: bool = False
    refresh_reason: str = ""


class FeedbackCollector:
    """反馈收集器"""
    
    def __init__(self, storage_file: str = None):
        self.storage_file = storage_file or os.path.join(
            PATHS.get("references_dir", "./references"), 
            "feedback_records.json"
        )
        self.records: List[UsageRecord] = []
        self._load()
    
    def _load(self):
        """加载已有记录"""
        if os.path.exists(self.storage_file):
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.records = [
                        UsageRecord(**r) if isinstance(r, dict) else r 
                        for r in data.get("records", [])
                    ]
                    logger.info(f"加载 {len(self.records)} 条反馈记录")
            except Exception as e:
                logger.warning(f"加载反馈记录失败: {e}")
    
    def _save(self):
        """保存记录"""
        os.makedirs(os.path.dirname(self.storage_file), exist_ok=True)
        try:
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "records": [
                        r.__dict__ if isinstance(r, UsageRecord) else r 
                        for r in self.records
                    ],
                    "last_updated": datetime.now().isoformat()
                }, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"保存反馈记录失败: {e}")
    
    def record_usage(self, skill_id: str, knowledge_id: str, knowledge_type: str,
                    success: bool, user_rating: int = None, feedback: str = "",
                    context: str = ""):
        """
        记录一次知识使用
        
        Args:
            skill_id: 使用的技能 ID
            knowledge_id: 知识 ID（如概念名称）
            knowledge_type: 知识类型
            success: 使用是否成功
            user_rating: 用户评分（可选）
            feedback: 用户反馈（可选）
            context: 使用场景
        """
        record = UsageRecord(
            skill_id=skill_id,
            knowledge_id=knowledge_id,
            knowledge_type=knowledge_type,
            success=success,
            user_rating=user_rating,
            feedback=feedback,
            used_at=datetime.now().isoformat(),
            context=context
        )
        
        self.records.append(record)
        
        # 只保留最近 10000 条记录
        if len(self.records) > 10000:
            self.records = self.records[-10000:]
        
        self._save()
        
        logger.debug(f"记录使用: {knowledge_id}, success={success}")
    
    def get_knowledge_stats(self, knowledge_id: str) -> Dict:
        """获取知识的统计信息"""
        related = [r for r in self.records if r.knowledge_id == knowledge_id]
        
        if not related:
            return {
                "total_uses": 0,
                "success_count": 0,
                "failure_count": 0,
                "success_rate": 0.0,
                "avg_rating": 0.0,
                "recent_trend": "neutral"
            }
        
        success_count = sum(1 for r in related if r.success)
        ratings = [r.user_rating for r in related if r.user_rating is not None]
        
        return {
            "total_uses": len(related),
            "success_count": success_count,
            "failure_count": len(related) - success_count,
            "success_rate": success_count / len(related),
            "avg_rating": sum(ratings) / len(ratings) if ratings else 0.0,
            "recent_trend": self._calculate_trend(related)
        }
    
    def _calculate_trend(self, records: List[UsageRecord]) -> str:
        """计算最近趋势"""
        # 只看最近 10 条
        recent = records[-10:]
        
        if len(recent) < 3:
            return "neutral"
        
        recent_success = sum(1 for r in recent if r.success)
        old_success = sum(1 for r in recent[:-5] if r.success) if len(recent) > 5 else recent_success
        
        ratio = recent_success / len(recent)
        old_ratio = old_success / len(recent[:-5]) if len(recent) > 5 else 0.5
        
        if ratio > old_ratio + 0.2:
            return "improving"
        elif ratio < old_ratio - 0.2:
            return "declining"
        return "stable"


class FeedbackAnalyzer:
    """反馈分析器"""
    
    # 置信度调整参数
    SUCCESS_BONUS = 0.05        # 成功使用 +5%
    FAILURE_PENALTY = -0.15     # 失败使用 -15%
    RATING_WEIGHT = 0.1         # 评分权重
    TRENDING_BOOST = 0.1        # 上升趋势 +10%
    TRENDING_DROP = -0.2        # 下降趋势 -20%
    
    # 触发重学的阈值
    MIN_CONFIDENCE = 0.3        # 最低置信度
    MIN_FAILURE_RATE = 0.4     # 失败率超 40% 触发重学
    STALE_DAYS = 90             # 90 天未使用触发刷新
    
    def __init__(self, collector: FeedbackCollector = None):
        self.collector = collector or FeedbackCollector()
        self.feedback_cache: Dict[str, KnowledgeFeedback] = {}
    
    def analyze_knowledge(self, knowledge_id: str, knowledge_name: str, 
                         item_type: str) -> KnowledgeFeedback:
        """分析单个知识的反馈"""
        stats = self.collector.get_knowledge_stats(knowledge_id)
        
        feedback = KnowledgeFeedback(
            knowledge_id=knowledge_id,
            knowledge_name=knowledge_name,
            item_type=item_type,
            success_count=stats["success_count"],
            failure_count=stats["failure_count"],
            total_rating=stats.get("avg_rating", 0) * stats["total_uses"],
            rating_count=stats["total_uses"],
            avg_rating=stats.get("avg_rating", 0),
            success_rate=stats["success_rate"],
            last_adjusted=datetime.now().isoformat()
        )
        
        # 计算置信度调整
        adjustment = self._calculate_adjustment(feedback, stats)
        feedback.confidence_adjustment = adjustment
        feedback.needs_refresh = self._needs_refresh(feedback)
        
        if feedback.needs_refresh:
            feedback.refresh_reason = self._get_refresh_reason(feedback)
        
        self.feedback_cache[knowledge_id] = feedback
        
        return feedback
    
    def _calculate_adjustment(self, feedback: KnowledgeFeedback, 
                             stats: Dict) -> float:
        """计算置信度调整值"""
        adjustment = 0.0
        
        # 基于成功率调整
        success_rate = feedback.success_rate
        if success_rate >= 0.9:
            adjustment += self.SUCCESS_BONUS * 2
        elif success_rate >= 0.7:
            adjustment += self.SUCCESS_BONUS
        elif success_rate <= 0.3:
            adjustment += self.FAILURE_PENALTY * 2
        elif success_rate <= 0.5:
            adjustment += self.FAILURE_PENALTY
        
        # 基于评分调整
        if feedback.avg_rating >= 4:
            adjustment += self.RATING_WEIGHT
        elif feedback.avg_rating > 0 and feedback.avg_rating <= 2:
            adjustment -= self.RATING_WEIGHT
        
        # 基于趋势调整
        trend = stats.get("recent_trend", "neutral")
        if trend == "improving":
            adjustment += self.TRENDING_BOOST
        elif trend == "declining":
            adjustment += self.TRENDING_DROP
        
        return adjustment
    
    def _needs_refresh(self, feedback: KnowledgeFeedback) -> bool:
        """判断是否需要重学"""
        # 置信度过低
        if feedback.success_rate < self.MIN_FAILURE_RATE:
            return True
        
        # 使用次数太少但失败率高
        if feedback.success_count + feedback.failure_count < 5:
            return feedback.success_rate < 0.3
        
        return False
    
    def _get_refresh_reason(self, feedback: KnowledgeFeedback) -> str:
        """获取需要重学的原因"""
        if feedback.success_rate < 0.3:
            return f"成功率过低 ({feedback.success_rate:.0%})"
        if feedback.avg_rating > 0 and feedback.avg_rating < 2:
            return f"评分过低 ({feedback.avg_rating:.1f}/5)"
        return "质量问题待验证"
    
    def get_low_confidence_knowledge(self, min_uses: int = 3) -> List[KnowledgeFeedback]:
        """获取低置信度知识列表"""
        results = []
        
        for kb_id, feedback in self.feedback_cache.items():
            total_uses = feedback.success_count + feedback.failure_count
            if total_uses >= min_uses:
                effective_rate = feedback.success_count / total_uses
                if effective_rate < 0.5 or feedback.confidence_adjustment < -0.1:
                    results.append(feedback)
        
        # 按优先级排序
        results.sort(key=lambda x: x.confidence_adjustment)
        
        return results
    
    def get_refresh_queue(self, knowledge_graph: Dict) -> List[Dict]:
        """获取需要刷新的知识队列"""
        queue = []
        
        # 1. 低置信度知识
        low_conf = self.get_low_confidence_knowledge()
        for fb in low_conf:
            queue.append({
                "knowledge_id": fb.knowledge_id,
                "knowledge_name": fb.knowledge_name,
                "reason": fb.refresh_reason,
                "priority": "high",
                "type": "feedback"
            })
        
        # 2. 长时间未使用的知识
        now = datetime.now()
        for category in knowledge_graph.get("categories", {}).values():
            for topic in category.get("topics", []):
                for kb_type in ["concepts", "practices"]:
                    for item in topic.get(kb_type, []):
                        if isinstance(item, dict):
                            name = item.get("name", "")
                            last_used = item.get("last_used", "")
                            
                            if last_used:
                                try:
                                    last_date = datetime.fromisoformat(last_used)
                                    days_since = (now - last_date).days
                                    
                                    if days_since >= self.STALE_DAYS:
                                        queue.append({
                                            "knowledge_id": name,
                                            "knowledge_name": name,
                                            "reason": f"{days_since} 天未使用",
                                            "priority": "medium",
                                            "type": "stale"
                                        })
                                except Exception as e:
                                    logger.warning(f"Unexpected error in feedback_loop.py:330: {e}")
        
        # 去重并排序
        seen = set()
        unique_queue = []
        for item in queue:
            if item["knowledge_id"] not in seen:
                seen.add(item["knowledge_id"])
                unique_queue.append(item)
        
        # 按优先级排序
        priority_order = {"high": 0, "medium": 1, "low": 2}
        unique_queue.sort(key=lambda x: priority_order.get(x["priority"], 2))
        
        return unique_queue


class FeedbackLoop:
    """反馈闭环主控制器"""
    
    def __init__(self, storage_file: str = None):
        self.collector = FeedbackCollector(storage_file)
        self.analyzer = FeedbackAnalyzer(self.collector)
    
    def record(self, skill_id: str, knowledge_id: str, knowledge_type: str,
              success: bool, user_rating: int = None, feedback: str = "",
              context: str = ""):
        """记录使用反馈"""
        self.collector.record_usage(
            skill_id=skill_id,
            knowledge_id=knowledge_id,
            knowledge_type=knowledge_type,
            success=success,
            user_rating=user_rating,
            feedback=feedback,
            context=context
        )
    
    def analyze(self, knowledge_id: str, knowledge_name: str, 
               item_type: str) -> KnowledgeFeedback:
        """分析知识反馈"""
        return self.analyzer.analyze_knowledge(
            knowledge_id, knowledge_name, item_type
        )
    
    def get_refresh_queue(self, knowledge_graph: Dict = None) -> List[Dict]:
        """获取刷新队列"""
        if knowledge_graph is None:
            graph_file = os.path.join(PATHS.get("references_dir", "./references"), 
                                      "knowledge_graph.json")
            if os.path.exists(graph_file):
                with open(graph_file, 'r', encoding='utf-8') as f:
                    knowledge_graph = json.load(f)
            else:
                knowledge_graph = {"categories": {}}
        
        return self.analyzer.get_refresh_queue(knowledge_graph)
    
    def adjust_knowledge_confidence(self, base_confidence: float, 
                                   knowledge_id: str) -> float:
        """调整知识置信度"""
        feedback = self.feedback_cache.get(knowledge_id)
        
        if not feedback:
            return base_confidence
        
        # 基础置信度 + 反馈调整
        adjusted = base_confidence + feedback.confidence_adjustment
        
        # 限制范围
        return max(0.0, min(1.0, adjusted))
    
    @property
    def feedback_cache(self) -> Dict:
        return self.analyzer.feedback_cache


def create_feedback_loop(storage_file: str = None) -> FeedbackLoop:
    """创建反馈闭环实例"""
    return FeedbackLoop(storage_file)


if __name__ == "__main__":
    # 测试
    loop = create_feedback_loop()
    
    # 模拟记录
    loop.record("product-planning", "OKR", "concept", success=True, user_rating=5)
    loop.record("product-planning", "OKR", "concept", success=True, user_rating=4)
    loop.record("product-planning", "OKR", "concept", success=False, feedback="定义不清晰")
    loop.record("product-planning", "MVP", "concept", success=True)
    loop.record("product-planning", "MVP", "concept", success=True)
    
    # 分析
    feedback = loop.analyze("OKR", "OKR", "concept")
    print(f"OKR 反馈分析:")
    print(f"  成功率: {feedback.success_rate:.0%}")
    print(f"  平均评分: {feedback.avg_rating:.1f}")
    print(f"  置信度调整: {feedback.confidence_adjustment:+.2f}")
    print(f"  需要刷新: {feedback.needs_refresh}")
    
    # 获取刷新队列
    queue = loop.get_refresh_queue()
    print(f"\n刷新队列 ({len(queue)} 项):")
    for item in queue[:5]:
        print(f"  - {item['knowledge_name']}: {item['reason']} ({item['priority']})")
