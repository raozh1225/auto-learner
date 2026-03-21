# Auto-Learner 知识库维护方案 v1.0

**版本:** 1.0  
**日期:** 2026-03-20  
**状态:** 待实施

---

## 一、问题分析

### 1.1 当前痛点

```
┌─────────────────────────────────────────────────────────────┐
│ 知识库增长问题                                              │
├─────────────────────────────────────────────────────────────┤
│ 1. 重复累积                                                 │
│    - 同一概念在多个主题重复出现                              │
│    - practices 内容相似度高                                  │
│    - 模板重复定义                                            │
│                                                              │
│ 2. 知识膨胀                                                 │
│    - 单主题内容无限增长                                      │
│    - 存储空间持续增加                                        │
│    - 检索性能下降                                            │
│                                                              │
│ 3. 知识过时                                                 │
│    - 旧版本的最佳实践不再适用                                │
│    - 技术栈更新导致知识失效                                  │
│    - 行业标准变化                                            │
│                                                              │
│ 4. 质量参差                                                 │
│    - 早期学习内容质量较低                                    │
│    - 不同来源质量差异大                                      │
│    - 人工审核成本高                                          │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 量化指标

| 指标 | 当前值 | 警戒值 | 处理策略 |
|------|--------|--------|----------|
| 单主题 concepts 上限 | 无 | 50 | 截断+去重 |
| 单主题 practices 上限 | 无 | 30 | 截断+去重 |
| 单主题 templates 上限 | 无 | 20 | 截断+去重 |
| 概念重复率 | ? | >20% | 去重 |
| 知识库大小 | ? | >100MB | 归档 |
| 平均质量分数 | ? | <0.5 | 重学 |

---

## 二、知识生命周期

```
┌────────────────────────────────────────────────────────────────────┐
│                        知识生命周期                                    │
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│   ┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐    │
│   │  新知识  │ ──▶ │  活跃   │ ──▶ │  沉淀   │ ──▶ │  归档   │    │
│   │  新增   │     │  使用中  │     │  少用   │     │  封存   │    │
│   └─────────┘     └─────────┘     └─────────┘     └─────────┘    │
│        │               │               │               │        │
│   learn_count=1    learn_count>3    90天无访问    >180天无访问    │
│   quality=0        quality>0.6     quality>0.6     任何状态      │
│                                                                    │
│   阶段时长:        阶段时长:         阶段时长:         阶段时长:    │
│   0-3次学习        4-10次学习        11-20次学习       >20次学习    │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

### 2.1 阶段定义

| 阶段 | 标识 | 条件 | 处理策略 |
|------|------|------|----------|
| 新知识 | `new` | learn_count = 1 | 正常存储，不去重 |
| 活跃 | `active` | 2 ≤ learn_count ≤ 10 | 启用去重，限制数量 |
| 沉淀 | `stable` | 11 ≤ learn_count ≤ 20 | 合并同义项，提取共性 |
| 归档 | `archived` | > 20 | 移至归档区，可查询 |

---

## 三、维护策略

### 3.1 去重机制

#### 3.1.1 精确去重

```python
class KnowledgeDedup:
    """精确去重器"""
    
    def deduplicate(self, new_items: List[str], existing: List[str]) -> List[str]:
        """
        精确匹配去重
        - 完全相同的字符串
        - 大小写不敏感的匹配
        """
        seen = set()
        result = []
        
        for item in existing + new_items:
            normalized = item.lower().strip()
            if normalized not in seen:
                seen.add(normalized)
                result.append(item)
        
        return result
```

#### 3.1.2 语义去重

```python
class SemanticDedup:
    """语义去重器"""
    
    SIMILARITY_THRESHOLD = 0.85  # 相似度阈值
    
    def is_similar(self, s1: str, s2: str) -> bool:
        """判断两个字符串是否语义相似"""
        # 方法1: 编辑距离
        levenshtein_ratio = 1 - levenshtein_distance(s1, s2) / max(len(s1), len(s2))
        if levenshtein_ratio > self.SIMILARITY_THRESHOLD:
            return True
        
        # 方法2: 关键词重叠
        keywords1 = set(jieba.cut(s1))
        keywords2 = set(jieba.cut(s2))
        if keywords1 and keywords2:
            overlap = len(keywords1 & keywords2) / len(keywords1 | keywords2)
            if overlap > 0.7:
                return True
        
        return False
    
    def deduplicate_semantic(self, items: List[str]) -> List[str]:
        """语义去重"""
        result = []
        for item in items:
            is_dup = False
            for existing in result:
                if self.is_similar(item, existing):
                    is_dup = True
                    break
            if not is_dup:
                result.append(item)
        return result
```

