#!/usr/bin/env python3
"""
P1任务: 补充PRD检查清单
生成25项专业检查点，同步到knowledge_graph.json
"""

import json
import os
import sys

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

GRAPH_FILE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace\auto-learner\references\knowledge_graph.json"


PRD_CHECKLIST = {
    "meta": {
        "name": "PRD文档检查清单",
        "description": "产品需求文档完整性检查清单",
        "total_items": 28,
        "categories": 7
    },
    "basic_info": {
        "name": "基本信息完整性",
        "severity": "critical",
        "items": [
            {
                "id": "PRD-B001",
                "check": "文档版本号是否明确（如V1.0）",
                "severity": "critical",
                "phase": "编写时"
            },
            {
                "id": "PRD-B002",
                "check": "编写人、审核人、批准人是否签字",
                "severity": "critical",
                "phase": "编写时"
            },
            {
                "id": "PRD-B003",
                "check": "编写日期是否在有效期内（3个月内）",
                "severity": "high",
                "phase": "编写时"
            },
            {
                "id": "PRD-B004",
                "check": "文档状态是否标注（草稿/评审中/已批准）",
                "severity": "medium",
                "phase": "编写时"
            }
        ]
    },
    "background": {
        "name": "背景与目标",
        "severity": "critical",
        "items": [
            {
                "id": "PRD-BG001",
                "check": "项目背景是否清晰描述（业务场景、现状问题）",
                "severity": "critical",
                "phase": "需求调研"
            },
            {
                "id": "PRD-BG002",
                "check": "业务痛点是否具体说明（不用'体验不好'等模糊描述）",
                "severity": "critical",
                "phase": "需求调研"
            },
            {
                "id": "PRD-BG003",
                "check": "目标用户群体是否明确界定（角色、规模）",
                "severity": "critical",
                "phase": "需求调研"
            },
            {
                "id": "PRD-BG004",
                "check": "预期收益是否量化（如：转化率提升X%，成本降低Y元）",
                "severity": "high",
                "phase": "需求调研"
            },
            {
                "id": "PRD-BG005",
                "check": "ROI分析是否包含投入成本和预期回报",
                "severity": "medium",
                "phase": "需求调研"
            },
            {
                "id": "PRD-BG006",
                "check": "项目范围边界是否清晰（包含什么/不包含什么）",
                "severity": "high",
                "phase": "需求调研"
            }
        ]
    },
    "user": {
        "name": "用户分析",
        "severity": "critical",
        "items": [
            {
                "id": "PRD-US001",
                "check": "用户画像是否完整（包含：角色、目标、痛点、场景）",
                "severity": "critical",
                "phase": "用户研究"
            },
            {
                "id": "PRD-US002",
                "check": "用户场景是否覆盖主路径",
                "severity": "critical",
                "phase": "用户研究"
            },
            {
                "id": "PRD-US003",
                "check": "分支路径/异常路径是否覆盖",
                "severity": "high",
                "phase": "用户研究"
            },
            {
                "id": "PRD-US004",
                "check": "用户操作流程是否有SOP说明",
                "severity": "medium",
                "phase": "用户研究"
            },
            {
                "id": "PRD-US005",
                "check": "不同用户角色的权限差异是否明确",
                "severity": "high",
                "phase": "用户研究"
            }
        ]
    },
    "function": {
        "name": "功能需求",
        "severity": "critical",
        "items": [
            {
                "id": "PRD-FN001",
                "check": "功能描述是否无歧义（不用'可能'、'也许'等模糊词）",
                "severity": "critical",
                "phase": "需求分析"
            },
            {
                "id": "PRD-FN002",
                "check": "每个功能是否有前置条件说明",
                "severity": "critical",
                "phase": "需求分析"
            },
            {
                "id": "PRD-FN003",
                "check": "每个功能是否有后置条件说明",
                "severity": "critical",
                "phase": "需求分析"
            },
            {
                "id": "PRD-FN004",
                "check": "主流程是否完整闭环（开始→过程→结束）",
                "severity": "critical",
                "phase": "需求分析"
            },
            {
                "id": "PRD-FN005",
                "check": "异常流程/分支流程是否全部覆盖",
                "severity": "high",
                "phase": "需求分析"
            },
            {
                "id": "PRD-FN006",
                "check": "功能边界条件是否明确（如：数量限制、字符长度）",
                "severity": "high",
                "phase": "需求分析"
            },
            {
                "id": "PRD-FN007",
                "check": "是否避免'等'、'类似'、'参照XX'等模糊描述",
                "severity": "high",
                "phase": "需求分析"
            }
        ]
    },
    "acceptance": {
        "name": "验收标准",
        "severity": "critical",
        "items": [
            {
                "id": "PRD-AC001",
                "check": "每个功能是否都有对应的验收标准",
                "severity": "critical",
                "phase": "需求分析"
            },
            {
                "id": "PRD-AC002",
                "check": "验收标准是否可测试（能设计出测试用例）",
                "severity": "critical",
                "phase": "需求分析"
            },
            {
                "id": "PRD-AC003",
                "check": "验收标准是否可量化（如：响应时间<2秒）",
                "severity": "high",
                "phase": "需求分析"
            },
            {
                "id": "PRD-AC004",
                "check": "验收测试环境是否明确",
                "severity": "high",
                "phase": "需求分析"
            },
            {
                "id": "PRD-AC005",
                "check": "验收通过准则是否清晰明确",
                "severity": "critical",
                "phase": "需求评审"
            },
            {
                "id": "PRD-AC006",
                "check": "是否使用Given-When-Then格式描述验收标准",
                "severity": "medium",
                "phase": "需求分析"
            }
        ]
    },
    "non_function": {
        "name": "非功能需求",
        "severity": "high",
        "items": [
            {
                "id": "PRD-NF001",
                "check": "性能指标是否明确（SLA：响应时间、并发数）",
                "severity": "high",
                "phase": "需求分析"
            },
            {
                "id": "PRD-NF002",
                "check": "安全需求是否明确（认证、授权、数据加密）",
                "severity": "high",
                "phase": "需求分析"
            },
            {
                "id": "PRD-NF003",
                "check": "兼容性需求是否明确（浏览器、操作系统、设备）",
                "severity": "medium",
                "phase": "需求分析"
            },
            {
                "id": "PRD-NF004",
                "check": "可用性需求是否明确（可用性99.9%、恢复时间）",
                "severity": "medium",
                "phase": "需求分析"
            },
            {
                "id": "PRD-NF005",
                "check": "可扩展性需求是否说明",
                "severity": "medium",
                "phase": "需求分析"
            }
        ]
    },
    "dependency": {
        "name": "依赖管理",
        "severity": "high",
        "items": [
            {
                "id": "PRD-DP001",
                "check": "外部系统依赖是否明确（接口、数据源）",
                "severity": "high",
                "phase": "依赖分析"
            },
            {
                "id": "PRD-DP002",
                "check": "数据依赖是否说明（来源、更新频率）",
                "severity": "high",
                "phase": "依赖分析"
            },
            {
                "id": "PRD-DP003",
                "check": "与其他需求的依赖关系是否标注",
                "severity": "medium",
                "phase": "依赖分析"
            },
            {
                "id": "PRD-DP004",
                "check": "风险项是否有应对预案",
                "severity": "medium",
                "phase": "风险分析"
            }
        ]
    },
    "schedule": {
        "name": "排期计划",
        "severity": "medium",
        "items": [
            {
                "id": "PRD-SC001",
                "check": "里程碑节点是否明确标注",
                "severity": "high",
                "phase": "排期"
            },
            {
                "id": "PRD-SC002",
                "check": "工时估算是否经过开发确认",
                "severity": "high",
                "phase": "排期"
            },
            {
                "id": "PRD-SC003",
                "check": "资源需求是否明确（人力、硬件、第三方服务）",
                "severity": "medium",
                "phase": "排期"
            }
        ]
    }
}


