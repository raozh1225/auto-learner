# Auto-Learner v4.0 优化实施清单

**更新时间:** 2026-03-20

---

## 一、执行前检查

### 1.1 文件完整性检查

```bash
# 检查优化代码是否存在
ls optimization/code/
# 预期输出:
#   feedback_loop.py
#   knowledge_refresher.py
#   quality_assurer.py
#   quality_config.json
#   source_weights.json
```

### 1.2 备份知识库

```bash
# 备份知识图谱
copy references\knowledge_graph.json references\knowledge_graph.json.backup
copy references\topics.json references\topics.json.backup
```

---

## 二、集成步骤

### 步骤 1: 复制优化代码

```powershell
# 复制质量保障模块
copy optimization\code\quality_assurer.py scripts\quality_assurer.py

# 复制反馈闭环模块
copy optimization\code\feedback_loop.py scripts\feedback_loop.py

# 复制知识刷新模块
copy optimization\code\knowledge_refresher.py scripts\knowledge_refresher.py

# 复制配置文件
copy optimization\code\quality_config.json references\quality_config.json
copy optimization\code\source_weights.json references\source_weights.json
```

### 步骤 2: 修改 config.py

在 `config.py` 中添加配置项：

```python
# === v4.0 优化配置 ===
OPTIMIZATION = {
    # 质量保障
    "quality": {
        "enabled": True,
        "min_score": 0.4,           # 最低质量分数
        "max_retries": 3,           # 最大重炼次数
        "retry_delay": 5,           # 重炼延迟(秒)
    },
    
    # 来源追踪
    "source_tracking": {
        "enabled": True,
        "max_sources_per_item": 5,  # 每个条目最多来源数
    },
    
    # 反馈闭环
    "feedback": {
        "enabled": True,
        "storage_file": "references/feedback_records.json",
        "min_confidence": 0.3,      # 最低置信度
        "success_bonus": 0.05,      # 成功加成
        "failure_penalty": -0.15,   # 失败惩罚
    },
    
    # 知识刷新
    "refresher": {
        "enabled": True,
        "stale_days": 90,           # 过期天数
        "batch_size": 10,           # 批量大小
        "storage_file": "references/refresh_queue.json",
    }
}
```

### 步骤 3: 修改 llm_client.py

在导入部分添加：

```python
# 添加优化模块导入
try:
    from quality_assurer import QualityAssurer, create_quality_assurer
    OPTIMIZATION_ENABLED = True
except ImportError:
    OPTIMIZATION_ENABLED = False
    QualityAssurer = None
```

在提取方法中添加质量保障：

```python
def extract_knowledge(self, content, topic, category, ...):
    # 原有的提取逻辑...
    
    # v4.0 优化: 质量保障
    if OPTIMIZATION_ENABLED and self.config.get("quality", {}).get("enabled"):
        assurer = create_quality_assurer(self)
        result = assurer.extract_with_refining(
            content, topic, sources=search_results
        )
        return result
    
    # 原有的返回逻辑...
```

### 步骤 4: 修改 auto_pipeline.py

添加重炼机制集成：

```python
# 在学习循环中添加
for topic in topics:
    result = learn_topic(topic)
    
    # v4.0: 质量检查
    if not quality_check(result):
        # 自动重炼
        result = refine_with_strategies(result)
    
    save_to_graph(result)
```

---

## 三、验证步骤

### 3.1 运行测试

```bash
# 运行单元测试
python tests/test_core.py

# 运行集成测试
python scripts/universal_tester.py --all

# 运行质量检查
python -c "
from scripts.quality_assurer import create_quality_assurer
assurer = create_quality_assurer()
print('质量保障模块:', 'OK' if assurer else 'FAIL')
"
```

### 3.2 检查日志

```bash
# 检查是否有错误
grep -i error logs/*.log

# 检查优化模块是否被调用
grep -i "quality_assurer\|feedback_loop\|refresher" logs/*.log
```

---

## 四、常见问题

### Q1: 集成后出现 ImportError

**解决:**
```bash
# 检查文件是否复制成功
ls scripts/quality_assurer.py

# 检查依赖是否安装
pip install dataclasses-json  # 如需要
```

### Q2: 质量评估过于严格

**解决:** 调整 `config.py` 中的阈值
```python
"min_score": 0.3,  # 从 0.4 降低到 0.3
```

### Q3: 重炼导致超时

**解决:** 减少重炼次数或增加超时时间
```python
"max_retries": 1,  # 从 3 减少到 1
"retry_delay": 10,  # 增加延迟
```

---

## 五、回滚方案

如果集成失败，执行以下回滚：

```bash
# 1. 恢复知识库
copy references\knowledge_graph.json.backup references\knowledge_graph.json
copy references\topics.json.backup references\topics.json

# 2. 移除优化代码
del scripts\quality_assurer.py
del scripts\feedback_loop.py
del scripts\knowledge_refresher.py

# 3. 恢复配置文件
del references\quality_config.json
del references\source_weights.json
```

---

## 六、进度追踪

| 任务 | 状态 | 完成时间 | 备注 |
|------|------|----------|------|
| 复制优化代码 | ⬜ | - | - |
| 修改 config.py | ⬜ | - | - |
| 修改 llm_client.py | ⬜ | - | - |
| 修改 auto_pipeline.py | ⬜ | - | - |
| 运行测试验证 | ⬜ | - | - |
| 清理数据污染 | ⬜ | - | - |

---

*本文档需要配合 OPTIMIZATION_v4.0.md 使用*
