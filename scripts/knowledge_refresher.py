#!/usr/bin/env python3
"""
Knowledge Refresher - 知识刷新模块 v4.0

功能：
1. 自动识别长时间未使用的知识
2. 基于置信度衰减调整知识权重
3. 批量排队重学低质量知识
"""

import json
import os
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from config import PATHS
from logger import logger


class RefreshPriority(Enum):
    """刷新优先级"""
    CRITICAL = 0  # 严重过期/质量极低
    HIGH = 1      # 高优先级
    MEDIUM = 2    # 中优先级
    LOW = 3       # 低优先级
    NONE = 4      # 不需要刷新


@dataclass
class RefreshTask:
    """刷新任务"""
    knowledge_id: str
    knowledge_name: str
    item_type: str  # concept, practice, template
    category: str
    reason: str
    priority: RefreshPriority
    created_at: str
    attempts: int = 0
    last_attempt: str = ""
    status: str = "pending"  # pending, in_progress, completed, failed
    result: str = ""


@dataclass
class RefreshStats:
    """刷新统计"""
    total_tasks: int = 0
    pending: int = 0
    in_progress: int = 0
    completed: int = 0
    failed: int = 0
    avg_refresh_interval: float = 0.0


class KnowledgeDecayCalculator:
    """知识衰减计算器"""
    
    # 衰减配置
    DECAY_CONFIG = {
        "base_rate": 0.01,         # 每天衰减 1%
        "min_confidence": 0.2,     # 最低置信度
        "decay_start_days": 30,    # 30天后开始衰减
        "max_decay_days": 180,     # 最多衰减到180天
        "refresh_threshold": 0.3    # 低于此值触发刷新
    }
    
    @classmethod
    def calculate_decay(cls, last_used: str, base_confidence: float = 0.8) -> float:
        """
        计算衰减后的置信度
        
        Args:
            last_used: 最后使用时间 (ISO格式)
            base_confidence: 基础置信度
        
        Returns:
            衰减后的置信度
        """
        if not last_used:
            return base_confidence
        
        try:
            last_date = datetime.fromisoformat(last_used)
            days_since = (datetime.now() - last_date).days
        except:
            return base_confidence
        
        config = cls.DECAY_CONFIG
        
        # 30天内不衰减
        if days_since <= config["decay_start_days"]:
            return base_confidence
        
        # 超过180天衰减到最低
        if days_since >= config["max_decay_days"]:
            return config["min_confidence"]
        
        # 线性衰减
        effective_days = days_since - config["decay_start_days"]
        effective_range = config["max_decay_days"] - config["decay_start_days"]
        
        decay_amount = effective_days / effective_range * (base_confidence - config["min_confidence"])
        
        return max(config["min_confidence"], base_confidence - decay_amount)
    
    @classmethod
    def needs_refresh(cls, confidence: float, last_used: str = "",
                     min_uses: int = 0) -> bool:
        """判断是否需要刷新"""
        # 置信度过低
        if confidence < cls.DECAY_CONFIG["refresh_threshold"]:
            return True
        
        # 长时间未使用
        if last_used:
            decay = cls.calculate_decay(last_used)
            if decay < cls.DECAY_CONFIG["refresh_threshold"]:
                return True
        
        # 使用次数太少
        if min_uses < 3 and confidence < 0.5:
            return True
        
        return False


