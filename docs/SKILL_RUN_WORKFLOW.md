# Auto-Learner Skill 运行完善流程

## 一、系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                     Auto-Learner v3.0                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐            │
│   │  学习    │ -> │  编译    │ -> │  生成    │            │
│   │  Search  │    │  Compile │    │  Generate│            │
│   └──────────┘    └──────────┘    └──────────┘            │
│                                                             │
│   阶段1: 学习    阶段2: 编译    阶段3: 生成    阶段4: 优化  │
└─────────────────────────────────────────────────────────────┘
```

## 二、运行阶段详解

### 阶段1: 学习 (Learn)
1. 使用 SearXNG 搜索资料
2. 生成学习报告 (daily_*.json)
3. 补充核心知识点

### 阶段2: 编译 (Compile)
1. 将报告归类到知识图谱
2. 提取模板、检查清单、设计模式
3. 生成知识摘要

### 阶段3: 生成 (Generate)
1. 基于知识图谱生成 Skill
2. 包含工作流、模板库、检查清单
3. 输出到 skills/ 目录

### 阶段4: 优化 (Optimize)
1. 深度评估 (Deep Evaluator)
2. 清理污染 (Pollution Cleaner)
3. 去重优化 (Deduplicator)

## 三、执行命令

### 快速完整流程
```bash
python auto-learner/scripts/auto_pipeline.py --incremental --search --generate-skill --force
```

### 分步执行
```bash
# Step 1: 学习
python auto-learner/scripts/auto_pipeline.py --search

# Step 2: 编译 (LLM提取)
python auto-learner/scripts/auto_pipeline.py --incremental

# Step 3: 生成 Skill
python auto-learner/scripts/auto_pipeline.py --generate-skill
```

### 优化流程
```bash
# 深度评估
python auto-learner/scripts/deep_evaluator.py

# 持续改进
python auto-learner/scripts/continuous_improver.py
```

## 四、质量标准

| 指标 | 目标值 | 当前值 |
|------|--------|--------|
| 平均评分 | 95+ | 待测试 |
| 通过率 | 100% | 待测试 |
| 无污染 | 是 | 待验证 |
| 模板数量 | ≥5/技能 | 待验证 |

## 五、待优化项

1. [ ] 测试所有 14 个 Skills 的完整流程
2. [ ] 运行深度评估验证质量
3. [ ] 清理模板污染
4. [ ] 补充缺失的设计模式
5. [ ] 验证 Skills 在 openclaw 中的运行