REQUIREMENT_REVIEW_CHECKLIST = {
    "meta": {
        "name": "需求评审检查清单",
        "description": "需求评审标准和检查点",
        "total_items": 20,
        "categories": 4
    },
    "completeness": {
        "name": "完整性评审",
        "items": [
            {"id": "REV-C001", "check": "所有用户故事是否有对应验收标准", "severity": "critical"},
            {"id": "REV-C002", "check": "边界条件是否全部识别", "severity": "high"},
            {"id": "REV-C003", "check": "异常流程是否全部覆盖", "severity": "high"},
            {"id": "REV-C004", "check": "数据字典是否完整", "severity": "medium"},
            {"id": "REV-C005", "check": "上下游依赖是否识别完整", "severity": "high"}
        ]
    },
    "quality": {
        "name": "质量评审",
        "items": [
            {"id": "REV-Q001", "check": "需求描述是否使用肯定语句", "severity": "high"},
            {"id": "REV-Q002", "check": "避免使用'等'、'类似'、'大概'等模糊词", "severity": "high"},
            {"id": "REV-Q003", "check": "每个需求是否单一职责（不描述多个功能）", "severity": "medium"},
            {"id": "REV-Q004", "check": "需求间依赖关系是否明确", "severity": "high"},
            {"id": "REV-Q005", "check": "需求描述是否与用户价值挂钩", "severity": "medium"}
        ]
    },
    "feasibility": {
        "name": "可行性评审",
        "items": [
            {"id": "REV-F001", "check": "技术实现方案是否可行（技术评审通过）", "severity": "critical"},
            {"id": "REV-F002", "check": "工期估算是否经过开发确认", "severity": "high"},
            {"id": "REV-F003", "check": "所需资源是否可获取", "severity": "high"},
            {"id": "REV-F004", "check": "是否有技术债务风险", "severity": "medium"}
        ]
    },
    "value": {
        "name": "价值评审",
        "items": [
            {"id": "REV-V001", "check": "每个需求的业务价值是否明确", "severity": "high"},
            {"id": "REV-V002", "check": "优先级是否与业务价值匹配", "severity": "high"},
            {"id": "REV-V003", "check": "ROI是否合理（投入产出比）", "severity": "medium"},
            {"id": "REV-V004", "check": "是否符合产品战略方向", "severity": "high"},
            {"id": "REV-V005", "check": "是否有更简单的替代方案", "severity": "medium"}
        ]
    }
}


