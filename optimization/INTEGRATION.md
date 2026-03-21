# Auto-Learner v4.0 集成指南

**版本**: v4.0  
**状态**: 存档待实施

---

## 一、文件位置

```
optimization/
├── proposals/
│   └── OPTIMIZATION_v4.0.md       # 优化方案文档
├── code/
│   ├── quality_assurer.py         # 质量保障核心模块
│   ├── feedback_loop.py           # 反馈闭环模块
│   ├── knowledge_refresher.py     # 知识刷新模块
│   ├── quality_config.json        # 质量配置
│   └── source_weights.json        # 来源权重配置
└── INTEGRATION.md                 # 本文件
```

---

## 二、修改清单

### 2.1 config.py 新增配置

```python
# 新增配置项
QUALITY = {
    "enabled": True,
    "min_quality_score": 0.4,
    "max_refine_attempts": 3,
    "refine_delay": 5,
}

FEEDBACK = {
    "enabled": True,
    "auto_adjust": True,
    "storage_file": "./references/feedback_records.json"
}

REFRESH = {
    "enabled": True,
    "stale_days": 90,
    "batch_size": 10,
}

SOURCE_TRACKING = {
    "enabled": True,
    "max_sources": 5,
}
```

### 2.2 llm_client.py 修改

**修改位置**: `extract_knowledge()` 方法

**原代码**:
```python
def extract_knowledge(self, content: str, topic: str, category: str = "") -> Optional[Dict]:
    # 直接提取
    result = self.chat(...)
    return {"success": True, "extracted": ...}
```

**修改后**:
```python
def extract_knowledge(self, content: str, topic: str, category: str = "") -> Optional[Dict]:
    # 导入质量保障模块
    from optimization.code.quality_assurer import QualityAssurer, SourceTracker
    
    # 创建来源追踪
    sources = SourceTracker.create_source_from_content(content)
    
    # 使用质量保障器提取
    assurer = QualityAssurer(self)
    result = assurer.extract_with_refining(content, topic, sources)
    
    return result
```

### 2.3 knowledge_graph.py 修改

**新增方法**:

```python
def add_topic_with_tracking(self, category_id: str, topic: Dict, sources: List = None):
    """添加主题（带来源追踪）"""
    if sources:
        topic["_meta"] = {
            "sources": sources,
            "extracted_at": datetime.now().isoformat(),
            "confidence": topic.get("quality_score", 0.5)
        }
    return self.add_topic(category_id, topic)

def update_knowledge_confidence(self, knowledge_id: str, adjustment: float):
    """更新知识置信度"""
    # 遍历所有知识，调整置信度
    for category in self.data["categories"].values():
        for topic in category.get("topics", []):
            for kb_type in ["concepts", "practices"]:
                for item in topic.get(kb_type, []):
                    if isinstance(item, dict) and item.get("name") == knowledge_id:
                        current = item.get("confidence", 0.5)
                        item["confidence"] = max(0.0, min(1.0, current + adjustment))
```

### 2.4 learning_memory.py 修改

**新增方法**:

```python
def record_feedback(self, knowledge_id: str, success: bool, rating: int = None):
    """记录使用反馈"""
    from optimization.code.feedback_loop import create_feedback_loop
    
    loop = create_feedback_loop()
    loop.record(
        skill_id="auto-learner",
        knowledge_id=knowledge_id,
        knowledge_type="concept",
        success=success,
        user_rating=rating
    )

def get_confidence_adjustment(self, knowledge_id: str) -> float:
    """获取置信度调整值"""
    from optimization.code.feedback_loop import create_feedback_loop
    
    loop = create_feedback_loop()
    feedback = loop.analyze(knowledge_id, knowledge_id, "concept")
    return feedback.confidence_adjustment
```

---

## 三、新增定时任务

### 3.1 知识刷新定时任务

```python
# scripts/knowledge_refresh_scheduler.py

import schedule
import time

from optimization.code.knowledge_refresher import create_refresher, RefreshExecutor
from scripts.llm_client import get_llm_client

def refresh_knowledge_batch():
    """刷新一批知识"""
    print("开始知识刷新...")
    
    refresher = create_refresher()
    executor = RefreshExecutor(refresher, get_llm_client())
    
    # 扫描待刷新知识
    refresher.scan_knowledge_graph()
    
    # 执行刷新
    result = executor.execute_batch(batch_size=10)
    
    print(f"刷新完成: {result}")
    
    return result

def main():
    # 每周日凌晨3点执行
    schedule.every().sunday.at("03:00").do(refresh_knowledge_batch)
    
    # 每天检查一次
    schedule.every().day.at("04:00").do(refresh_knowledge_batch)
    
    while True:
        schedule.run_pending()
        time.sleep(3600)

if __name__ == "__main__":
    main()
```

---

## 四、API 集成点

### 4.1 Skill 调用时记录反馈

在 Skill 执行后，自动记录反馈：

```python
# skill 执行后自动调用
feedback_loop.record(
    skill_id=skill_name,
    knowledge_id=concept_name,
    knowledge_type="concept",
    success=context.get("success", True),
    user_rating=context.get("rating"),
    context=context.get("task_description")
)
```

