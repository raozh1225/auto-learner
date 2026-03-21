# Auto-Learner 测试系统使用指南

## 概述

Auto-Learner 提供两套测试系统，用于验证 Skills 的实用性和生成质量。

---

## 测试系统 v1: 通用能力测试

**文件**: `scripts/universal_tester.py`

### 功能
- 测试 Skills 对不同复杂度项目的覆盖能力
- 评估 Skills 的模板、实践、工作流完整性
- 识别薄弱环节

### 使用方式

```bash
# 进入 auto-learner 目录
cd auto-learner

# 运行指定测试用例
python scripts/universal_tester.py --case simple-1

# 运行所有简单用例
python scripts/universal_tester.py --case simple

# 运行所有用例
python scripts/universal_tester.py --all

# 使用真实 LLM 生成（默认使用模拟）
python scripts/universal_tester.py --case complex-1 --real
```

### 测试用例

| 用例ID | 名称 | 复杂度 | 阶段数 |
|--------|------|--------|--------|
| simple-1 | 用户登录注册 | 简单 | 3 |
| simple-2 | 待办事项应用 | 简单 | 4 |
| medium-1 | 博客系统 | 中等 | 9 |
| complex-1 | 免费影视网站 | 复杂 | 13 |

### 评估维度

每个阶段评估以下指标：
- **模板支撑** (20分): Skill 中的模板数量
- **最佳实践** (20分): Skill 中的实践数量
- **检查清单** (20分): Skill 中的检查项数量
- **工作流** (20分): 是否有完整工作流
- **知识深度** (20分): 学习的主题数量

---

## 测试系统 v2: 实际产出测试

**文件**: `scripts/real_e2e_tester.py`

### 功能
- 生成实际的产出物文件（PRD、API文档、代码等）
- 保存到 `output/artifacts/{test_id}/` 目录
- 评估产出物的质量和完整性

### 使用方式

```bash
cd auto-learner

# 快速测试（模拟生成，立即完成）
python scripts/real_e2e_tester.py --mock --case simple

# 使用真实 LLM 生成
python scripts/real_e2e_tester.py --real --timeout 300 --case simple

# 测试复杂项目
python scripts/real_e2e_tester.py --mock --case complex
```

### 参数说明

| 参数 | 说明 |
|------|------|
| `--mock` | 使用模拟生成（默认，快速） |
| `--real` | 使用真实 LLM 生成 |
| `--timeout` | LLM 超时时间（秒），默认120 |
| `--case` | 测试用例: simple / medium / complex |

### 产出物结构

```
output/artifacts/{test_id}/
├── prd.md                  # 产品需求文档
├── api_spec.yaml           # OpenAPI 规格文档
├── database_schema.sql      # 数据库表结构
├── backend/
│   └── main.py            # FastAPI 后端代码
├── frontend/
│   └── App.tsx            # React 前端代码
└── docker-compose.yaml    # Docker 部署配置
```

---

## 测试报告

测试完成后会生成报告：

| 文件 | 说明 |
|------|------|
| `output/test_report_*.json` | 通用测试报告 |
| `output/real_e2e_*.json` | 实际产出测试报告 |
| `output/artifacts/{test_id}/` | 生成的代码文件 |

---

## 评分标准

| 得分 | 等级 | 说明 |
|------|------|------|
| 80-100 | 优秀 | 完全满足需求 |
| 60-79 | 良好 | 基本满足，有小问题 |
| 40-59 | 一般 | 部分满足，需要改进 |
| 0-39 | 不足 | 严重不足 |

---

## 快速开始

### 1. 快速验证 Skills 能力

```bash
cd auto-learner
python scripts/universal_tester.py --case complex-1
```

### 2. 生成实际产出物

```bash
cd auto-learner
python scripts/real_e2e_tester.py --mock --case medium
```

### 3. 查看生成的代码

```bash
ls output/artifacts/{latest_test_id}/
```

---

## 注意事项

1. **LLM 超时**: 本地 LLM 响应较慢，建议使用 `--mock` 模式快速测试
2. **真实生成**: 使用 `--real` 时请设置较长的超时时间
3. **评估局限**: 当前评估基于内容完整性，不是代码可运行性
4. **持续改进**: 根据测试结果补充 Skills 中的薄弱环节

---

## 改进建议流程

1. 运行测试：`python scripts/real_e2e_tester.py --mock --case complex`
2. 查看报告：检查 `average_score` 和薄弱环节
3. 分析问题：查看哪些阶段得分低于 70
4. 补充知识：对低分阶段执行 `python scripts/auto_learn.py`
5. 重新测试：验证改进效果

---

## 示例输出

### 通用测试输出

```
============================================================
Auto-Learner 通用测试系统 v2.0
============================================================

测试用例: 免费影视网站
复杂度: 复杂
预期耗时: 2-3月
============================================================

[1/13] 产品规划
   ✅ 100/100 (PASS)
   
[2/13] 需求分析
   ✅ 100/100 (PASS)
   ...

测试总结
阶段总数: 13
通过: 11 个
平均得分: 91.6/100
判定: ✅ PASS
```

### 实际产出测试输出

```
============================================================
实际产出测试: 用户登录注册
============================================================

[1/6] PRD 文档...
   ✅ 已保存: prd.md

[2/6] API 规格...
   ✅ 已保存: api_spec.yaml
   ...

测试结果
  ✅ prd: 76/100
  ✅ api: 86/100
  ✅ database: 72/100
  ✅ backend: 86/100
  ✅ frontend: 72/100
  ✅ deployment: 86/100

平均得分: 79.7/100
判定: ✅ PASS

📁 产出物: output/artifacts/20260320_114545/
```
