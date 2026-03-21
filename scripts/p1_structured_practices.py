#!/usr/bin/env python3
"""
P1任务: 实践可执行化
将笼统的实践扩展为包含step/output/tools/pitfalls的完整实践
"""

import json
import os
import sys

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

GRAPH_FILE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace\auto-learner\references\knowledge_graph.json"


STRUCTURED_PRACTICES = {
    "meta": {
        "name": "可执行实践库",
        "description": "包含完整步骤、产出物、工具、常见陷阱的实践指南",
        "version": "1.0"
    },
    
    "product-planning": {
        "practices": {
            "制定产品路线图": {
                "description": "制定产品长期发展计划，平衡市场需求、技术能力和商业目标",
                "duration": "3-5人日",
                "inputs": ["产品愿景", "市场分析报告", "用户调研报告", "技术评估报告", "资源预算"],
                "outputs": ["产品路线图文档", "里程碑清单", "资源需求表", "风险评估表"],
                "tools": ["ProductBoard", "Aha!", "Roadmunk", "Notion", "Miro", "PowerPoint"],
                "steps": [
                    {"step": 1, "name": "准备输入材料", "description": "收集并整理产品愿景、市场分析、用户研究、技术评估等材料", "duration": "4小时", "output": "输入材料包"},
                    {"step": 2, "name": "组织规划工作坊", "description": "召集产品、技术、设计、运营等相关方，共同讨论愿景、目标和关键举措", "duration": "4-8小时", "output": "工作坊记录", "participants": ["产品负责人", "技术负责人", "设计负责人", "运营负责人"]},
                    {"step": 3, "name": "识别主题和举措", "description": "将产品想法归类到主题下，定义关键举措", "duration": "2小时", "output": "主题列表+举措卡片", "checkpoints": ["主题是否相互独立", "举措是否可交付"]},
                    {"step": 4, "name": "排定优先级", "description": "使用ICE/RICE/价值-复杂度矩阵等方法对举措排序", "duration": "2小时", "output": "优先级排序结果", "methods": ["ICE评分", "RICE评分", "Kano模型", "MoSCoW"]},
                    {"step": 5, "name": "确定时间线和里程碑", "description": "根据优先级和资源情况，规划季度/月度里程碑", "duration": "2小时", "output": "路线图时间线"},
                    {"step": 6, "name": "评审和确认", "description": "向管理层和关键干系人展示，获取批准", "duration": "1-2小时", "output": "评审纪要+批准签字"}
                ],
                "pitfalls": [
                    {"pitfall": "路线图过于详细或过于粗略", "solution": "近期3个月详细到周/功能级别，远期按季度/主题级别"},
                    {"pitfall": "忽略技术债务和基础设施需求", "solution": "在路线图中预留10-15%时间给技术改进"},
                    {"pitfall": "干系人期望不一致", "solution": "提前与各干系人沟通，确保路线图反映共识"},
                    {"pitfall": "路线图变成承诺", "solution": "明确标注这是计划而非承诺，定期回顾调整"},
                    {"pitfall": "与公司战略脱节", "solution": "确保每个主题都能追溯到公司/产品愿景"}
                ],
                "related_templates": ["Product Roadmap模板", "BRD文档模板"],
                "related_concepts": ["Product Roadmap", "OKR", "MVP", "KANO模型"]
            },
            
            "OKR制定": {
                "description": "制定目标和关键结果，对齐团队方向",
                "duration": "1-2人日/团队",
                "inputs": ["公司级OKR", "团队职责描述", "上季度OKR复盘"],
                "outputs": ["团队OKR文档", "OKR对齐图", "沟通计划"],
                "tools": ["飞书OKR", "Weekdone", "Notion", "Confluence"],
                "steps": [
                    {"step": 1, "name": "理解公司OKR", "description": "向上对齐，理解公司级目标和策略", "duration": "1-2小时", "output": "公司OKR解读"},
                    {"step": 2, "name": "制定Objective", "description": "设定3-5个鼓舞人心、有挑战性的目标", "duration": "2-3小时", "output": "O草稿", "rules": ["O必须是定性描述", "O必须让人有激情", "O必须可衡量成功"]},
                    {"step": 3, "name": "拆解Key Results", "description": "每个O对应3-5个可量化的KR", "duration": "2-3小时", "output": "KR草稿", "rules": ["KR必须是可测量的", "KR必须能被直接影响", "KR必须有挑战性（完成率60-70%）"]},
                    {"step": 4, "name": "自评和对齐", "description": "团队内部自评，与上级和相邻团队对齐", "duration": "2-4小时", "output": "对齐确认"}
                ],
                "pitfalls": [
                    {"pitfall": "OKR变成KPI考核指标", "solution": "OKR不应与绩效直接挂钩，O应该是鼓舞人心的"},
                    {"pitfall": "KR无法衡量或难以达成", "solution": "KR应该能被团队直接影响，完成率60-70%是合理的"},
                    {"pitfall": "目标太多或太少", "solution": "每个周期3-5个O，每个O对应3-5个KR"},
                    {"pitfall": "与业务脱节", "solution": "确保OKR与业务指标直接关联"}
                ],
                "related_templates": [],
                "related_concepts": ["OKR", "Product Roadmap", "KPI"]
            },
            
            "用户故事编写": {
                "description": "编写符合INVEST标准的用户故事",
                "duration": "30分钟/故事",
                "inputs": ["PRD", "用户画像", "用户场景"],
                "outputs": ["用户故事卡片", "验收标准", "估算结果"],
                "tools": ["Jira", "ZenHub", "Trello", "Miro"],
                "template": "作为 <角色>，我想要 <功能>，以便 <价值>",
                "steps": [
                    {"step": 1, "name": "识别用户角色", "description": "明确谁会使用这个功能", "duration": "10分钟"},
                    {"step": 2, "name": "定义用户目标", "description": "用户想达成什么目的", "duration": "10分钟"},
                    {"step": 3, "name": "描述用户价值", "description": "完成后对用户有什么好处", "duration": "10分钟"},
                    {"step": 4, "name": "编写验收标准", "description": "使用Given-When-Then格式定义完成条件", "duration": "15分钟", "format": "Given...When...Then..."},
                    {"step": 5, "name": "INVEST检查", "description": "检查是否符合INVEST原则", "duration": "5分钟"}
                ],
                "INVEST_checklist": [
                    "Independent: 故事是否独立于其他故事？",
                    "Negotiable: 细节是否可协商？",
                    "Valuable: 是否为用户或业务创造价值？",
                    "Estimable: 开发团队能否估算工作量？",
                    "Small: 是否能在1个迭代内完成？",
                    "Testable: 是否有明确的验收标准？"
                ],
                "pitfalls": [
                    {"pitfall": "用户故事过于庞大", "solution": "拆分到能在1-2天内完成"},
                    {"pitfall": "用户故事变成技术任务", "solution": "保持用户视角，不要混入实现细节"},
                    {"pitfall": "验收标准不明确", "solution": "使用Given-When-Then格式，确保可测试"},
                    {"pitfall": "忽略非功能性需求", "solution": "在验收标准中明确性能、安全等要求"}
                ],
                "related_templates": ["用户故事模板"],
                "related_concepts": ["用户故事", "验收标准", "INVEST"]
            }
        }
    },
    
    "req-analysis": {
        "practices": {
            "需求评审": {
                "description": "组织需求评审会议，确保需求质量",
                "duration": "1-2小时/评审",
                "inputs": ["PRD草稿", "原型", "用户调研材料"],
                "outputs": ["评审纪要", "修改清单", "评审结论"],
                "tools": ["飞书会议", "腾讯会议", "Miro", "ProcessOn"],
                "steps": [
                    {"step": 1, "name": "准备评审材料", "description": "提前发送PRD、原型等材料给评审人", "duration": "会前1天", "output": "评审材料包"},
                    {"step": 2, "name": "介绍背景和目标", "description": "产品经理介绍需求背景、业务目标", "duration": "10-15分钟"},
                    {"step": 3, "name": "逐条评审功能需求", "description": "开发、设计、测试等逐条讨论功能点", "duration": "60-90分钟", "checkpoints": ["功能描述是否清晰", "是否有歧义", "技术可行性", "遗漏的场景"]},
                    {"step": 4, "name": "评审验收标准", "description": "确保每个功能都有可测试的验收标准", "duration": "20-30分钟"},
                    {"step": 5, "name": "记录问题和结论", "description": "记录需要修改的问题，确定评审结论", "duration": "10-15分钟", "output": "评审纪要"}
                ],
                "pitfalls": [
                    {"pitfall": "评审变成一言堂", "solution": "鼓励所有参与者发言，关注不同视角"},
                    {"pitfall": "评审时间过长", "solution": "控制每个议题时间，超时移到后续讨论"},
                    {"pitfall": "问题无人跟进", "solution": "明确责任人、完成时间，会后跟踪"},
                    {"pitfall": "评审准备不足", "solution": "提前发送材料，要求评审人预读"}
                ],
                "related_concepts": ["PRD", "验收标准", "评审检查清单"]
            },
            
            "用户访谈": {
                "description": "通过访谈收集用户需求和反馈",
                "duration": "2-3人日（含准备和总结）",
                "inputs": ["访谈提纲", "用户名单", "背景资料"],
                "outputs": ["访谈记录", "需求清单", "访谈报告"],
                "tools": ["腾讯会议", "飞书", "Notion", "讯飞听见"],
                "steps": [
                    {"step": 1, "name": "准备访谈", "description": "确定访谈对象、准备访谈提纲", "duration": "2-4小时", "output": "访谈提纲(8-12个问题)"},
                    {"step": 2, "name": "进行访谈", "description": "按提纲访谈，控制节奏，鼓励受访者表达", "duration": "45-60分钟/人", "tips": ["多问开放式问题", "追问细节", "记录非语言信息"]},
                    {"step": 3, "name": "整理访谈记录", "description": "转录录音，提炼关键信息和需求", "duration": "1-2小时/人", "output": "访谈纪要"},
                    {"step": 4, "name": "分析总结", "description": "归类需求，识别模式和洞察", "duration": "4-8小时", "output": "需求分析报告"}
                ],
                "question_templates": [
                    "请介绍一下您的工作内容？",
                    "您现在面临的最大挑战是什么？",
                    "您目前是如何解决这个问题的？",
                    "对您来说，一个理想的解决方案是什么样的？",
                    "您现在使用的工具/方法有什么不满意的地方？"
                ],
                "pitfalls": [
                    {"pitfall": "问引导性问题", "solution": "使用开放式问题，不预设答案"},
                    {"pitfall": "只访谈少量用户就下结论", "solution": "每个角色至少访谈5-8人"},
                    {"pitfall": "访谈后不总结", "solution": "48小时内完成访谈记录和分析"}
                ],
                "related_concepts": ["用户画像", "用户场景", "需求获取"]
            }
        }
    }
}


