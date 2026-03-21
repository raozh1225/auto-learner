#!/usr/bin/env python3
"""
P1任务: 概念关系图谱化
建立概念间的父子、依赖、冲突关系
"""

import json
import os
import sys

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

GRAPH_FILE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace\auto-learner\references\knowledge_graph.json"


CONCEPT_RELATIONSHIPS = {
    "meta": {
        "name": "概念关系图谱",
        "description": "产品开发领域核心概念的关系网络",
        "version": "1.0"
    },
    "product-planning": {
        "category_name": "产品规划",
        "concepts": {
            "Product Roadmap": {
                "type": "deliverable",
                "level": "strategic",
                "description": "产品长期发展规划文档",
                "parent": "Product Strategy",
                "children": ["Feature Roadmap", "Technology Roadmap"],
                "depends_on": ["Product Vision", "OKR", "Market Analysis"],
                "provides_to": ["Sprint Planning", "Resource Allocation"],
                "conflicts_with": [],
                "synonyms": ["产品路线图", "Roadmap"],
                "metrics": ["Roadmap完成率", "里程碑达成率"],
                "related_tools": ["ProductBoard", "Aha!", "Notion", "Miro"]
            },
            "OKR": {
                "type": "methodology",
                "level": "strategic",
                "description": "目标与关键结果管理方法",
                "parent": None,
                "children": ["Objective", "Key Result"],
                "depends_on": ["Company Strategy"],
                "provides_to": ["Product Roadmap", "Team Alignment"],
                "conflicts_with": ["KPI (过度指标化)"],
                "synonyms": ["目标关键结果"],
                "metrics": ["OKR达成率", "目标对齐度"],
                "related_tools": ["飞书OKR", "Weekdone", "Google OKR"]
            },
            "Product Vision": {
                "type": "concept",
                "level": "strategic",
                "description": "产品的长期愿景和使命",
                "parent": None,
                "children": ["Product Mission", "Product Strategy"],
                "depends_on": ["Company Vision"],
                "provides_to": ["Product Roadmap", "Product Principles"],
                "conflicts_with": [],
                "synonyms": ["产品愿景", "产品使命"],
                "metrics": [],
                "related_tools": []
            },
            "MVP": {
                "type": "concept",
                "level": "tactical",
                "description": "最小可行产品，用最少的资源验证核心假设",
                "parent": "Lean Startup",
                "children": ["MVP Feature Set", "MVP Metrics"],
                "depends_on": ["User Research", "Hypothesis"],
                "provides_to": ["User Validation", "Product Roadmap"],
                "conflicts_with": ["Feature Complete"],
                "synonyms": ["最小可行产品"],
                "metrics": ["用户验证率", "MVP转化率", "NPS"],
                "related_tools": []
            },
            "KANO模型": {
                "type": "analysis_model",
                "level": "analytical",
                "description": "需求分类模型，将需求分为基本型、期望型、兴奋型",
                "parent": None,
                "children": ["Must-Have (基本需求)", "Performance (期望需求)", "Delighter (兴奋需求)"],
                "depends_on": ["User Research"],
                "provides_to": ["Feature Prioritization", "Roadmap Planning"],
                "conflicts_with": [],
                "synonyms": ["KANO"],
                "metrics": ["KANO满意度", "Better/Worse指数"],
                "related_tools": ["问卷星", "SurveyMonkey", "Typeform"]
            },
            "用户故事地图": {
                "type": "tool",
                "level": "tactical",
                "description": "用户行为流程可视化工具",
                "parent": "User Story",
                "children": [],
                "depends_on": ["User Research", "User Journey"],
                "provides_to": ["Backlog Management", "Sprint Planning"],
                "conflicts_with": [],
                "synonyms": ["User Story Map"],
                "metrics": ["用户旅程覆盖度"],
                "related_tools": ["StoriesOnBoard", "Miro", "Jira"]
            },
            "用户画像": {
                "type": "artifact",
                "level": "analytical",
                "description": "目标用户特征描述",
                "parent": "User Research",
                "children": ["Persona", "Archetype"],
                "depends_on": ["User Research"],
                "provides_to": ["Feature Design", "PRD"],
                "conflicts_with": [],
                "synonyms": ["Persona", "用户角色"],
                "metrics": [],
                "related_tools": ["Xtensio", "Maze", "Hotjar"]
            },
            "BRD": {
                "type": "document",
                "level": "strategic",
                "description": "商业需求文档，向决策层汇报项目价值",
                "parent": "Business Analysis",
                "children": ["PRD", "MRD"],
                "depends_on": ["Market Analysis", "User Research"],
                "provides_to": ["Investment Decision", "Product Roadmap"],
                "conflicts_with": [],
                "synonyms": ["商业需求文档"],
                "metrics": ["评审通过率"],
                "related_tools": []
            },
            "PRD": {
                "type": "document",
                "level": "tactical",
                "description": "产品需求文档，指导开发团队实现功能",
                "parent": "Business Analysis",
                "children": ["FRD", "SRS"],
                "depends_on": ["BRD", "User Research", "Technical Feasibility"],
                "provides_to": ["Development", "Testing"],
                "conflicts_with": [],
                "synonyms": ["产品需求文档"],
                "metrics": ["评审通过率", "开发满意度", "需求变更率"],
                "related_tools": ["Notion", "Confluence", "飞书文档"]
            },
            "用户故事": {
                "type": "requirement_format",
                "level": "operational",
                "description": "以用户视角描述需求的格式",
                "parent": "Requirements",
                "children": ["Acceptance Criteria", "Story Points"],
                "depends_on": ["User Persona", "User Scenario"],
                "provides_to": ["Sprint Planning", "Testing"],
                "conflicts_with": ["过长需求", "技术细节混入"],
                "synonyms": ["User Story"],
                "metrics": ["故事点准确率", "交付速度"],
                "related_tools": ["Jira", "ZenHub", "Azure DevOps"],
                "INVEST": ["Independent(独立)", "Negotiable(可协商)", "Valuable(有价值)", 
                          "Estimable(可估算)", "Small(小)", "Testable(可测试)"]
            },
            "Sprint": {
                "type": "time_unit",
                "level": "operational",
                "description": "敏捷开发中的固定时间周期",
                "parent": "Scrum",
                "children": ["Sprint Planning", "Sprint Review", "Sprint Retrospective"],
                "depends_on": ["Product Backlog"],
                "provides_to": ["Increment", "Velocity"],
                "conflicts_with": [],
                "synonyms": ["冲刺", "迭代"],
                "metrics": ["Velocity", "Sprint成功率"],
                "related_tools": ["Jira", "Scrumwise"]
            },
            "敏捷迭代": {
                "type": "methodology",
                "level": "process",
                "description": "以小步快跑、持续反馈的方式开发产品",
                "parent": "Agile Manifesto",
                "children": ["Scrum", "Kanban", "XP"],
                "depends_on": ["Product Backlog", "Cross-functional Team"],
                "provides_to": ["Continuous Delivery", "Product Increment"],
                "conflicts_with": ["瀑布开发"],
                "synonyms": ["Agile", "敏捷"],
                "metrics": ["交付频率", "缺陷密度", "前置时间"],
                "related_tools": ["Jira", "Azure DevOps", "GitHub Projects"]
            }
        },
        "relationships": [
            {"from": "Product Vision", "to": "Product Roadmap", "type": "provides"},
            {"from": "OKR", "to": "Product Roadmap", "type": "guides"},
            {"from": "KANO模型", "to": "Product Roadmap", "type": "informs"},
            {"from": "用户画像", "to": "PRD", "type": "provides"},
            {"from": "BRD", "to": "PRD", "type": "precedes"},
            {"from": "用户故事", "to": "Sprint", "type": "enables"},
            {"from": "MVP", "to": "用户故事", "type": "defines"},
            {"from": "用户故事地图", "to": "用户故事", "type": "organizes"}
        ]
    },
    
    "req-analysis": {
        "category_name": "需求分析",
        "concepts": {
            "需求获取": {
                "type": "process",
                "level": "operational",
                "description": "收集用户、业务、技术等各方需求的过程",
                "methods": ["用户访谈", "问卷调查", "数据分析", "竞品分析", "工作观察"],
                "artifacts": ["需求列表", "访谈纪要", "调研报告"]
            },
            "需求分析": {
                "type": "process",
                "level": "analytical",
                "description": "对收集的需求进行整理、分类、优先级排序",
                "outputs": ["需求规格说明书", "需求矩阵", "优先级排序"],
                "techniques": ["MoSCoW", "KANO", "RICE", "ICE"]
            },
            "需求规格": {
                "type": "document",
                "level": "tactical",
                "description": "详细描述系统应该做什么的文档",
                "sections": ["功能需求", "非功能需求", "接口需求", "数据字典"],
                "quality_criteria": ["完整性", "一致性", "可验证性", "可追溯性"]
            },
            "验收标准": {
                "type": "artifact",
                "level": "operational",
                "description": "判定需求是否被满足的准则",
                "format": "Given-When-Then",
                "characteristics": ["可测试", "可观察", "无歧义"],
                "related": ["用户故事", "测试用例"]
            },
            "用户场景": {
                "type": "concept",
                "level": "analytical",
                "description": "用户在特定环境下完成目标的具体情形",
                "components": ["角色", "目标", "环境", "行为", "结果"],
                "related": ["用户画像", "用户旅程"]
            },
            "BPMN": {
                "type": "notation",
                "level": "technical",
                "description": "业务流程模型和标记法",
                "elements": ["事件", "活动", "网关", "流向"],
                "usage": "流程建模、流程优化、流程自动化"
            },
            "流程图": {
                "type": "tool",
                "level": "visualization",
                "description": "展示流程步骤的图形化工具",
                "types": ["基本流程图", "跨职能流程图", "UML活动图"],
                "usage": "流程梳理、沟通说明、培训"
            }
        }
    }
}


