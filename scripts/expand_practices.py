#!/usr/bin/env python3
"""
expand_practices.py - 扩展短实践 v2.0
支持批量扩展和分类处理
"""

import json
import os
import sys
import re
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")
BACKUP_DIR = os.path.join(SKILL_DIR, "references", "backups")


# 扩展模板
EXPANSION_TEMPLATES = {
    "分析": [
        "进行深入分析，识别关键因素和潜在风险",
        "通过多维度分析形成可操作的结论",
        "结合定量和定性分析方法得出洞察",
        "从业务价值和技术可行性两个角度分析"
    ],
    "设计": [
        "制定详细的设计方案，考虑扩展性和可维护性",
        "采用分层设计原则，确保系统结构清晰",
        "设计时考虑未来需求变化，预留扩展接口",
        "遵循高内聚低耦合原则进行架构设计"
    ],
    "定义": [
        "明确界定范围和边界，形成清晰的标准",
        "定义明确的验收标准和成功指标",
        "制定详细的规范和约束条件",
        "建立标准化的定义体系便于沟通"
    ],
    "建立": [
        "构建完整的体系，设置必要的监控机制",
        "建立标准化的流程和检查点",
        "创建配套的文档和培训材料",
        "搭建可复用的框架和组件库"
    ],
    "制定": [
        "制定详细的执行计划，明确时间节点",
        "建立配套的管理制度和考核标准",
        "制定风险应对预案和回滚方案",
        "编写标准操作流程和最佳实践指南"
    ],
    "实现": [
        "采用敏捷迭代方式逐步实现核心功能",
        "遵循代码规范和最佳实践进行编码",
        "实现时考虑性能优化和错误处理",
        "通过单元测试确保实现质量"
    ],
    "完成": [
        "完成开发后进行自测和联调验证",
        "确保所有功能符合需求规格说明",
        "完成集成测试和性能验证",
        "交付前进行代码评审和文档完善"
    ],
    "优化": [
        "通过性能分析和瓶颈识别进行针对性优化",
        "采用缓存、异步等技术提升系统性能",
        "优化数据库查询和索引设计",
        "重构关键代码路径提升执行效率"
    ],
    "验证": [
        "通过测试用例验证功能正确性",
        "进行边界条件和异常场景验证",
        "使用灰度发布方式验证生产效果",
        "通过用户反馈验证实际价值"
    ],
    "评估": [
        "从多个维度进行综合评估",
        "建立量化指标进行客观评估",
        "对比行业最佳实践进行差距分析",
        "收集相关方意见进行多方评估"
    ],
    "规划": [
        "制定中长期规划，分阶段实施",
        "根据业务优先级合理规划资源",
        "规划时预留缓冲应对变化",
        "建立规划评审和调整机制"
    ],
    "管理": [
        "建立完善的管理机制和流程",
        "实施定期 review 和改进",
        "通过度量驱动管理决策",
        "建立跨团队协调机制"
    ],
    "测试": [
        "设计全面的测试用例覆盖各种场景",
        "实施多层次测试策略确保质量",
        "进行性能和压力测试验证",
        "通过自动化测试提升效率"
    ],
    "开发": [
        "遵循开发规范进行编码实现",
        "采用 TDD 方式确保代码质量",
        "进行代码 review 确保一致性",
        "编写单元测试和集成测试"
    ],
    "部署": [
        "制定详细的部署计划和回滚方案",
        "实施灰度发布逐步放量",
        "部署后进行健康检查和监控",
        "建立部署自动化和标准化流程"
    ],
    "监控": [
        "配置全面的监控指标和告警规则",
        "建立多维度的监控面板",
        "设置关键指标阈值和告警",
        "通过监控数据指导优化决策"
    ],
    "配置": [
        "遵循配置管理最佳实践",
        "建立配置版本控制和审计机制",
        "实现配置的动态更新能力",
        "确保配置的安全性和一致性"
    ],
    "审查": [
        "组织相关方进行正式审查",
        "记录审查意见并跟踪改进",
        "确保满足质量和安全要求",
        "通过审查发现潜在问题"
    ],
    "评审": [
        "组织多方参与的评审会议",
        "基于预设标准进行客观评审",
        "记录评审结论和改进建议",
        "确保决策经过充分讨论"
    ],
    "组织": [
        "组织相关方进行正式评审会议",
        "收集多方意见达成共识",
        "确保评审流程规范透明",
        "记录评审结论作为决策依据"
    ],
    "收集": [
        "通过多种渠道收集相关数据和意见",
        "对收集的信息进行整理和分类",
        "去伪存真，确保信息准确性",
        "形成结构化的收集报告"
    ],
    "识别": [
        "识别关键因素和潜在风险",
        "从多角度识别问题根因",
        "建立识别标准和检查清单",
        "定期回顾更新识别结果"
    ],
    "编写": [
        "按照规范格式编写文档内容",
        "确保文档清晰易懂结构完整",
        "包含必要的图表和示例",
        "经过审核后正式发布"
    ],
    "使用": [
        "按照规范流程正确使用工具",
        "注意使用场景和限制条件",
        "定期检查使用效果",
        "积累使用经验持续改进"
    ],
    "执行": [
        "按照既定计划严格执行",
        "及时记录执行过程和结果",
        "遇到问题及时调整方案",
        "完成后进行效果评估"
    ],
    "确保": [
        "建立检查机制确保符合要求",
        "通过验证测试确保达到目标",
        "定期复核确保持续合规",
        "记录确保过程可追溯"
    ]
}