class KnowledgeRefresher:
    """知识刷新器"""
    
    # 刷新配置
    REFRESH_CONFIG = {
        "stale_days": 90,           # 90天未使用视为过期
        "critical_days": 180,       # 180天未使用严重过期
        "low_confidence_threshold": 0.4,
        "critical_confidence_threshold": 0.3,
        "batch_size": 10,          # 每批刷新数量
        "max_attempts": 3,          # 最大尝试次数
        "cooldown_hours": 24        # 刷新失败后冷却时间
    }
    
    def __init__(self, storage_file: str = None, knowledge_graph_file: str = None):
        self.storage_file = storage_file or os.path.join(
            PATHS.get("references_dir", "./references"),
            "refresh_queue.json"
        )
        self.knowledge_graph_file = knowledge_graph_file or os.path.join(
            PATHS.get("references_dir", "./references"),
            "knowledge_graph.json"
        )
        
        self.tasks: List[RefreshTask] = []
        self.stats = RefreshStats()
        self.decay_calc = KnowledgeDecayCalculator()
        
        self._load()
    
    def _load(self):
        """加载刷新队列"""
        if os.path.exists(self.storage_file):
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.tasks = [RefreshTask(**t) for t in data.get("tasks", [])]
                    logger.info(f"加载 {len(self.tasks)} 个刷新任务")
            except Exception as e:
                logger.warning(f"加载刷新队列失败: {e}")
    
    def _save(self):
        """保存刷新队列"""
        os.makedirs(os.path.dirname(self.storage_file), exist_ok=True)
        try:
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "tasks": [t.__dict__ for t in self.tasks],
                    "stats": {
                        "total_tasks": self.stats.total_tasks,
                        "pending": self.stats.pending,
                        "completed": self.stats.completed,
                        "failed": self.stats.failed
                    },
                    "last_updated": datetime.now().isoformat()
                }, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"保存刷新队列失败: {e}")
    
    def scan_knowledge_graph(self, feedback_data: Dict = None) -> List[RefreshTask]:
        """
        扫描知识图谱，识别需要刷新的知识
        
        Args:
            feedback_data: 反馈数据（可选，用于结合反馈分析）
        
        Returns:
            需要刷新的知识列表
        """
        if not os.path.exists(self.knowledge_graph_file):
            logger.warning(f"知识图谱文件不存在: {self.knowledge_graph_file}")
            return []
        
        try:
            with open(self.knowledge_graph_file, 'r', encoding='utf-8') as f:
                graph = json.load(f)
        except Exception as e:
            logger.error(f"加载知识图谱失败: {e}")
            return []
        
        new_tasks = []
        now = datetime.now()
        feedback_data = feedback_data or {}
        
        for category_id, category in graph.get("categories", {}).items():
            for topic in category.get("topics", []):
                topic_id = topic.get("id", "")
                
                for kb_type in ["concepts", "practices", "templates"]:
                    items = topic.get(kb_type, [])
                    
                    for item in items:
                        if isinstance(item, dict):
                            name = item.get("name", "")
                            last_used = item.get("last_used", "")
                            base_confidence = item.get("confidence", 0.8)
                        elif isinstance(item, str):
                            name = item
                            last_used = ""
                            base_confidence = 0.8
                        else:
                            continue
                        
                        # 检查是否已在队列中
                        if any(t.knowledge_id == name and t.status in ["pending", "in_progress"] 
                               for t in self.tasks):
                            continue
                        
                        # 计算当前置信度（考虑衰减）
                        current_confidence = self.decay_calc.calculate_decay(
                            last_used, base_confidence
                        )
                        
                        # 判断优先级
                        priority = self._determine_priority(
                            current_confidence, last_used, now, feedback_data.get(name)
                        )
                        
                        if priority != RefreshPriority.NONE:
                            reason = self._get_refresh_reason(
                                current_confidence, last_used, now, feedback_data.get(name)
                            )
                            
                            task = RefreshTask(
                                knowledge_id=name,
                                knowledge_name=name,
                                item_type=kb_type,
                                category=category_id,
                                reason=reason,
                                priority=priority,
                                created_at=now.isoformat()
                            )
                            
                            new_tasks.append(task)
        
        # 添加到队列
        self.tasks.extend(new_tasks)
        self._update_stats()
        self._save()
        
        logger.info(f"扫描完成，新增 {len(new_tasks)} 个刷新任务")
        
        return new_tasks
    
    def _determine_priority(self, confidence: float, last_used: str,
                           now: datetime, feedback: Dict = None) -> RefreshPriority:
        """确定刷新优先级"""
        config = self.REFRESH_CONFIG
        
        # 计算未使用天数
        days_unused = 0
        if last_used:
            try:
                last_date = datetime.fromisoformat(last_used)
                days_unused = (now - last_date).days
            except Exception as e:
                logger.warning(f"Unexpected error in knowledge_refresher.py:285: {e}")
        
        # 基于置信度
        if confidence < config["critical_confidence_threshold"]:
            return RefreshPriority.CRITICAL
        
        if confidence < config["low_confidence_threshold"]:
            return RefreshPriority.HIGH
        
        # 基于未使用时间
        if days_unused >= config["critical_days"]:
            return RefreshPriority.CRITICAL
        
        if days_unused >= config["stale_days"]:
            return RefreshPriority.MEDIUM
        
        # 基于反馈
        if feedback:
            success_rate = feedback.get("success_rate", 1.0)
            if success_rate < 0.3:
                return RefreshPriority.HIGH
        
        return RefreshPriority.NONE
    
    def _get_refresh_reason(self, confidence: float, last_used: str,
                           now: datetime, feedback: Dict = None) -> str:
        """获取刷新原因"""
        reasons = []
        
        if confidence < 0.3:
            reasons.append(f"置信度过低 ({confidence:.0%})")
        
        if last_used:
            try:
                days = (now - datetime.fromisoformat(last_used)).days
                if days >= 180:
                    reasons.append(f"严重过期 ({days}天)")
                elif days >= 90:
                    reasons.append(f"过期未使用 ({days}天)")
            except Exception as e:
                logger.warning(f"Unexpected error in knowledge_refresher.py:325: {e}")
        
        if feedback:
            success_rate = feedback.get("success_rate", 1.0)
            if success_rate < 0.5:
                reasons.append(f"成功率低 ({success_rate:.0%})")
        
        return "; ".join(reasons) if reasons else "定期刷新"
    
    def get_next_batch(self, limit: int = None) -> List[RefreshTask]:
        """获取下一批待刷新的任务"""
        limit = limit or self.REFRESH_CONFIG["batch_size"]
        
        # 按优先级排序
        pending = [t for t in self.tasks if t.status == "pending"]
        pending.sort(key=lambda x: (x.priority.value, x.created_at))
        
        # 检查冷却
        now = datetime.now()
        available = []
        
        for task in pending:
            if task.attempts >= self.REFRESH_CONFIG["max_attempts"]:
                continue
            
            if task.last_attempt:
                try:
                    last = datetime.fromisoformat(task.last_attempt)
                    hours_since = (now - last).total_seconds() / 3600
                    if hours_since < self.REFRESH_CONFIG["cooldown_hours"]:
                        continue
                except Exception as e:
                    logger.warning(f"Unexpected error in knowledge_refresher.py:357: {e}")
            
            available.append(task)
        
        return available[:limit]
    
    def mark_in_progress(self, task_ids: List[str]):
        """标记任务为进行中"""
        for task in self.tasks:
            if task.knowledge_id in task_ids:
                task.status = "in_progress"
                task.last_attempt = datetime.now().isoformat()
                task.attempts += 1
        self._save()
    
    def mark_completed(self, task_ids: List[str], new_confidence: float = None):
        """标记任务为完成"""
        for task in self.tasks:
            if task.knowledge_id in task_ids:
                task.status = "completed"
                task.result = f"成功刷新，新置信度: {new_confidence:.2f}" if new_confidence else "成功"
        self._update_stats()
        self._save()
    
    def mark_failed(self, task_ids: List[str], reason: str = ""):
        """标记任务为失败"""
        for task in self.tasks:
            if task.knowledge_id in task_ids:
                task.status = "failed"
                task.result = reason
        self._update_stats()
        self._save()
    
    def _update_stats(self):
        """更新统计"""
        self.stats.total_tasks = len(self.tasks)
        self.stats.pending = sum(1 for t in self.tasks if t.status == "pending")
        self.stats.in_progress = sum(1 for t in self.tasks if t.status == "in_progress")
        self.stats.completed = sum(1 for t in self.tasks if t.status == "completed")
        self.stats.failed = sum(1 for t in self.tasks if t.status == "failed")
    
    def get_stats(self) -> RefreshStats:
        """获取统计信息"""
        self._update_stats()
        return self.stats
    
    def get_queue_summary(self) -> Dict:
        """获取队列摘要"""
        self._update_stats()
        
        by_priority = {}
        for p in RefreshPriority:
            count = sum(1 for t in self.tasks 
                       if t.status == "pending" and t.priority == p)
            by_priority[p.name] = count
        
        return {
            "total": self.stats.total_tasks,
            "pending": self.stats.pending,
            "in_progress": self.stats.in_progress,
            "completed": self.stats.completed,
            "failed": self.stats.failed,
            "by_priority": by_priority
        }


