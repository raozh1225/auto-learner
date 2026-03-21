# Auto-Learner Skill 深度分析报告

**生成时间**: 2026-03-18  
**版本**: v3.0

---

## 一、项目概述

### 1.1 目标
DevPal 自动学习技术知识 → 归纳结构化知识图谱 → 生成专业 Skill，形成完整闭环。

### 1.2 架构
```
┌─────────────────────────────────────────────────────────────┐
│                     Auto-Learner v3.0                     │
├─────────────────────────────────────────────────────────────┤
│   ┌──────────┐    ┌──────────┐    ┌──────────┐            │
│   │  学习    │ -> │  编译    │ -> │  生成    │            │
│   │  Learn  │    │  Compile │    │  Generate│            │
│   └────┬─────┘    └────┬─────┘    └────┬─────┘            │
│        │               │               │                   │
│        v               v               v                   │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐            │
│   │ 学习报告 │    │ 知识图谱 │    │  新 Skill │            │
│   │ *.md     │    │ *.json   │    │  /        │            │
│   └──────────┘    └──────────┘    └──────────┘            │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、文件结构

```
auto-learner/
├── SKILL.md                          # 技能定义文档
├── scripts/
│   ├── main.py                       # 统一入口
│   ├── auto_learn.py                 # 学习模块
│   ├── knowledge_compiler.py         # 知识编译（解析报告）
│   ├── knowledge_extractor.py        # 知识提取（LLM集成）
│   ├── skill_generator.py            # Skill 生成
│   ├── skill_updater.py              # Skill 更新
│   ├── search_executor.py            # 搜索执行器
│   ├── deep_learning.py              # 深度学习模块
│   ├── mass_learning.py              # 大规模学习模块
│   └── auto_pipeline.py               # 自动化流程（新增）
├── references/
│   ├── topics.json                   # 学习主题配置
│   ├── knowledge_base.json           # 学习历史
│   ├── knowledge_graph.json           # 知识图谱
│   └── quality_config.json            # 质量配置
└── output/
    ├── learn_report_*.md             # 学习报告
    ├── daily_*/                      # 每日学习结果
    └── knowledge_summary.md           # 知识摘要