# 通用扩展模板（适用于所有短实践）
GENERIC_EXPANSIONS = [
    "确保达到预期目标和质量标准",
    "遵循最佳实践和方法论",
    "持续改进和优化流程",
    "便于后续维护和问题追溯"
]


def expand_practice(practice: str) -> str:
    """扩展单个实践"""
    if len(practice) >= 20:
        return practice
    
    # 尝试匹配关键词
    for keyword, expansions in EXPANSION_TEMPLATES.items():
        if keyword in practice:
            return practice + "，" + expansions[0]
    
    # 使用通用扩展
    if len(practice) >= 5:
        return practice + "，" + GENERIC_EXPANSIONS[0]
    
    return practice


def find_short_practices(graph: dict) -> list:
    """找出所有短实践"""
    short = []
    
    for cat_id, cat in graph.get("categories", {}).items():
        for topic in cat.get("topics", []):
            topic_id = topic.get("id", "")
            for p in topic.get("practices", []):
                if len(p) < 20:
                    short.append({
                        "topic_id": topic_id,
                        "original": p,
                        "category": cat_id
                    })
    
    return short


def expand_graph(backup: bool = True) -> dict:
    """扩展所有短实践"""
    
    # 加载
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 备份
    if backup:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        backup_file = os.path.join(
            BACKUP_DIR,
            f"graph_practices_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(graph, f, ensure_ascii=False, indent=2)
        print(f"[Backup] {backup_file}")
    
    stats = {
        "total_processed": 0,
        "expanded": 0,
        "unchanged": 0,
        "by_category": {}
    }
    
    for cat_id, cat in graph.get("categories", {}).items():
        cat_stats = {"expanded": 0, "unchanged": 0}
        
        for topic in cat.get("topics", []):
            new_practices = []
            
            for p in topic.get("practices", []):
                stats["total_processed"] += 1
                
                if len(p) < 20:
                    expanded = expand_practice(p)
                    new_practices.append(expanded)
                    stats["expanded"] += 1
                    cat_stats["expanded"] += 1
                else:
                    new_practices.append(p)
                    stats["unchanged"] += 1
                    cat_stats["unchanged"] += 1
            
            topic["practices"] = new_practices
        
        stats["by_category"][cat_id] = cat_stats
    
    # 保存
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    return stats


def main():
    print("="*60)
    print("Expand Short Practices v2.0")
    print("="*60)
    
    # 先找出短实践
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    short_practices = find_short_practices(graph)
    
    print(f"\nFound {len(short_practices)} short practices")
    
    if short_practices:
        # 按分类统计
        by_cat = {}
        for sp in short_practices:
            cat = sp["category"]
            by_cat[cat] = by_cat.get(cat, 0) + 1
        
        print("\nBy category:")
        for cat, count in sorted(by_cat.items(), key=lambda x: -x[1])[:10]:
            print(f"  {cat}: {count}")
        
        print("\nProcessing...")
        stats = expand_graph()
        
        print(f"\n[Done]")
        print(f"  Total: {stats['total_processed']}")
        print(f"  Expanded: {stats['expanded']}")
        print(f"  Unchanged: {stats['unchanged']}")
        print(f"  Expand rate: {stats['expanded']/stats['total_processed']*100:.1f}%")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-backup", action="store_true")
    args = parser.parse_args()
    
    main()