#### 3.1.3 主题内去重规则

| 字段 | 软上限 | 硬上限 | 去重策略 |
|------|--------|--------|----------|
| concepts | 30 | 50 | 语义去重 + 质量排序 |
| practices | 20 | 30 | 语义去重 + 时效排序 |
| templates | 10 | 20 | 精确去重 |
| patterns | 5 | 10 | 精确去重 |

### 3.2 质量分级

```python
class KnowledgeQuality:
    """知识质量分级"""
    
    QUALITY_LEVELS = {
        "excellent": {
            "min_score": 0.8,
            "max_count": None,  # 不限制
            "retention": "permanent"
        },
        "good": {
            "min_score": 0.6,
            "max_count": 100,  # 全库上限
            "retention": "standard"
        },
        "acceptable": {
            "min_score": 0.4,
            "max_count": 50,
            "retention": "standard"
        },
        "low": {
            "min_score": 0.2,
            "max_count": 20,
            "retention": "temporary"
        },
        "poor": {
            "min_score": 0.0,
            "max_count": 0,
            "retention": "archive"
        }
    }
    
    @staticmethod
    def calculate_score(item: dict, sources: List[dict]) -> float:
        """计算单条知识的质量分数"""
        score = 0.0
        
        # 来源权威性 (40%)
        for src in sources:
            score += src.get("quality", 0.5) * 0.4
        
        # 内容完整性 (30%)
        if len(item.get("description", "")) > 100:
            score += 0.3
        
        # 时效性 (20%)
        age_days = (datetime.now() - item.get("updated_at")).days
        if age_days < 30:
            score += 0.2
        elif age_days < 90:
            score += 0.1
        
        # 引用次数 (10%)
        if item.get("ref_count", 0) > 10:
            score += 0.1
        
        return min(score, 1.0)
```

### 3.3 归档策略

```python
class KnowledgeArchiver:
    """知识归档器"""
    
    ARCHIVE_RULES = {
        # 按访问频率归档
        "cold": {
            "condition": "access_count == 0 and days_since_update > 180",
            "action": "move_to_archive"
        },
        # 按学习次数归档
        "mature": {
            "condition": "learn_count > 20 and quality > 0.6",
            "action": "compress_and_archive"
        },
        # 按质量归档
        "poor": {
            "condition": "quality < 0.2 and learn_count >= 3",
            "action": "archive_low_quality"
        }
    }
    
    def should_archive(self, topic_id: str, stats: dict) -> tuple[bool, str]:
        """判断是否应该归档"""
        for rule_name, rule in self.ARCHIVE_RULES.items():
            if self._evaluate_condition(rule["condition"], stats):
                return True, rule["action"]
        return False, None
    
    def archive(self, topic_id: str, archive_type: str):
        """执行归档"""
        archive_dir = os.path.join(ARCHIVE_BASE, archive_type)
        
        # 移动数据到归档目录
        topic_data = self.graph.get_topic(topic_id)
        self.archive_store.save(topic_id, topic_data)
        self.graph.remove_topic(topic_id)
```

### 3.4 容量管理

```python
class CapacityManager:
    """容量管理器"""
    
    CAPACITY_LIMITS = {
        "total_size_mb": 500,           # 总大小限制
        "topics_per_category": 200,       # 每分类主题数
        "concepts_per_topic": 50,        # 每主题概念数
        "practices_per_topic": 30,       # 每主题实践数
        "templates_total": 5000,         # 全库模板总数
        "patterns_total": 1000,          # 全库模式总数
    }
    
    def check_capacity(self, category: str) -> dict:
        """检查容量状态"""
        status = {
            "category": category,
            "within_limits": True,
            "warnings": [],
            "actions": []
        }
        
        # 检查分类主题数
        topic_count = self.graph.count_topics(category)
        limit = self.CAPACITY_LIMITS["topics_per_category"]
        if topic_count >= limit:
            status["within_limits"] = False
            status["warnings"].append(f"分类 {category} 主题数已达上限 {limit}")
            status["actions"].append("disable_new_topics")
        
        # 检查总大小
        total_size = self.get_total_size_mb()
        if total_size > self.CAPACITY_LIMITS["total_size_mb"]:
            status["warnings"].append(f"知识库大小 {total_size}MB 超过限制")
            status["actions"].append("trigger_archive_cleanup")
        
        return status
```

