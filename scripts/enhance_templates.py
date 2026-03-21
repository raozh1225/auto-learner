#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强产品规划知识图谱 - 添加资深产品规划师级别的结构化模板
"""
import sys
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import json
import os

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
# 向上两级目录: scripts -> auto-learner -> workspace
WORKSPACE = os.path.dirname(os.path.dirname(SKILL_DIR))
GRAPH_FILE = os.path.join(WORKSPACE, "auto-learner", "references", "knowledge_graph.json")

# 资深产品规划师级别的结构化模板
ENHANCED_STRUCTURED_TEMPLATES = [
    # 1. 用户画像模板 (增强版)
    {
        "name": "用户画像模板",
        "category": "用户研究",
        "description": "详细用户画像卡片，包含人口特征、行为习惯、痛点场景等完整要素",
        "sections_count": 5,
        "checkpoints": [
            "画像是否有真实数据支撑(调研样本≥100)",
            "目标和痛点是否具体量化",
            "行为特征是否可指导产品设计",
            "使用场景是否覆盖主路径和边缘场景",
            "技术能力分级是否合理"
        ],
        "sections": [
            {
                "name": "基本信息",
                "fields": ["姓名(虚拟)", "年龄范围", "职业类型", "年收入", "地区分布", "教育背景"]
            },
            {
                "name": "投资特征",
                "fields": ["持仓金额", "持仓数量", "交易风格(短线/中线/长线)", "主要关注(板块/个股/宏观)", "投资经验年限"]
            },
            {
                "name": "使用习惯",
                "fields": ["使用时段(早/午/晚)", "使用时长(分钟/次)", "使用设备(PC/手机/平板)", "典型场景(上班/盯盘/通勤)"]
            },
            {
                "name": "痛点分析",
                "fields": ["核心痛点1(具体描述)", "核心痛点2(具体描述)", "当前解决方案", "未满足需求"]
            },
            {
                "name": "技术能力",
                "fields": ["APP使用熟练度(1-5)", "量化工具使用(会/不会)", "编程能力(有/无)", "数据分析能力(强/中/弱)"]
            }
        ],
        "filename": "用户画像模板.md",
        "usage_guide": "适用于：需求分析、功能设计、用户运营、精准营销",
        "estimated_time": "1-2人日/画像",
        "example": {
            "name": "李明",
            "age_range": "30-40岁",
            "occupation": "IT工程师",
            "income": "30-50万/年",
            "investment_style": "中线持有，持仓3-5只，偏好科技股",
            "pain_point": "上班期间无法盯盘，经常错过重要新闻导致持仓股下跌"
        }
    },
    
    # 2. 竞品分析模板 (增强版)
    {
        "name": "竞品分析模板",
        "category": "市场分析",
        "description": "深度竞品分析，包含对比矩阵、SWOT、市场份额等完整要素",
        "sections_count": 4,
        "checkpoints": [
            "竞品对比矩阵是否覆盖核心功能",
            "SWOT分析是否客观真实",
            "市场份额数据是否有来源",
            "差异化策略是否可行"
        ],
        "sections": [
            {
                "name": "竞品对比矩阵",
                "fields": ["功能对比", "用户体验对比", "定价对比", "技术架构对比", "市场份额对比"]
            },
            {
                "name": "SWOT分析",
                "fields": ["Strengths(优势)", "Weaknesses(劣势)", "Opportunities(机会)", "Threats(威胁)"]
            },
            {
                "name": "市场份额",
                "fields": ["估计用户数", "市场占有率", "年增长率", "数据来源", "统计时间"]
            },
            {
                "name": "差异化策略",
                "fields": ["差异化定位", "竞争优势", "进入壁垒", "潜在风险"]
            }
        ],
        "filename": "竞品分析模板.md",
        "usage_guide": "适用于：市场分析、战略规划、产品定位、竞争策略",
        "estimated_time": "2-3人日/竞品"
    },
    
    # 3. OKR SMART模板 (增强版)
    {
        "name": "OKR模板",
        "category": "目标管理",
        "description": "SMART原则的OKR模板，包含目标、关键结果、衡量方式、基线数据",
        "sections_count": 3,
        "checkpoints": [
            "Objective是否符合SMART原则",
            "Key Results是否可量化可追踪",
            "衡量方式是否明确可操作",
            "是否有基线数据和目标值对比"
        ],
        "sections": [
            {
                "name": "Objective",
                "fields": ["定性目标描述", "支撑战略", "责任团队", "截止日期"]
            },
            {
                "name": "Key Results",
                "fields": ["可量化结果", "衡量方式", "目标值", "当前基线", "截止日期", "责任人"]
            },
            {
                "name": "Initiatives",
                "fields": ["关键举措1", "关键举措2", "资源需求", "依赖关系"]
            }
        ],
        "filename": "OKR模板.md",
        "usage_guide": "适用于：季度规划、团队对齐、绩效评估",
        "estimated_time": "0.5人日/OKR",
        "format_example": """