UAT_CHECKLIST = {
    "meta": {
        "name": "UAT测试检查清单",
        "description": "用户验收测试完整性检查清单",
        "total_items": 18,
        "categories": 4
    },
    "preparation": {
        "name": "UAT准备",
        "items": [
            {"id": "UAT-P001", "check": "测试环境是否就绪（与生产环境一致）", "severity": "critical"},
            {"id": "UAT-P002", "check": "测试数据是否准备完成（符合真实场景）", "severity": "critical"},
            {"id": "UAT-P003", "check": "测试用例是否评审通过", "severity": "high"},
            {"id": "UAT-P004", "check": "测试人员是否培训到位（了解业务流程）", "severity": "medium"},
            {"id": "UAT-P005", "check": "UAT计划是否已审批", "severity": "high"}
        ]
    },
    "execution": {
        "name": "UAT执行",
        "items": [
            {"id": "UAT-E001", "check": "主流程测试用例100%执行", "severity": "critical"},
            {"id": "UAT-E002", "check": "分支流程测试用例100%执行", "severity": "high"},
            {"id": "UAT-E003", "check": "边界值测试是否覆盖", "severity": "high"},
            {"id": "UAT-E004", "check": "异常场景测试是否覆盖", "severity": "high"},
            {"id": "UAT-E005", "check": "性能测试是否符合SLA", "severity": "medium"},
            {"id": "UAT-E006", "check": "安全测试是否覆盖", "severity": "medium"}
        ]
    },
    "defect": {
        "name": "缺陷管理",
        "items": [
            {"id": "UAT-D001", "check": "所有缺陷是否记录到缺陷管理系统", "severity": "critical"},
            {"id": "UAT-D002", "check": "缺陷严重等级是否正确分类", "severity": "high"},
            {"id": "UAT-D003", "check": "P0级缺陷是否全部修复", "severity": "critical"},
            {"id": "UAT-D004", "check": "P1级缺陷是否全部修复或制定处理计划", "severity": "high"}
        ]
    },
    "report": {
        "name": "UAT报告",
        "items": [
            {"id": "UAT-R001", "check": "缺陷清单是否完整（包含所有等级的缺陷）", "severity": "critical"},
            {"id": "UAT-R002", "check": "遗留问题是否有记录和后续处理计划", "severity": "high"},
            {"id": "UAT-R003", "check": "测试结论是否明确（通过/有条件通过/不通过）", "severity": "critical"},
            {"id": "UAT-R004", "check": "UAT总结报告是否输出", "severity": "high"}
        ]
    }
}