### 4.2 知识提取时追踪来源

```python
# auto_pipeline.py 中

# 在 process_single_report 函数中
sources = [
    {"url": r.get("url"), "title": r.get("title")}
    for r in results[:5]
]

# 调用提取
result = extract_with_llm(results, topic, sources=sources)
```

---

## 五、数据结构变更

### 5.1 知识图谱新增字段

```json
{
  "categories": {
    "product-planning": {
      "name": "产品规划",
      "topics": [
        {
          "id": "product-planning-01",
          "name": "产品规划与立项",
          "concepts": [
            {
              "name": "OKR",
              "confidence": 0.85,
              "sources": [
                {"url": "https://wikipedia.org/OKR", "weight": 0.95}
              ],
              "verified": true,
              "last_used": "2026-03-15T10:00:00",
              "use_count": 15
            }
          ],
          "_meta": {
            "sources": [...],
            "extracted_at": "2026-03-20T08:00:00",
            "confidence": 0.75
          }
        }
      ]
    }
  }
}
```

### 5.2 新增数据文件

```
references/
├── knowledge_graph.json      # 已更新（含来源追踪）
├── feedback_records.json     # 反馈记录（新增）
├── refresh_queue.json        # 刷新队列（新增）
└── topics.json               # 保持不变
```

---

## 六、测试验证

### 6.1 单元测试

```python
# tests/test_quality_v4.py

import unittest
from optimization.code.quality_assurer import QualityAssurer, SourceTracker
from optimization.code.feedback_loop import create_feedback_loop
from optimization.code.knowledge_refresher import create_refresher

class TestQualityAssurer(unittest.TestCase):
    def test_quality_assessment(self):
        assurer = QualityAssurer()
        
        # 高质量
        passed, score, issues = assurer.assess_quality({
            "concepts": ["A", "B", "C"],
            "practices": ["X", "Y", "Z"]
        })
        self.assertTrue(passed)
        self.assertGreater(score, 0.6)
        
        # 低质量
        passed, score, issues = assurer.assess_quality({
            "concepts": [],
            "practices": []
        })
        self.assertFalse(passed)
        self.assertLess(score, 0.4)

class TestFeedbackLoop(unittest.TestCase):
    def test_feedback_recording(self):
        loop = create_feedback_loop()
        loop.record("test-skill", "OKR", "concept", success=True)
        loop.record("test-skill", "OKR", "concept", success=False)
        
        stats = loop.collector.get_knowledge_stats("OKR")
        self.assertEqual(stats["total_uses"], 2)
        self.assertEqual(stats["success_count"], 1)

class TestKnowledgeRefresher(unittest.TestCase):
    def test_decay_calculation(self):
        from datetime import datetime, timedelta
        
        # 30天内不衰减
        recent = (datetime.now() - timedelta(days=20)).isoformat()
        decay = KnowledgeDecayCalculator.calculate_decay(recent, 0.8)
        self.assertAlmostEqual(decay, 0.8, places=2)
        
        # 180天衰减到最低
        old = (datetime.now() - timedelta(days=200)).isoformat()
        decay = KnowledgeDecayCalculator.calculate_decay(old, 0.8)
        self.assertLessEqual(decay, 0.2)

if __name__ == "__main__":
    unittest.main()
```

### 6.2 验证命令

```bash
# 1. 测试质量评估
python -m pytest tests/test_quality_v4.py -v

# 2. 测试来源追踪
python optimization/code/quality_assurer.py

# 3. 测试反馈记录
python optimization/code/feedback_loop.py

# 4. 测试知识刷新
python optimization/code/knowledge_refresher.py
```

---

## 七、回滚方案

如果实施后出现问题，可以快速回滚：

### 7.1 禁用质量保障

```python
# config.py
QUALITY = {
    "enabled": False,  # 临时禁用
    ...
}
```

### 7.2 恢复原文件

```bash
# 保留原文件副本
cp scripts/llm_client.py scripts/llm_client.py.bak.v4
cp scripts/knowledge_graph.py scripts/knowledge_graph.py.bak.v4

# 如需回滚
cp scripts/llm_client.py.bak.v4 scripts/llm_client.py
cp scripts/knowledge_graph.py.bak.v4 scripts/knowledge_graph.py
```

### 7.3 清理新增数据

```bash
# 删除新增的数据文件
rm references/feedback_records.json
rm references/refresh_queue.json

# 恢复知识图谱（从备份）
# 需要保留修改前的 knowledge_graph.json 备份
```

---

## 八、实施检查清单

- [ ] 1. 备份原文件
- [ ] 2. 创建优化代码目录
- [ ] 3. 复制 quality_assurer.py
- [ ] 4. 复制 feedback_loop.py
- [ ] 5. 复制 knowledge_refresher.py
- [ ] 6. 复制配置文件
- [ ] 7. 修改 config.py
- [ ] 8. 修改 llm_client.py
- [ ] 9. 修改 knowledge_graph.py
- [ ] 10. 修改 learning_memory.py
- [ ] 11. 运行单元测试
- [ ] 12. 执行一次完整流程验证
- [ ] 13. 检查知识图谱输出格式

---

*本指南存档，待评审后按照步骤实施*