class RefreshExecutor:
    """刷新执行器"""
    
    def __init__(self, refresher: KnowledgeRefresher, extractor=None):
        self.refresher = refresher
        self.extractor = extractor  # 注入知识提取器
    
    def execute_batch(self, batch_size: int = None) -> Dict:
        """
        执行一批刷新任务
        
        Args:
            batch_size: 批量大小
        
        Returns:
            执行结果
        """
        tasks = self.refresher.get_next_batch(batch_size)
        
        if not tasks:
            return {"executed": 0, "success": 0, "failed": 0, "message": "没有待执行任务"}
        
        task_ids = [t.knowledge_id for t in tasks]
        self.refresher.mark_in_progress(task_ids)
        
        results = {"executed": len(tasks), "success": 0, "failed": 0}
        
        for task in tasks:
            try:
                if self.extractor:
                    # 使用提取器重新提取
                    new_result = self.extractor.extract_knowledge(
                        topic=task.knowledge_name,
                        category=task.category
                    )
                    
                    if new_result.get("success"):
                        self.refresher.mark_completed(
                            [task.knowledge_id],
                            new_result.get("quality_score")
                        )
                        results["success"] += 1
                    else:
                        self.refresher.mark_failed(
                            [task.knowledge_id],
                            new_result.get("error", "提取失败")
                        )
                        results["failed"] += 1
                else:
                    # 无提取器，只标记完成
                    self.refresher.mark_completed([task.knowledge_id])
                    results["success"] += 1
                    
            except Exception as e:
                self.refresher.mark_failed([task.knowledge_id], str(e))
                results["failed"] += 1
        
        return results