def add_checklists_to_graph():
    """将检查清单添加到知识图谱"""
    print("="*60)
    print("P1: 补充检查清单")
    print("="*60)
    
    # 加载图谱
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 初始化entities
    if 'entities' not in graph:
        graph['entities'] = {}
    
    # 添加检查清单
    graph['entities']['checklists'] = {
        "prd_checklist": PRD_CHECKLIST,
        "requirement_review_checklist": REQUIREMENT_REVIEW_CHECKLIST,
        "uat_checklist": UAT_CHECKLIST
    }
    
    # 统计
    prd_count = sum(len(cat['items']) for cat in PRD_CHECKLIST.values() if isinstance(cat, dict) and 'items' in cat)
    review_count = sum(len(cat['items']) for cat in REQUIREMENT_REVIEW_CHECKLIST.values() if isinstance(cat, dict) and 'items' in cat)
    uat_count = sum(len(cat['items']) for cat in UAT_CHECKLIST.values() if isinstance(cat, dict) and 'items' in cat)
    
    # 保存
    graph['last_updated'] = __import__('datetime').datetime.now().isoformat()
    graph['checklists_added_at'] = __import__('datetime').datetime.now().isoformat()
    graph['checklists_note'] = 'P1: 添加PRD/评审/UAT检查清单'
    
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 检查清单已添加!")
    print(f"\n📋 PRD检查清单: {prd_count} 项")
    print(f"   分类: {len([k for k in PRD_CHECKLIST if k != 'meta'])}")
    for cat_id, cat in PRD_CHECKLIST.items():
        if isinstance(cat, dict) and 'items' in cat:
            print(f"     - {cat['name']}: {len(cat['items'])}项")
    
    print(f"\n📋 需求评审检查清单: {review_count} 项")
    for cat_id, cat in REQUIREMENT_REVIEW_CHECKLIST.items():
        if isinstance(cat, dict) and 'items' in cat:
            print(f"     - {cat['name']}: {len(cat['items'])}项")
    
    print(f"\n📋 UAT检查清单: {uat_count} 项")
    for cat_id, cat in UAT_CHECKLIST.items():
        if isinstance(cat, dict) and 'items' in cat:
            print(f"     - {cat['name']}: {len(cat['items'])}项")
    
    print(f"\n📁 保存到: {GRAPH_FILE}")
    
    return {
        'prd': prd_count,
        'review': review_count,
        'uat': uat_count,
        'total': prd_count + review_count + uat_count
    }


if __name__ == "__main__":
    result = add_checklists_to_graph()
    print(f"\n总计添加 {result['total']} 项检查清单")