def add_concept_graph():
    """添加概念关系图谱到知识图谱"""
    print("="*60)
    print("P1-5: 概念关系图谱化")
    print("="*60)
    
    # 加载图谱
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 添加概念图谱
    graph['entities']['concept_graph'] = CONCEPT_RELATIONSHIPS
    
    # 统计
    total_concepts = 0
    for cat_id, cat_data in CONCEPT_RELATIONSHIPS.items():
        if cat_id != 'meta' and 'concepts' in cat_data:
            total_concepts += len(cat_data['concepts'])
    
    # 保存
    graph['last_updated'] = __import__('datetime').datetime.now().isoformat()
    graph['concept_graph_added_at'] = __import__('datetime').datetime.now().isoformat()
    graph['concept_graph_note'] = 'P1-5: 添加概念关系图谱'
    
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 概念关系图谱已添加!")
    print(f"\n📊 统计:")
    for cat_id, cat_data in CONCEPT_RELATIONSHIPS.items():
        if cat_id != 'meta' and 'concepts' in cat_data:
            concepts = cat_data['concepts']
            print(f"\n  📁 {cat_data.get('category_name', cat_id)}:")
            for concept_name, concept_info in concepts.items():
                level_icon = {"strategic": "🟣", "tactical": "🔵", "operational": "🟢", "analytical": "🟡"}.get(concept_info.get('level', ''), '⚪')
                children_count = len(concept_info.get('children', []))
                deps_count = len(concept_info.get('depends_on', []))
                print(f"    {level_icon} {concept_name}")
                if children_count > 0:
                    print(f"       子概念: {concept_info['children']}")
                if deps_count > 0:
                    print(f"       依赖: {concept_info['depends_on']}")
    
    print(f"\n  总计: {total_concepts} 个概念")
    print(f"\n📁 保存到: {GRAPH_FILE}")
    
    return total_concepts


if __name__ == "__main__":
    result = add_concept_graph()
    print(f"\n✅ 完成! 添加 {result} 个概念关系")