---

## 四、自动化维护脚本

### 4.1 主维护脚本

```python
#!/usr/bin/env python3
"""
knowledge_maintenance.py - 知识库自动维护脚本
定时任务: 每日 03:00 执行
"""

import os
import sys
import argparse
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import GRAPH_FILE, ARCHIVE_DIR
from scripts.knowledge_dedup import KnowledgeDedup, SemanticDedup
from scripts.knowledge_quality import KnowledgeQuality
from scripts.knowledge_archiver import KnowledgeArchiver
from scripts.capacity_manager import CapacityManager


class KnowledgeMaintenance:
    """知识库维护主类"""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.dedup = KnowledgeDedup()
        self.semantic_dedup = SemanticDedup()
        self.quality = KnowledgeQuality()
        self.archiver = KnowledgeArchiver(ARCHIVE_DIR)
        self.capacity = CapacityManager()
        
        # 加载知识库
        self.graph = self._load_graph()
    
    def run_full_maintenance(self, options: dict = None) -> dict:
        """执行完整维护"""
        options = options or {}
        results = {
            "started_at": datetime.now().isoformat(),
            "steps": {},
            "summary": {}
        }
        
        # 1. 去重
        if options.get("dedup", True):
            results["steps"]["dedup"] = self._run_dedup()
        
        # 2. 质量评估
        if options.get("quality_check", True):
            results["steps"]["quality"] = self._run_quality_check()
        
        # 3. 归档检查
        if options.get("archive", True):
            results["steps"]["archive"] = self._run_archive()
        
        # 4. 容量检查
        if options.get("capacity_check", True):
            results["steps"]["capacity"] = self._run_capacity_check()
        
        # 5. 保存结果
        results["completed_at"] = datetime.now().isoformat()
        self._save_results(results)
        
        return results
    
    def _run_dedup(self) -> dict:
        """执行去重"""
        stats = {
            "concepts_removed": 0,
            "practices_removed": 0,
            "templates_removed": 0,
            "topics_processed": 0
        }
        
        for category in self.graph.categories:
            for topic in category.topics:
                # 语义去重
                original_concepts = len(topic.concepts)
                topic.concepts = self.semantic_dedup.deduplicate_semantic(
                    topic.concepts[:50]  # 只处理前50个
                )
                stats["concepts_removed"] += original_concepts - len(topic.concepts)
                
                original_practices = len(topic.practices)
                topic.practices = self.semantic_dedup.deduplicate_semantic(
                    topic.practices[:30]
                )
                stats["practices_removed"] += original_practices - len(topic.practices)
                
                stats["topics_processed"] += 1
        
        return stats
    
    def _run_quality_check(self) -> dict:
        """执行质量检查"""
        stats = {
            "total_evaluated": 0,
            "excellent": 0,
            "good": 0,
            "acceptable": 0,
            "low": 0,
            "poor": 0,
            "relearn_suggested": []
        }
        
        for category in self.graph.categories:
            for topic in category.topics:
                stats["total_evaluated"] += 1
                
                avg_quality = topic.get("avg_quality_score", 0)
                level = self.quality.get_level(avg_quality)
                stats[level] += 1
                
                if level == "poor":
                    stats["relearn_suggested"].append({
                        "topic_id": topic.id,
                        "quality": avg_quality,
                        "reason": "quality_too_low"
                    })
        
        return stats
    
    def _run_archive(self) -> dict:
        """执行归档"""
        stats = {
            "archived": [],
            "restored": [],
            "deleted": []
        }
        
        # 检查需要归档的主题
        for category in self.graph.categories:
            for topic in category.topics:
                should_archive, action = self.archiver.should_archive(
                    topic.id,
                    {
                        "learn_count": topic.learn_count,
                        "quality": topic.avg_quality_score,
                        "days_since_update": (datetime.now() - topic.last_learned).days if topic.last_learned else 999
                    }
                )
                
                if should_archive:
                    self.archiver.archive(topic.id, action)
                    stats["archived"].append(topic.id)
        
        return stats
    
    def _run_capacity_check(self) -> dict:
        """执行容量检查"""
        all_warnings = []
        
        for category in self.graph.categories:
            status = self.capacity.check_capacity(category.id)
            if status["warnings"]:
                all_warnings.extend(status["warnings"])
        
        return {
            "warnings": all_warnings,
            "total_size_mb": self.capacity.get_total_size_mb()
        }
    
    def _load_graph(self):
        """加载知识库"""
        with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _save_results(self, results: dict):
        """保存维护结果"""
        result_file = os.path.join(
            ARCHIVE_DIR,
            "maintenance",
            f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        os.makedirs(os.path.dirname(result_file), exist_ok=True)
        
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description="知识库维护")
    parser.add_argument("--dedup", action="store_true", default=True, help="执行去重")
    parser.add_argument("--quality", action="store_true", default=True, help="执行质量检查")
    parser.add_argument("--archive", action="store_true", default=True, help="执行归档")
    parser.add_argument("--capacity", action="store_true", default=True, help="执行容量检查")
    parser.add_argument("--dry-run", action="store_true", help="只报告，不执行")
    
    args = parser.parse_args()
    
    maintenance = KnowledgeMaintenance()
    results = maintenance.run_full_maintenance({
        "dedup": args.dedup,
        "quality_check": args.quality,
        "archive": args.archive,
        "capacity_check": args.capacity,
        "dry_run": args.dry_run
    })
    
    print(f"维护完成: {results['summary']}")


if __name__ == "__main__":
    main()
```

