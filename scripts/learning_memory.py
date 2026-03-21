#!/usr/bin/env python3
"""
增量学习记忆系统 (Long-term Memory)
记录学习进度，自动跳过已充分学习的主题
"""
import json
import os
from datetime import datetime
from typing import Dict, List, Optional

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEMORY_FILE = os.path.join(SKILL_DIR, "references", "learning_memory.json")


class LearningMemory:
    """增量学习记忆管理器"""
    
    def __init__(self):
        self.memory = self._load()
    
    def _load(self) -> dict:
        """加载记忆"""
        if os.path.exists(MEMORY_FILE):
            try:
                with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Unexpected error in learning_memory.py:27: {e}")
        return {
            "version": "1.0",
            "topics": {},  # topic_id -> memory
            "sessions": [],  # 学习会话记录
            "summary": {}  # 全局知识摘要
        }
    
    def _save(self):
        """保存记忆"""
        self.memory["last_updated"] = datetime.now().isoformat()
        with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.memory, f, indent=2, ensure_ascii=False)
    
    def record_learned(self, topic_id: str, topic_name: str, quality: float, 
                       concepts: List[str], practices: List[str], templates: List[str]):
        """记录已学习的主题"""
        if topic_id not in self.memory["topics"]:
            self.memory["topics"][topic_id] = {
                "topic_name": topic_name,
                "learn_count": 0,
                "avg_quality": 0,
                "last_learned": None,
                "knowledge": {
                    "concepts": [],
                    "practices": [],
                    "templates": []
                }
            }
        
        m = self.memory["topics"][topic_id]
        m["learn_count"] += 1
        m["last_learned"] = datetime.now().isoformat()
        
        # 更新质量分数（指数移动平均）
        if m["avg_quality"] == 0:
            m["avg_quality"] = quality
        else:
            m["avg_quality"] = m["avg_quality"] * 0.7 + quality * 0.3
        
        # 合并知识（去重）
        m["knowledge"]["concepts"] = list(set(m["knowledge"]["concepts"] + concepts))[:50]
        m["knowledge"]["practices"] = list(set(m["knowledge"]["practices"] + practices))[:30]
        m["knowledge"]["templates"] = list(set(m["knowledge"]["templates"] + templates))[:20]
        
        self._save()
    
    def should_relearn(self, topic_id: str, min_quality: float = 0.7, 
                      max_learn_count: int = 3) -> tuple[bool, str]:
        """判断是否需要重新学习"""
        if topic_id not in self.memory["topics"]:
            return True, "first_time"
        
        m = self.memory["topics"][topic_id]
        
        # 质量足够且学习次数足够，不再学习
        if m["avg_quality"] >= min_quality and m["learn_count"] >= max_learn_count:
            return False, f"mastered(quality={m['avg_quality']:.2f},count={m['learn_count']})"
        
        # 质量不够，可以继续学习
        if m["avg_quality"] < min_quality:
            return True, f"improve_quality(current={m['avg_quality']:.2f})"
        
        # 学习次数不够
        return True, f"continue_learning(count={m['learn_count']})"
    
    def get_knowledge_summary(self) -> dict:
        """获取全局知识摘要"""
        all_concepts = set()
        all_practices = set()
        
        for m in self.memory["topics"].values():
            all_concepts.update(m["knowledge"]["concepts"][:20])
            all_practices.update(m["knowledge"]["practices"][:10])
        
        return {
            "total_topics": len(self.memory["topics"]),
            "unique_concepts": len(all_concepts),
            "unique_practices": len(all_practices),
            "top_concepts": list(all_concepts)[:30],
            "top_practices": list(all_practices)[:20]
        }
    
    def get_topic_memory(self, topic_id: str) -> Optional[dict]:
        """获取单个主题的记忆"""
        return self.memory["topics"].get(topic_id)


def init_memory():
    """初始化记忆系统"""
    mem = LearningMemory()
    print(f"""
╔══════════════════════════════════════════════════════════╗
║        增量学习记忆系统 v1.0                             ║
╚══════════════════════════════════════════════════════════╝
    已记忆主题: {len(mem.memory['topics'])}
    摘要: {mem.get_knowledge_summary()['unique_concepts']} 概念, {mem.get_knowledge_summary()['unique_practices']} 实践
""")
    return mem


if __name__ == "__main__":
    init_memory()