| KR | 描述 | 衡量方式 | 目标值 | 当前基线 | 截止日期 |
|----|------|----------|--------|----------|----------|
| KR1 | 系统可用性≥99% | 监控告警统计 | 99% | 95% | Q1末 |
| KR2 | 情感分析准确率≥80% | 抽样验证 | 80% | 65% | Q2末 |
"""
    },
    
    # 4. 商业模式画布模板
    {
        "name": "商业模式画布模板",
        "category": "战略规划",
        "description": "九宫格商业模式画布，完整描述商业模式各要素",
        "sections_count": 9,
        "checkpoints": [
            "价值主张是否清晰独特",
            "客户关系是否可持续",
            "收入来源是否可持续",
            "成本结构是否合理"
        ],
        "sections": [
            {"name": "价值主张", "description": "为客户解决什么问题/创造什么价值"},
            {"name": "客户细分", "description": "主要客户、次要客户"},
            {"name": "渠道", "description": "线上/线下渠道，渠道成本"},
            {"name": "客户关系", "description": "自助服务/专属服务/社区"},
            {"name": "收入来源", "description": "定价模式、收入占比"},
            {"name": "核心资源", "description": "技术/数据/人力/品牌"},
            {"name": "关键活动", "description": "核心业务活动"},
            {"name": "关键合作", "description": "合作伙伴、生态"},
            {"name": "成本结构", "description": "固定成本/可变成本占比"}
        ],
        "filename": "商业模式画布模板.md",
        "usage_guide": "适用于：商业模式设计、投资人沟通、战略评审",
        "estimated_time": "1人日"
    },
    
    # 5. 用户故事 Given-When-Then模板
    {
        "name": "用户故事GivenWhenThen模板",
        "category": "需求文档",
        "description": "标准用户故事格式，包含INVEST原则和Given-When-Then验收标准",
        "sections_count": 4,
        "checkpoints": [
            "是否符合用户视角(作为...我想要...以便...)",
            "是否包含用户价值",
            "验收标准是否使用Given-When-Then格式",
            "验收标准是否可测试"
        ],
        "format": """
### 用户故事格式
作为 [角色]，我想要 [功能]，以便 [价值]。

### 验收标准 (Given-When-Then)
```
Given [前置条件]
When [触发动作]
Then [预期结果1]
And [预期结果2]
```

### Examples
```
Given [测试数据/场景]
When [执行操作]
Then [验证结果]
```
""",
        "filename": "用户故事GivenWhenThen模板.md",
        "usage_guide": "适用于：敏捷开发、Sprint规划、验收标准编写",
        "estimated_time": "0.5人日/用户故事",
        "example": """
作为 散户投资者
我想要 收到持仓股相关新闻的实时告警
以便 在第一时间做出交易决策