def add_structured_practices():
    """添加可执行实践库到知识图谱"""
    print("="*60)
    print("P1-6: 实践可执行化")
    print("="*60)
    
    # 加载图谱
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 添加实践库
    graph['entities']['structured_practices'] = STRUCTURED_PRACTICES
    
    # 统计
    total_practices = 0
    for cat_id, cat_data in STRUCTURED_PRACTICES.items():
        if cat_id != 'meta' and 'practices' in cat_data:
            total_practices += len(cat_data['practices'])
    
    # 保存
    graph['last_updated'] = __import__('datetime').datetime.now().isoformat()
    graph['structured_practices_added_at'] = __import__('datetime').datetime.now().isoformat()
    graph['structured_practices_note'] = 'P1-6: 添加可执行实践库'
    
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 可执行实践库已添加!")
    print(f"\n📊 统计:")
    for cat_id, cat_data in STRUCTURED_PRACTICES.items():
        if cat_id != 'meta' and 'practices' in cat_data:
            practices = cat_data['practices']
            print(f"\n  📁 {cat_id}:")
            for practice_name, practice_info in practices.items():
                steps_count = len(practice_info.get('steps', []))
                pitfalls_count = len(practice_info.get('pitfalls', []))
                print(f"    📌 {practice_name}")
                print(f"       步骤: {steps_count}步 | 陷阱: {pitfalls_count}个 | 时长: {practice_info.get('duration', 'N/A')}")
    
    print(f"\n  总计: {total_practices} 个可执行实践")
    print(f"\n📁 保存到: {GRAPH_FILE}")
    
    return total_practices


if __name__ == "__main__":
    result = add_structured_practices()
    print(f"\n✅ 完成! 添加 {result} 个可执行实践")
