# Auto-Learner 使用文档

## 简介

Auto-Learner 是 DevPal 的自动学习系统，能够：
1. 自动搜索和学习技术文档
2. 使用 LLM 提取结构化知识
3. 构建知识图谱
4. 自动生成专业 Skill

## 架构

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  搜索学习   │ -> │ LLM知识提取 │ -> │  生成Skill │
│  (SearXNG) │    │  (LLM)     │    │  (Skill)   │
└─────────────┘    └─────────────┘    └─────────────┘
       │                  │                  │
       v                  v                  v
  daily_*.json      knowledge_graph     /skills/
                   .json (知识图谱)
```

## 快速开始

### 完整流程
```bash
python auto-learner/scripts/auto_pipeline.py
```

### 查看帮助
```bash
python auto-learner/scripts/auto_pipeline.py --help
```

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--force` | 强制更新已有主题 | false |
| `-w, --workers` | 并行工作线程数 | 2 |
| `--no-clean` | 跳过空报告清理 | false |
| `--no-cache` | 跳过缓存，强制重新提取 | false |
| `--clear-cache` | 清空缓存后退出 | false |
| `--summary` | 仅生成知识摘要 | false |

### 使用示例

```bash
# 基本运行
python auto-learner/scripts/auto_pipeline.py

# 强制更新所有主题（重新提取知识）
python auto-learner/scripts/auto_pipeline.py --force

# 使用 4 个线程加速
python auto-learner/scripts/auto_pipeline.py -w 4

# 跳过缓存，重新提取
python auto-learner/scripts/auto_pipeline.py --no-cache

# 组合使用
python auto-learner/scripts/auto_pipeline.py --force -w 4

# 仅生成摘要（不重新提取）
python auto-learner/scripts/auto_pipeline.py --summary

# 清空缓存
python auto-learner/scripts/auto_pipeline.py --clear-cache
```

## 配置

编辑 `auto-learner/scripts/config.py`：

```python
# LLM 配置
LLM = {
    "model": "qwen3.5-35b-a3b",      # 模型名称
    "base_url": "http://192.168.3.222:1234/v1",  # LLM API 地址
    "timeout": 600,                   # 超时时间（秒）
    "max_tokens": 2000,               # 最大 token 数
}

# 学习配置
LEARNING = {
    "output_dir": "./output",        # 输出目录
    "max_results": 20,               # 搜索结果数
    "cache_enabled": True,           # 启用缓存
    "cache_dir": "./output/_cache", # 缓存目录
    "cache_days": 7,                 # 缓存有效期（天）
}
```

## 工作流程

### 1. 搜索学习
- 使用 SearXNG 搜索主题相关文档
- 生成 `daily_*.json` 报告文件

### 2. LLM 知识提取
- 过滤低质量报告（结果 < 10 条）
- 使用 LLM 提取核心概念、最佳实践、模板等
- 支持 JSON Schema 模式（qwen3.5-35b-a3b）
- 结果缓存 7 天

### 3. 知识图谱构建
- 按类别组织知识（产品规划、需求分析、技术架构等）
- 自动去重
- 生成 `knowledge_graph.json`

### 4. Skill 生成
- 基于知识图谱生成 Skill
- 包含工作流、模板库、检查清单

## 输出文件

```
output/
├── daily_20260318/           # 每日学习报告
│   ├── topic_20260318.json
│   └── ...
├── knowledge_graph.json     # 知识图谱
├── knowledge_summary.md     # 知识摘要
└── _cache/                  # 缓存目录
    └── *.json
```

## 知识图谱结构

```json
{
  "categories": {
    "product-planning": {
      "name": "产品规划",
      "topics": [
        {
          "id": "product-planning",
          "name": "产品规划与立项",
          "keywords": ["roadmap", "MVP"],
          "learnings": [...]
        }
      ]
    }
  },
  "entities": {
    "templates": [...],
    "patterns": [...],
    "checklists": [...]
  }
}
```

## 故障排除

### 搜索返回 0 结果
- 检查 `SEARXNG_URL` 环境变量
- 确认 SearXNG 服务正常运行

### LLM 调用失败
- 检查 LLM 服务是否运行
- 确认 `base_url` 配置正确
- 检查模型是否支持 JSON Schema

### 缓存问题
- 使用 `--clear-cache` 清空缓存
- 使用 `--no-cache` 跳过缓存

### Force 参数不生效
- 确保使用 `--force` 参数
- 检查知识图谱中的主题 ID

## 依赖

- Python 3.11+
- SearXNG（搜索服务）
- LLM 服务（支持 OpenAI API 兼容）
- 依赖包：`httpx`, `rich`

## 相关文件

- `scripts/auto_pipeline.py` - 主流程
- `scripts/llm_client.py` - LLM 客户端
- `scripts/knowledge_graph.py` - 知识图谱
- `scripts/mass_learning.py` - 搜索学习
- `scripts/config.py` - 配置文件