Given 用户已设置持仓股"贵州茅台"的告警
When 系统检测到贵州茅台相关新闻发布
Then 在1分钟内发送微信推送通知给用户
And 通知内容包含新闻标题和情感分析结果
"""
    },
    
    # 6. 产品规划文档模板 (增强版)
    {
        "name": "产品规划文档模板",
        "category": "规划文档",
        "description": "完整产品规划文档，包含市场分析、用户画像、竞品分析、功能规划、OKR、资源需求、风险评估",
        "sections_count": 10,
        "checkpoints": [
            "用户画像是否有数据支撑",
            "竞品分析是否客观真实",
            "功能规划是否有优先级",
            "OKR是否SMART",
            "资源需求是否详细",
            "风险评估是否覆盖主要风险"
        ],
        "sections": [
            {"name": "产品概述", "description": "愿景、核心价值、差异化定位"},
            {"name": "市场分析", "description": "市场规模、增长率、目标用户"},
            {"name": "用户画像", "description": "至少3个用户画像"},
            {"name": "竞品分析", "description": "对比矩阵、SWOT、差异化策略"},
            {"name": "功能规划", "description": "MVP、增强版、高级功能"},
            {"name": "技术架构", "description": "系统架构、技术选型"},
            {"name": "OKR设定", "description": "季度OKR SMART格式"},
            {"name": "里程碑计划", "description": "时间线、交付物"},
            {"name": "资源需求", "description": "团队配置、成本预算"},
            {"name": "风险评估", "description": "风险识别、应对措施"}
        ],
        "filename": "产品规划文档模板.md",
        "usage_guide": "适用于：产品立项、战略评审、资源申请",
        "estimated_time": "5-10人日"
    },
    
    # 7. 财务预测模板
    {
        "name": "财务预测模板",
        "category": "商业分析",
        "description": "SaaS产品财务预测，包含收入、成本、现金流、盈亏平衡分析",
        "sections_count": 5,
        "checkpoints": [
            "收入假设是否有依据",
            "成本分类是否完整",
            "现金流预测是否覆盖12个月",
            "盈亏平衡点计算是否正确"
        ],
        "sections": [
            {"name": "收入模型", "description": "用户数、转化率、客单价、收入预测"},
            {"name": "成本预算", "description": "人力、云服务、推广、其他"},
            {"name": "现金流预测", "description": "月度现金流、累计现金流"},
            {"name": "单位经济模型", "description": "CAC、LTV、LTV/CAC、回收周期"},
            {"name": "关键假设", "description": "所有财务预测的假设条件"}
        ],
        "filename": "财务预测模板.md",
        "usage_guide": "适用于：融资、战略评审、预算审批",
        "estimated_time": "2-3人日"
    },
    
    # 8. 用户调研报告模板
    {
        "name": "用户调研报告模板",
        "category": "用户研究",
        "description": "完整的用户调研报告模板，包含调研方法、样本分析、结论建议",
        "sections_count": 6,
        "checkpoints": [
            "调研方法是否科学",
            "样本量是否具有统计意义",
            "数据来源是否可靠",
            "结论是否有数据支撑"
        ],
        "sections": [
            {"name": "调研概况", "description": "调研时间、方式、样本量、置信度"},
            {"name": "调研方法", "description": "问卷/访谈/观察/数据分析"},
            {"name": "样本分析", "description": "用户特征分布、细分群组"},
            {"name": "主要发现", "description": "需求、痛点、行为模式"},
            {"name": "数据统计", "description": "关键指标数据、交叉分析"},
            {"name": "结论建议", "description": "洞察、产品建议、后续行动"}
        ],
        "filename": "用户调研报告模板.md",
        "usage_guide": "适用于：需求论证、产品决策、战略规划",
        "estimated_time": "3-5人日"
    }
]

def update_knowledge_graph():
    """更新知识图谱，添加增强的模板"""
    
    # 读取现有知识图谱
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 获取现有的structured_templates
    existing_templates = graph.get('entities', {}).get('structured_templates', [])
    existing_names = [t['name'] for t in existing_templates]
    
    # 添加新的增强模板(避免重复)
    for template in ENHANCED_STRUCTURED_TEMPLATES:
        if template['name'] not in existing_names:
            existing_templates.append(template)
    
    # 更新知识图谱
    graph['entities']['structured_templates'] = existing_templates
    
    # 增强product-planning分类的模板
    if 'product-planning' in graph.get('categories', {}):
        pp = graph['categories']['product-planning']
        topics = pp.get('topics', [])
        
        # 更新现有主题
        for topic in topics:
            if 'templates' in topic:
                # 添加新的模板名称
                new_templates = [
                    '用户画像模板',
                    '竞品分析模板',
                    'OKR模板',
                    '商业模式画布模板',
                    '用户故事GivenWhenThen模板',
                    '产品规划文档模板',
                    '财务预测模板',
                    '用户调研报告模板'
                ]
                for nt in new_templates:
                    if nt not in topic['templates']:
                        topic['templates'].append(nt)
    
    # 保存更新后的知识图谱
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print("[OK] Knowledge graph updated")
    print(f"   - New structured templates: {len(ENHANCED_STRUCTURED_TEMPLATES)}")
    print(f"   - Total templates: {len(existing_templates)}")

if __name__ == '__main__':
    update_knowledge_graph()