### 4.2 定时任务配置

```bash
# crontab -e
# 每日凌晨3点执行维护
0 3 * * * cd /path/to/auto-learner && python scripts/knowledge_maintenance.py >> logs/maintenance.log 2>&1

# 每周日凌晨4点执行完整归档
0 4 * * 0 cd /path/to/auto-learner && python scripts/knowledge_maintenance.py --archive >> logs/archive.log 2>&1
```

---

## 五、维护流程

### 5.1 每日维护 (自动)

```
┌─────────────────────────────────────────────────────────────┐
│ 每日 03:00 自动执行                                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Step 1: 增量去重                                            │
│  ├── 新学习的主题去重                                        │
│  ├── 语义相似检测                                            │
│  └── 数量超限截断                                            │
│                                                              │
│  Step 2: 质量标记                                            │
│  ├── 评估各主题平均质量                                      │
│  ├── 标记低质量主题                                          │
│  └── 生成重学建议                                            │
│                                                              │
│  Step 3: 容量检查                                            │
│  ├── 检查存储使用量                                          │
│  ├── 检查各分类主题数                                         │
│  └── 警告超限项                                              │
│                                                              │
│  Step 4: 生成报告                                            │
│  └── 发送维护报告 (可选)                                     │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 5.2 周维护 (自动)

```
┌─────────────────────────────────────────────────────────────┐
│ 每周日 04:00 自动执行                                         │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Step 1: 冷数据归档                                          │
│  ├── 180天无访问的主题                                      │
│  ├── 移动到归档存储                                          │
│  └── 更新索引                                                │
│                                                              │
│  Step 2: 知识刷新                                            │
│  ├── 90天前的活跃主题                                        │
│  ├── 触发增量学习                                            │
│  └── 更新搜索索引                                            │
│                                                              │
│  Step 3: 统计汇总                                            │
│  ├── 周度知识增长统计                                        │
│  ├── 质量趋势分析                                            │
│  └── 生成周报                                                │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 5.3 月维护 (半自动)