```

---

## 三、核心模块分析

### 3.1 学习模块 (auto_learn.py)

**功能**: 执行搜索，生成学习报告

**工作流**:
1. 加载配置和知识库
2. 选择学习主题（跳过近期已学）
3. 执行搜索获取资料
4. 生成学习报告
5. 更新目标 Skill
6. 记录到知识库

**关键配置**:
```python
SEARXNG_URL = "http://localhost:18452"
```

### 3.2 知识编译模块 (knowledge_compiler.py)

**功能**: 将散乱报告归类到知识图谱

**问题**: 
- 原来只查找 `output/learn_report_*.md`
- 忽略了 `output/daily_*/` 子目录

**已修复**: 现在会扫描所有子目录

### 3.3 LLM 知识提取模块 (auto_pipeline.py)

**功能**: 使用 LLM 从搜索结果中自动提取知识要点

**配置**:
```python
LOCAL_LLM_CONFIG = {
    "base_url": "http://192.168.3.222:1234/v1",
    "api_key": "sk-lm-C8HybjBW:3YmQgI6dRFk4rnydw9f4",
    "model": "qwen3.5-35b-a3b",
    "timeout": 300,
    "max_tokens": 800
}
```

**处理流程**:
1. 读取每日报告 JSON
2. 提取前 2-3 个高质量搜索结果
3. 构建 prompt 发送给 LLM
4. 解析返回的 JSON
5. 合并到知识图谱

**关键挑战与解决方案**:
| 问题 | 解决方案 |
|------|---------|
| LLM 返回思考过程 | 正则提取 JSON 块 |
| 编码问题 | 尝试 UTF-8 修复 |
| 嵌套 JSON | 匹配所有 {...} 块 |

### 3.4 大规模学习模块 (mass_learning.py)

**功能**: 每日学习 100+ 篇文章

**工作流**:
1. 初始搜索 5 个基础查询
2. 提取关键词
3. 生成海量查询 (50 个)
4. 批量搜索 (并发 4)
5. 合并去重
6. 深度扩展 (可选)
7. 保存报告

**修复的问题**:
- 添加 `SEARXNG_URL` 环境变量
- 添加并发异常处理
- 降低并发数 (8 → 4)

---

## 四、知识图谱结构

### 4.1 当前状态

```json
{
  "schema_version": "1.0",
  "domain": "产品开发全流程",
  "categories": {
    "req-analysis": {...},
    "product-planning": {...}
  },
  "entities": {
    "templates": 14,
    "patterns": 9,
    "checklists": 3,
    "glossary": 3
  },
  "skills": []
}
```

### 4.2 已提取的知识

**模板**:
- 需求描述清晰，无歧义
- 每个需求有明确的验收标准
- Azure多租户解决方案架构
- 年度产品路线图模板
- 功能优先级评估模板
- 跨部门协作路线图模板

**设计模式**:
- 产品生命周期管理
- 迭代开发模式
- 年度规划与迭代结合模式
- 主题驱动开发模式
- 跨职能团队协同规划模式

**检查清单**:
- 规划前需求验证清单
- 路线图发布前沟通检查项
- 周期复盘评估清单

---

## 五、问题与修复记录

### 5.1 已解决的问题

| 序号 | 问题 | 原因 | 解决方案 |
|------|------|------|---------|
| 1 | mass_learning 搜索返回 0 条 | 缺少 SEARXNG_URL | 添加环境变量设置 |
| 2 | 批量搜索时崩溃 | 并发异常未捕获 | 添加 try-except |
| 3 | 并发过高导致超时 | max_workers=8 太高 | 降到 4 |
| 4 | 知识编译忽略子目录 | glob 只扫根目录 | 递归扫描 daily_*/ |
| 5 | LLM 提取失败 | JSON 解析问题 | 正则提取+编码修复 |
| 6 | LLM 超时 | timeout 太短 | 增加到 300s |

### 5.2 待优化

- [ ] 使用 glm-4.7-flash 替代 qwen (更快)
- [ ] 添加进度条显示
- [ ] 支持断点续传
- [ ] 添加单元测试

---

## 六、使用方式

### 6.1 命令行

```bash
# 完整流程
python auto-learner/scripts/main.py full

# 仅学习
python auto-learner/scripts/main.py learn

# 自动化流程（LLM提取）
python auto-learner/scripts/main.py auto

# 大规模学习
python auto-learner/scripts/mass_learning.py -t "产品规划" -w 3
```

### 6.2 工作流

```
用户输入主题
    ↓
mass_learning.py 搜索100+文章
    ↓
auto_pipeline.py LLM提取知识
    ↓
knowledge_compiler.py 编译到图谱
    ↓
skill_generator.py 生成Skill
```

---

## 七、配置文件说明

### 7.1 topics.json

定义 18 个学习主题，覆盖产品研发全流程。

### 7.2 quality_config.json

- 来源权威性规则
- 提取关键词配置
- LLM 配置

### 7.3 knowledge_graph.json

结构化知识图谱，包含：
- 分类 (categories)
- 实体 (entities): 模板、模式、检查清单、术语表
- Skills

---

## 八、总结

Auto-Learner v3.0 已实现:
- ✅ 自动化搜索学习
- ✅ LLM 知识提取
- ✅ 知识图谱构建
- ✅ Skill 自动生成

核心价值:
1. 减少人工整理知识的工作量
2. 通过 LLM 自动提取结构化知识
3. 支持大规模批量学习

建议后续:
1. 完善测试覆盖
2. 添加更多主题
3. 优化 LLM 调用效率
