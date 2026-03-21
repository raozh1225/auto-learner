#!/usr/bin/env python3
"""
Checkpoint Manager - 断点续传管理器 v4.2

保存和恢复处理进度，支持中断后继续执行
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, asdict

from constants import CheckpointSettings
from logger import logger


@dataclass
class Checkpoint:
    """检查点数据"""
    pipeline_run_id: str
    timestamp: str
    completed_topics: List[str]
    failed_topics: List[str]
    skipped_topics: List[str]
    current_topic: Optional[str]
    total_topics: int
    processed_count: int
    quality_scores: Dict[str, float]
    metadata: Dict
    
    @classmethod
    def create_new(cls, run_id: str, total: int) -> 'Checkpoint':
        return cls(
            pipeline_run_id=run_id,
            timestamp=datetime.now().isoformat(),
            completed_topics=[],
            failed_topics=[],
            skipped_topics=[],
            current_topic=None,
            total_topics=total,
            processed_count=0,
            quality_scores={},
            metadata={}
        )
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Checkpoint':
        return cls(**data)
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    def is_expired(self, max_age_hours: int = None) -> bool:
        max_age = max_age_hours or CheckpointSettings.MAX_CHECKPOINT_AGE_HOURS
        checkpoint_time = datetime.fromisoformat(self.timestamp)
        return datetime.now() - checkpoint_time > timedelta(hours=max_age)
    
    def get_pending_topics(self, all_topics: List[str]) -> List[str]:
        completed = set(self.completed_topics)
        return [t for t in all_topics if t not in completed]


class CheckpointManager:
    """检查点管理器"""
    
    def __init__(self, checkpoint_dir: str = None, enabled: bool = True):
        self.enabled = enabled and CheckpointSettings.CHECKPOINT_ENABLED
        self.checkpoint_dir = checkpoint_dir or os.path.join(os.getcwd(), ".checkpoints")
        self.checkpoint_file = os.path.join(self.checkpoint_dir, CheckpointSettings.CHECKPOINT_FILE)
        self._current: Optional[Checkpoint] = None
        
        if self.enabled:
            os.makedirs(self.checkpoint_dir, exist_ok=True)
    
    def start_checkpoint(self, run_id: str, total_topics: int) -> Checkpoint:
        """开始新的检查点"""
        if not self.enabled:
            return None
        
        self._current = Checkpoint.create_new(run_id, total_topics)
        self._save()
        return self._current
    
    def load_checkpoint(self, run_id: str = None) -> Optional[Checkpoint]:
        """加载检查点"""
        if not self.enabled or not os.path.exists(self.checkpoint_file):
            return None
        
        try:
            with open(self.checkpoint_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            checkpoint = Checkpoint.from_dict(data)
            
            if checkpoint.is_expired():
                self.clear_checkpoint()
                return None
            
            if run_id and checkpoint.pipeline_run_id != run_id:
                return None
            
            self._current = checkpoint
            return checkpoint
        except Exception:
            return None
    
    def update_progress(
        self,
        topic: str = None,
        completed: List[str] = None,
        failed: List[str] = None,
        skipped: List[str] = None,
        quality_scores: Dict[str, float] = None
    ) -> None:
        """更新进度"""
        if not self.enabled or self._current is None:
            return
        
        if topic is not None:
            self._current.current_topic = topic
        
        if completed is not None:
            self._current.completed_topics = completed
            self._current.processed_count = len(completed)
        
        if failed is not None:
            self._current.failed_topics = failed
        
        if skipped is not None:
            self._current.skipped_topics = skipped
        
        if quality_scores is not None:
            self._current.quality_scores.update(quality_scores)
        
        self._current.timestamp = datetime.now().isoformat()
        self._save()
    
    def mark_topic_completed(self, topic: str, quality_score: float = None) -> None:
        """标记主题完成"""
        if not self.enabled or self._current is None:
            return
        
        if topic in self._current.failed_topics:
            self._current.failed_topics.remove(topic)
        
        if topic not in self._current.completed_topics:
            self._current.completed_topics.append(topic)
            self._current.processed_count = len(self._current.completed_topics)
        
        if quality_score is not None:
            self._current.quality_scores[topic] = quality_score
        
        self._current.current_topic = None
        self._current.timestamp = datetime.now().isoformat()
        self._save()
    
    def mark_topic_failed(self, topic: str) -> None:
        """标记主题失败"""
        if not self.enabled or self._current is None:
            return
        
        if topic not in self._current.failed_topics:
            self._current.failed_topics.append(topic)
        
        self._current.current_topic = None
        self._current.timestamp = datetime.now().isoformat()
        self._save()
    
    def clear_checkpoint(self) -> None:
        """清除检查点"""
        if os.path.exists(self.checkpoint_file):
            os.remove(self.checkpoint_file)
        self._current = None
    
    def get_pending_topics(self, all_topics: List[str]) -> List[str]:
        """获取待处理的主题"""
        if not self.enabled or self._current is None:
            return all_topics
        
        return self._current.get_pending_topics(all_topics)
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        if not self._current:
            return {}
        
        return {
            "total": self._current.total_topics,
            "completed": len(self._current.completed_topics),
            "failed": len(self._current.failed_topics),
            "skipped": len(self._current.skipped_topics),
            "pending": self._current.total_topics - self._current.processed_count,
            "progress_pct": round(self._current.processed_count / max(1, self._current.total_topics) * 100, 1)
        }
    
    def _save(self) -> None:
        """原子保存检查点"""
        if not self.enabled or self._current is None:
            return
        
        temp_file = self.checkpoint_file + ".tmp"
        try:
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(self._current.to_dict(), f, ensure_ascii=False, indent=2)
            os.replace(temp_file, self.checkpoint_file)
        except Exception as e:
            logger.debug(f"检查点保存失败: {e}")


if __name__ == "__main__":
    cm = CheckpointManager()
    
    print("=" * 50)
    print("Checkpoint Manager Test")
    print("=" * 50)
    
    checkpoint = cm.start_checkpoint("test_run_001", 10)
    print(f"Started checkpoint: {checkpoint.pipeline_run_id}")
    
    cm.mark_topic_completed("Topic A", 0.8)
    cm.mark_topic_completed("Topic B", 0.7)
    cm.mark_topic_failed("Topic C")
    
    stats = cm.get_stats()
    print(f"Stats: {stats}")
    
    cm.clear_checkpoint()
    print("Checkpoint cleared")
    
    print("=" * 50)