```
┌─────────────────────────────────────────────────────────────┐
│ 每月1日 手动触发                                              │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Step 1: 深度分析                                            │
│  ├── 全库语义去重                                            │
│  ├── 提取跨主题共性知识                                       │
│  └── 识别知识空白领域                                        │
│                                                              │
│  Step 2: 策略调整                                            │
│  ├── 评估去重阈值                                            │
│  ├── 调整容量限制                                            │
│  └── 更新质量标准                                            │
│                                                              │
│  Step 3: 归档清理                                            │
│  ├── 清理超旧归档 (可选)                                     │
│  ├── 导出月度报告                                            │
│  └── 备份知识库                                              │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 六、监控指标

### 6.1 关键指标

| 指标 | 目标值 | 告警阈值 | 监控频率 |
|------|--------|----------|----------|
| 知识库大小 | <500MB | >400MB | 每日 |
| 去重率 | >15% | <10% | 每周 |
| 平均质量分数 | >0.6 | <0.5 | 每日 |
| 低质量主题占比 | <5% | >10% | 每日 |
| 归档主题数 | 稳步增长 | 突增/突降 | 每周 |
| 单主题最大条目 | <100 | >80 | 每日 |

### 6.2 监控面板

```yaml
# Grafana Dashboard JSON
{
  "panels": [
    {
      "title": "知识库大小趋势",
      "type": "graph",
      "targets": [
        {"expr": "knowledge_graph_size_bytes / 1024 / 1024"}
      ]
    },
    {
      "title": "质量分布",
      "type": "piechart",
      "targets": [
        {"expr": "knowledge_quality_level_count"}
      ]
    },
    {
      "title": "去重效果",
      "type": "graph",
      "targets": [
        {"expr": "rate(knowledge_dedup_total[1d])"}
      ]
    }
  ]
}
```

---

## 七、实施计划

### 7.1 Phase 1: 基础建设 (1周)

| 任务 | 负责人 | 产出物 |
|------|--------|--------|
| 实现 KnowledgeDedup 类 | AI | dedup.py |
| 实现 SemanticDedup 类 | AI | semantic_dedup.py |
| 实现 KnowledgeQuality 类 | AI | quality.py |
| 编写单元测试 | AI | tests/ |
| 集成到 auto_pipeline | AI | auto_pipeline.py |

### 7.2 Phase 2: 归档系统 (1周)

| 任务 | 负责人 | 产出物 |
|------|--------|--------|
| 实现 KnowledgeArchiver | AI | archiver.py |
| 实现 CapacityManager | AI | capacity.py |
| 创建归档存储结构 | AI | archive/ |
| 集成到维护脚本 | AI | maintenance.py |

### 7.3 Phase 3: 自动化 (1周)

| 任务 | 负责人 | 产出物 |
|------|--------|--------|
| 配置定时任务 | 运维 | crontab |
| 配置监控告警 | 运维 | alertmanager |
| 编写运维文档 | AI | docs/ |
| 培训维护流程 | AI | README.md |

---

## 八、风险与缓解

| 风险 | 影响 | 概率 | 缓解措施 |
|------|------|------|----------|
| 去重误删重要知识 | 高 | 低 | 保留原始数据备份，阈值可调 |
| 归档后无法查询 | 中 | 低 | 提供归档恢复机制 |
| 维护任务超时 | 低 | 中 | 分批处理，增量执行 |
| 存储持续增长 | 中 | 中 | 设置硬性容量限制 |

---

## 九、总结

本方案提供了一套完整的知识库维护体系：

```
┌─────────────────────────────────────────────────────────────┐
│                      知识库维护体系                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  生命周期管理                                                │
│  ├── 新知识 → 活跃 → 沉淀 → 归档                            │
│  └── 每个阶段不同的处理策略                                  │
│                                                              │
│  自动化工具                                                  │
│  ├── 去重 (精确 + 语义)                                     │
│  ├── 质量分级                                               │
│  ├── 自动归档                                               │
│  └── 容量监控                                               │
│                                                              │
│  定时任务                                                    │
│  ├── 每日: 增量去重 + 质量检查                               │
│  ├── 每周: 冷数据归档 + 刷新                                 │
│  └── 每月: 深度分析 + 策略调整                               │
│                                                              │
│  监控告警                                                    │
│  ├── 大小监控                                               │
│  ├── 质量监控                                               │
│  └── 容量预警                                               │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

**预期效果:**
- 知识库大小增长可控 (<500MB)
- 内容质量稳步提升 (>0.6)
- 重复率显著下降 (>15% 去重率)
- 旧知识有序归档，不丢失

---

*方案版本: v1.0 | 待评审后实施*
