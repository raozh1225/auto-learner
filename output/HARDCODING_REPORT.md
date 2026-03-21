# Auto-Learner 硬编码检查报告

**检查时间:** 2026-03-20
**检查范围:** scripts/*.py
**状态:** ✅ 已修复

---

## 一、修复状态

| 问题类型 | 状态 | 修复文件 |
|----------|------|----------|
| API Key 硬编码 | ✅ 已修复 | config.py, knowledge_extractor.py |
| IP 地址硬编码 | ✅ 已修复 | config.py |
| 用户路径硬编码 | ✅ 已修复 | config.py |
| 年份硬编码 | ✅ 已修复 | search_manager.py, mass_learning.py, deep_learning.py |
| 模型名硬编码 | ✅ 已修复 | config.py, knowledge_extractor.py |
| 分类名管理 | ✅ 已修复 | config.py (新增 CATEGORIES) |

---

## 二、修复详情

### 2.1 config.py

**新增配置:**
```python
# 统一路径配置
WORKSPACE = os.environ.get("WORKSPACE", os.path.dirname(SKILL_DIR))

# LLM 配置 - API Key 必须从环境变量
LLM = {
    "base_url": os.environ.get("LLM_BASE_URL", "http://localhost:1234/v1"),
    "api_key": os.environ.get("LLM_API_KEY"),  # 必须设置环境变量
    "model": os.environ.get("LLM_MODEL", "qwen3.5-35b-a3b"),
    ...
}

# 统一分类管理
CATEGORIES = ['req-analysis', 'product-planning', ...]
SKILL_ROLES = {...}

# 质量阈值配置
QUALITY_THRESHOLDS = {...}

# 当前年份
CURRENT_YEAR = datetime.now().year
```

### 2.2 knowledge_extractor.py

**移除硬编码，使用统一配置:**
```python
def get_llm_config():
    """从环境变量或配置获取 LLM 配置"""
    try:
        from config import LLM
        return {...}
    except ImportError:
        return {...}
```

### 2.3 搜索查询年份移除

**移除年份以获得更广泛的结果:**
```python
# 修改前
f"{topic} best practices 2024"

# 修改后
f"{topic} best practices"
```

---

## 三、环境变量清单

使用前需要设置以下环境变量:

| 变量名 | 必需 | 默认值 | 说明 |
|--------|------|--------|------|
| `LLM_API_KEY` | ✅ | - | LLM API Key |
| `LLM_BASE_URL` | ❌ | http://localhost:1234/v1 | LLM 服务地址 |
| `LLM_MODEL` | ❌ | qwen3.5-35b-a3b | 模型名称 |
| `WORKSPACE` | ❌ | 自动计算 | 工作目录 |
| `SEARXNG_URL` | ❌ | http://localhost:18452 | 搜索引擎地址 |

---

## 四、后续建议

### 4.1 添加 CI/CD 检查

建议添加预提交钩子检查硬编码:

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.18.0
    hooks:
      - id: gitleaks
```

### 4.2 创建 .env.example

```bash
# .env.example
LLM_API_KEY=your-api-key-here
LLM_BASE_URL=http://localhost:1234/v1
LLM_MODEL=qwen3.5-35b-a3b
SEARXNG_URL=http://localhost:18452
```

---

*报告状态: ✅ 已完成修复*
