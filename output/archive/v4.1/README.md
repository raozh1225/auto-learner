# Auto-Learner 项目报告存档清单

**存档时间:** 2026-03-20 15:00
**存档版本:** v4.1

---

## 存档文件清单

### 1. 评估报告

| 文件 | 大小 | 说明 |
|------|------|------|
| `DEEP_ANALYSIS_REPORT_v4.1.md` | 5.4KB | 深度评估报告 v4.1 (同步后) |
| `FULL_ANALYSIS_REPORT_v4.md` | 12.9KB | 完整评估报告 v4.0 |

### 2. 优化方案

| 文件 | 大小 | 说明 |
|------|------|------|
| `proposals/OPTIMIZATION_v4.1.md` | 9.5KB | v4.1 新优化方案 |
| `proposals/OPTIMIZATION_v4.0.md` | 8.2KB | v4.0 旧优化方案 |

### 3. JSON 数据

| 文件 | 说明 |
|------|------|
| `DEEP_ANALYSIS_v4.1_*.json` | v4.1 分析原始数据 |

---

## 版本说明

### v4.0 报告
- **时间:** 2026-03-20 (早期)
- **状态:** 基于未同步数据
- **问题:** 未发现 300 个空主题问题

### v4.1 报告
- **时间:** 2026-03-20 15:00
- **状态:** 基于同步后数据
- **发现:** 300 个空主题，内容填充率仅 53.1%

---

## 关联文件

### 同步脚本
- `scripts/sync_topics.py` - topics.json 同步到 knowledge_graph.json

### 分析脚本
- `scripts/deep_analysis_v2.py` - 深度分析 v4.1

### 备份文件
- `references/backups/knowledge_graph_sync_*.json` - 同步前备份

---

*本清单用于记录存档文件，便于后续追溯*