def create_refresher(storage_file: str = None) -> KnowledgeRefresher:
    """创建知识刷新器"""
    return KnowledgeRefresher(storage_file)


if __name__ == "__main__":
    # 测试
    refresher = create_refresher()
    
    # 模拟扫描（需要知识图谱文件）
    # tasks = refresher.scan_knowledge_graph()
    
    # 打印摘要
    summary = refresher.get_queue_summary()
    print("刷新队列摘要:")
    print(f"  总任务: {summary['total']}")
    print(f"  待处理: {summary['pending']}")
    print(f"  进行中: {summary['in_progress']}")
    print(f"  已完成: {summary['completed']}")
    print(f"  失败: {summary['failed']}")
    print(f"  按优先级: {summary['by_priority']}")
    
    # 测试衰减计算
    from datetime import timedelta
    
    base_date = (datetime.now() - timedelta(days=60)).isoformat()
    decayed = KnowledgeDecayCalculator.calculate_decay(base_date, 0.8)
    print(f"\n60天前知识的衰减置信度: {decayed:.2f}")
    
    base_date = (datetime.now() - timedelta(days=120)).isoformat()
    decayed = KnowledgeDecayCalculator.calculate_decay(base_date, 0.8)
    print(f"120天前知识的衰减置信度: {decayed:.2f}")
