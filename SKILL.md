# Auto-Learner：自学习技能系统 v3.0

## 概述
DevPal 自动学习技术知识 → 归纳结构化知识图谱 → 生成专业 Skill，形成完整闭环。

## 核心架构

```
┌─────────────────────────────────────────────────────────────┐
│                     Auto-Learner v3.0                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐            │
│   │  学习    │ -> │  编译    │ -> │  生成    │            │
│   │  Search  │    │  Compile │    │  Generate│            │
│   └────┬─────┘    └────┬─────┘    └────┬─────┘            │
│        │               │               │                   │
│        v               v               v                   │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐            │
│   │ 学习报告 │    │ 知识图谱 │    │  新 Skill │            │
│   │ *.md     │    │ *.json   │    │  /        │            │
│   └──────────┘    └──────────┘    └──────────┘            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## 完整工作流

### 阶段 1: 学习 (Learn)
- 使用 SearXNG 搜索资料
- 生成学习报告
- DevPal 补充核心知识点

### 阶段 2: 编译 (Compile)
- 将散乱报告归类到知识图谱
- 提取模板、检查清单、设计模式
- 生成知识摘要

### 阶段 3: 生成 (Generate)
- 基于知识图谱自动生成 Skill
- 包含完整的工作流、模板库、检查清单

## 文件结构

```
auto-learner/
├── SKILL.md
├── scripts/
│   ├── main.py                  # 统一入口
│   ├── auto_learn.py            # 学习模块
│   ├── knowledge_compiler.py    # 知识编译
│   ├── skill_generator.py       # Skill 生成
│   ├── search_executor.py       # 搜索执行
│   └── skill_updater.py         # Skill 更新
├── references/
│   ├── topics.json              # 学习主题
│   ├── knowledge_base.json      # 学习历史
│   └── knowledge_graph.json     # 知识图谱
└── output/
    ├── learn_report_*.md        # 学习报告
    ├── knowledge_summary.md      # 知识摘要
    └── requirements-designer/    # 生成的 Skill
        ├── SKILL.md
        ├── config.json
        ├── _meta.json
        └── references/
            └── knowledge.json
```

## 使用方法

### 方式一：完整流程（推荐）
```bash
python auto-learner/scripts/main.py full
```

执行顺序：学习 → 编译 → 生成

### 方式二：分步执行
```bash
# 1. 学习
python auto-learner/scripts/main.py learn

# 2. 补充知识后，编译
python auto-learner/scripts/main.py compile

# 3. 生成 Skill
python auto-learner/scripts/main.py generate
```

### 方式三：单独模块
```bash
# 只搜索
python auto-learner/scripts/auto_learn.py

# 只编译
python auto-learner/scripts/knowledge_compiler.py --all

# 只生成
python auto-learner/scripts/skill_generator.py
```

## 知识图谱结构

### knowledge_graph.json
```json
{
  "categories": {
    "req-analysis": {
      "name": "需求分析方法论",
      "topics": [...],
      "learnings": [...]
    }
  },
  "entities": {
    "templates": [...],    // 可复用模板
    "patterns": [...],      // 设计模式
    "checklists": [...],   // 检查清单
    "glossary": [...]      // 术语表
  },
  "skills": []
}
```

## 生成的 Skill 示例

### requirements-designer
- 基于需求分析知识图谱
- 包含 10+ 模板
- 包含 15+ 检查清单
- 可直接使用的工作流

## 配置

### 添加新学习主题
编辑 `references/topics.json`，添加：
```json
{
  "id": "new-topic-01",
  "name": "新主题",
  "keywords": ["keyword1", "keyword2"],
  "priority": "high",
  "depth": "advanced",
  "target_skill": "existing-skill"
}
```

### 知识图谱领域
当前支持：
- `requirement-analysis` - 需求分析
- 其他领域开发中...

## 依赖
- SearXNG skill
- Python 3.11+
- httpx, rich
