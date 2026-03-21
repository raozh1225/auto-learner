#!/usr/bin/env python3
"""
P1任务: 模板结构化
生成结构化模板，包含sections/example/checkpoints
"""

import json
import os
import sys

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from config import PATHS
SKILL_DIR = PATHS["skill_dir"]
TEMPLATES_DIR = os.path.join(SKILL_DIR, "templates")
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")


STRUCTURED_TEMPLATES = {
    "BRD文档模板": {
        "description": "商业需求文档模板，用于向决策层汇报项目价值和战略意义",
        "category": "规划文档",
        "sections": [
            {
                "name": "执行摘要",
                "description": "1页概括项目价值，建议使用金字塔结构",
                "required": True,
                "template": """## 执行摘要

### 一句话项目定义
[用一句话描述这个项目要做什么]

### 核心价值主张
- **用户价值**: [为用户解决什么问题]
- **商业价值**: [为公司带来什么收益]
- **战略意义**: [对整体布局有何意义]

### 关键数据指标
| 指标 | 当前值 | 目标值 | 提升幅度 |
|------|--------|--------|----------|
| [指标1] | [值] | [值] | [%] |
| [指标2] | [值] | [值] | [%] |
"""
            },
            {
                "name": "市场分析",
                "description": "目标市场规模和竞争分析，使用数据支撑决策",
                "required": True,
                "template": """## 市场分析

### 市场规模 (TAM/SAM/SOM)
- **TAM** (Total Addressable Market): [总可触达市场]
- **SAM** (Serviceable Addressable Market): [可服务市场]
- **SOM** (Serviceable Obtainable Market): [可获得市场]

### 竞品对比
| 维度 | 我方产品 | 竞品A | 竞品B | 竞品C |
|------|----------|-------|-------|-------|
| 核心功能 | [功能列表] | [功能列表] | [功能列表] | [功能列表] |
| 定价策略 | [价格] | [价格] | [价格] | [价格] |
| 用户评分 | [评分] | [评分] | [评分] | [评分] |
| 市场份额 | [%] | [%] | [%] | [%] |

### 差异化优势
1. [优势1]
2. [优势2]
3. [优势3]
"""
            },
            {
                "name": "用户分析",
                "description": "目标用户画像和核心需求",
                "required": True,
                "template": """## 用户分析

### 目标用户画像
**用户画像名称**: [如：企业决策者]

| 属性 | 描述 |
|------|------|
| 角色 | [职位/职能] |
| 行业 | [所在行业] |
| 规模 | [公司规模] |
| 核心目标 | [最想达成的目标] |
| 核心痛点 | [最大的困扰] |
| 决策周期 | [购买决策时长] |

### 用户旅程地图
```
认知 → 考虑 → 决策 → 使用 → 留存

[描述每个阶段用户的行为和触点]
```
"""
            },
            {
                "name": "解决方案",
                "description": "核心功能和解决方案概述",
                "required": True,
                "template": """## 解决方案

### 产品定位
[一句话描述产品的独特定位]

### 核心功能 (按优先级)
#### P0 - 必须上线
1. **[功能名称]**: [一句话描述解决问题]
2. **[功能名称]**: [一句话描述解决问题]
3. **[功能名称]**: [一句话描述解决问题]

#### P1 - 下版本迭代
1. **[功能名称]**: [描述]

#### P2 - 规划中
1. **[功能名称]**: [描述]
"""
            },
            {
                "name": "非功能需求",
                "description": "性能、安全、兼容性等技术要求",
                "required": False,
                "template": """## 非功能需求

### 性能要求
| 指标 | 要求值 | 备注 |
|------|--------|------|
| 响应时间 | <[X]秒 | P99 |
| 并发数 | [X]用户 | 峰值 |
| 系统可用性 | [99.X]% | 年度 |

### 安全要求
- 认证方式: [OAuth2/SSO/LDAP等]
- 数据加密: [传输/存储加密]
- 合规要求: [GDPR/等保三级等]

### 兼容性要求
- 浏览器: [Chrome/Firefox/Safari/Edge最新2个版本]
- 移动端: [iOS X+/Android X+]
"""
            },
            {
                "name": "里程碑计划",
                "description": "项目阶段划分和时间节点",
                "required": True,
                "template": """## 里程碑计划

### 项目阶段
| 阶段 | 时间 | 目标交付物 | 关键决策点 |
|------|------|-----------|-----------|
| M1 - 需求冻结 | [日期] | PRD已批准 | 需求评审通过 |
| M2 - MVP发布 | [日期] | P0功能上线 | 内部验收通过 |
| M3 - 正式发布 | [日期] | 全功能上线 | UAT通过 |
| M4 - 运营稳定 | [日期] | 指标达标 | 运营复盘 |

### 资源需求
| 角色 | 人数 | 工时 | 备注 |
|------|------|------|------|
| 产品经理 | [X] | [X]人月 | |
| UI设计师 | [X] | [X]人月 | |
| 前端开发 | [X] | [X]人月 | |
| 后端开发 | [X] | [X]人月 | |
| 测试工程师 | [X] | [X]人月 | |
"""
            },
            {
                "name": "ROI分析",
                "description": "投资回报分析",
                "required": True,
                "template": """## ROI分析

### 投入成本
| 成本项 | 金额(万元) | 说明 |
|--------|-----------|------|
| 开发成本 | [X] | 人力+基础设施 |
| 运营成本 | [X]/年 | 运维+客服 |
| 营销成本 | [X] | 推广费用 |
| **合计** | **[X]** | |

### 预期收益
| 收益项 | 金额(万元) | 计算依据 |
|--------|-----------|----------|
| 直接收入 | [X] | [计算逻辑] |
| 成本节约 | [X] | [计算逻辑] |
| 战略价值 | [X] | [定性描述] |
| **合计** | **[X]** | |

### 投资回报
- **ROI**: [(收益-成本)/成本] × 100% = [X]%
- **投资回收期**: [X]个月
- **盈亏平衡点**: [X]用户/X订单
"""
            },
            {
                "name": "风险与对策",
                "description": "项目风险识别和应对措施",
                "required": True,
                "template": """## 风险与对策

### 风险评估矩阵
| 风险项 | 发生概率 | 影响程度 | 风险等级 | 应对策略 |
|--------|----------|----------|----------|----------|
| [风险1] | 高/中/低 | 高/中/低 | 🔴🟡🟢 | [策略] |
| [风险2] | 高/中/低 | 高/中/低 | 🔴🟡🟢 | [策略] |
| [风险3] | 高/中/低 | 高/中/低 | 🔴🟡🟢 | [策略] |
"""
            }
        ],
        "checkpoints": [
            "执行摘要是否在1页内完成",
            "市场数据是否有来源支撑",
            "竞品对比是否客观真实",
            "用户画像是否有调研依据",
            "功能优先级是否经过评估",
            "ROI计算是否合理有据",
            "里程碑是否经过开发确认",
            "风险评估是否覆盖主要风险"
        ],
        "usage_guide": "适用于：立项汇报、战略评审、融资演示",
        "estimated_time": "3-5人日",
        "outputs": ["BRD文档v1.0.pdf", "竞品分析表.xlsx", "ROI测算表.xlsx"]
    },
    
    "PRD文档模板": {
        "description": "产品需求文档模板，用于指导开发团队实现功能",
        "category": "需求文档",
        "sections": [
            {
                "name": "产品概述",
                "description": "功能背景和目标",
                "required": True,
                "template": """## 产品概述

### 功能名称
[功能名称]

### 背景
[为什么要做这个功能，解决什么问题]

### 目标
- **业务目标**: [达成的业务指标]
- **用户目标**: [解决的用户问题]
- **技术目标**: [如需技术改进]

### 成功标准
| 指标 | 目标值 | 衡量方式 |
|------|--------|----------|
| [KPI1] | [值] | [埋点/后台] |
| [KPI2] | [值] | [埋点/后台] |
"""
            },
            {
                "name": "用户故事地图",
                "description": "用户操作流程梳理",
                "required": True,
                "template": """## 用户故事地图

### 用户角色
| 角色 | 描述 | 使用频率 |
|------|------|----------|
| [角色1] | [描述] | [高/中/低] |
| [角色2] | [描述] | [高/中/低] |

### 用户流程
```
[流程名称]

步骤1: [动作] → [系统响应]
步骤2: [动作] → [系统响应]
步骤3: [动作] → [系统响应]

分支流程:
- [条件A]: [处理方式]
- [条件B]: [处理方式]

异常流程:
- [异常情况]: [处理方式]
```
"""
            },
            {
                "name": "功能详细设计",
                "description": "功能具体需求描述",
                "required": True,
                "template": """## 功能详细设计

### 功能1: [功能名称]

#### 功能描述
[详细描述功能要做什么]

#### 页面原型
> [原型链接] 或 [在此描述界面布局]

#### 交互说明
| 操作 | 系统响应 |
|------|----------|
| [操作1] | [响应1] |
| [操作2] | [响应2] |

#### 字段说明
| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| [字段1] | [类型] | 是/否 | [说明] |

#### 规则说明
1. [业务规则1]
2. [业务规则2]
3. [边界条件]

---
### 功能2: [功能名称]
[同上结构]
"""
            },
            {
                "name": "验收标准",
                "description": "功能验收条件",
                "required": True,
                "template": """## 验收标准

### 功能1验收标准
**Given** [前置条件]
**When** [执行操作]
**Then** [预期结果]

#### 正向场景
- ✅ [场景1]: [Given...When...Then...]
- ✅ [场景2]: [Given...When...Then...]

#### 分支场景
- 🔄 [场景3]: [Given...When...Then...]

#### 异常场景
- ❌ [场景4]: [Given...When...Then...]

### 功能2验收标准
[同上结构]
"""
            },
            {
                "name": "依赖说明",
                "description": "与其他功能的依赖关系",
                "required": False,
                "template": """## 依赖说明

### 前置依赖
| 依赖项 | 类型 | 完成时间 | 负责人 |
|--------|------|----------|--------|
| [依赖1] | 功能/接口/数据 | [日期] | [姓名] |

### 被依赖项
| 被依赖项 | 依赖方 | 交付时间 |
|----------|--------|----------|
| [功能X] | 本功能 | [日期] |

### 数据依赖
| 数据源 | 用途 | 更新频率 |
|--------|------|----------|
| [表/接口] | [用途] | [频率] |
"""
            },
            {
                "name": "非功能需求",
                "description": "性能和约束要求",
                "required": False,
                "template": """## 非功能需求

### 性能要求
- 页面加载时间: <[X]秒
- 接口响应时间: <[X]毫秒 (P99)
- 并发支持: [X]用户

### 安全要求
- 权限控制: [描述]
- 数据权限: [描述]
- 敏感数据: [描述]

### 兼容性
- 浏览器: [范围]
- 移动端: [范围]
"""
            }
        ],
        "checkpoints": [
            "每个功能是否有对应验收标准",
            "验收标准是否可测试",
            "原型是否覆盖所有流程",
            "字段说明是否完整",
            "边界条件是否覆盖",
            "异常处理是否明确"
        ],
        "usage_guide": "适用于：需求评审、开发实现、测试用例编写",
        "estimated_time": "1-2人日/功能模块"
    },
    
    "用户故事模板": {
        "description": "标准用户故事格式，符合INVEST原则",
        "category": "需求文档",
        "sections": [],
        "template": """## 用户故事

### 格式
```
作为 <角色>，
我想要 <功能>，
以便 <价值/收益>
```

### 示例
```
作为 [用户角色]，
我想要 [功能描述]，
以便 [解决什么问题/获得什么收益]
```

### 验收标准 (Given-When-Then)

**正向流程:**
```
Given [前置条件 - 登录状态、数据状态]
When [执行操作]
Then [预期结果1]
And [预期结果2]
```

**分支流程:**
```
Given [分支条件]
When [操作]
Then [结果]
```

**异常流程:**
```
Given [异常条件]
When [操作]
Then [系统响应 - 提示/跳转/阻止]
```

### INVEST检查
- [ ] Independent (独立): 故事是否独立于其他故事
- [ ] Negotiable (可协商): 细节是否可与开发讨论
- [ ] Valuable (有价值): 是否为用户创造价值
- [ ] Estimable (可估算): 开发团队能否估算工作量
- [ ] Small (小): 是否能在1个迭代完成
- [ ] Testable (可测试): 是否有明确验收标准

### 相关信息
- **故事点**: [估算值]
- **优先级**: [P0/P1/P2]
- **迭代**: [计划迭代号]
- **依赖**: [依赖的其他故事]
""",
        "checkpoints": [
            "是否符合用户视角（作为...我想要...）",
            "是否包含用户价值",
            "是否可独立实现",
            "是否可在一个迭代完成",
            "验收标准是否可测试"
        ],
        "usage_guide": "适用于：敏捷开发、Sprint规划"
    },
    
    "用户画像模板": {
        "description": "用户画像卡片，描述目标用户特征",
        "category": "用户研究",
        "sections": [],
        "template": """# 用户画像: [画像名称/代号]

## 基本信息
| 属性 | 内容 |
|------|------|
| 姓名/代号 | [如：张经理] |
| 年龄 | [岁] |
| 职业/职位 | [职位] |
| 所在行业 | [行业] |
| 城市 | [城市] |
| 收入水平 | [范围] |
| 学历背景 | [学历] |

## 用户目标
### 核心目标 (最想达成)
1. [目标1]
2. [目标2]
3. [目标3]

### 次要目标
- [目标]

## 痛点与挑战
### 最大痛点
[描述当前最大的困扰]

### 其他痛点
1. [痛点1]
2. [痛点2]
3. [痛点3]

## 行为特征
| 属性 | 内容 |
|------|------|
| 使用频率 | [高/中/低] |
| 主要使用场景 | [场景描述] |
| 偏好渠道 | [线上/线下/APP/PC] |
| 决策方式 | [个人/团队] |
| 决策周期 | [时长] |

## 触点与渠道
### 主要触点
- [触点1]
- [触点2]

### 偏好沟通方式
[方式]

## 需求优先级
| 需求 | 优先级 | 紧迫度 |
|------|--------|--------|
| [需求1] | P0 | 高 |
| [需求2] | P1 | 中 |

## 引用来源
- [访谈记录链接]
- [调研问卷链接]
- [行为数据来源]
""",
        "checkpoints": [
            "画像是否有真实数据支撑",
            "目标和痛点是否具体",
            "行为特征是否可指导产品设计"
        ],
        "usage_guide": "适用于：需求分析、功能设计、运营策略"
    },
    
    "Product Roadmap模板": {
        "description": "产品路线图，规划产品长期发展方向",
        "category": "规划文档",
        "sections": [],
        "template": """# 产品路线图: [产品名称] [年度]

## 战略目标
### 年度OKR
- **O1**: [Objective 1]
  - KR1: [Key Result]
  - KR2: [Key Result]
  - KR3: [Key Result]

- **O2**: [Objective 2]
  - KR1: [Key Result]
  - KR2: [Key Result]

## 路线图视图

### Now / Next / Later 格式

#### Now (当前季度)
| 主题 | 关键举措 | 交付时间 | 负责人 |
|------|----------|----------|--------|
| [主题1] | [举措描述] | [日期] | [姓名] |
| [主题2] | [举措描述] | [日期] | [姓名] |

#### Next (下季度)
| 主题 | 关键举措 | 交付时间 | 负责人 |
|------|----------|----------|--------|
| [主题1] | [举措描述] | [日期] | [姓名] |

#### Later (半年后)
| 主题 | 关键举措 | 交付时间 | 负责人 |
|------|----------|----------|--------|
| [主题1] | [举措描述] | [日期] | [姓名] |

### Timeline 格式

```
Q1        Q2        Q3        Q4
|----------|----------|----------|
|----M1----|
          |----M2----|
                    |----M3----|
                              |----M4----|
```

| 里程碑 | Q1 | Q2 | Q3 | Q4 |
|--------|----|----|----|----|
| M1: MVP发布 | ████ | | | |
| M2: 核心功能 | | ████ | | |
| M3: 扩展功能 | | | ████ | |
| M4: 生态建设 | | | | ████ |

## 主题与举措

### 主题1: [主题名称]
- **目标**: [达成什么]
- **关键举措**:
  1. [举措1]
  2. [举措2]
- **成功指标**: [如何衡量]

### 主题2: [主题名称]
[同上结构]

## 资源需求
| 资源类型 | Q1 | Q2 | Q3 | Q4 |
|----------|----|----|----|----|
| 产品经理 | [X]人 | [X]人 | [X]人 | [X]人 |
| 开发 | [X]人 | [X]人 | [X]人 | [X]人 |
| 设计 | [X]人 | [X]人 | [X]人 | [X]人 |

## 风险与假设
| 风险/假设 | 影响 | 应对措施 |
|-----------|------|----------|
| [风险1] | 高/中/低 | [措施] |
| [假设1] | 高/中/低 | [验证方式] |

## 更新记录
| 日期 | 版本 | 更新内容 | 更新人 |
|------|------|----------|--------|
| [日期] | v1.0 | [内容] | [姓名] |
""",
        "checkpoints": [
            "路线图是否与OKR对齐",
            "时间线是否合理可行",
            "资源需求是否明确",
            "风险假设是否识别"
        ],
        "usage_guide": "适用于：年度规划、战略对齐、干系人沟通",
        "update_frequency": "季度更新"
    }
}


def create_templates():
    """生成模板文件和更新图谱"""
    print("="*60)
    print("P1-4: 模板结构化")
    print("="*60)
    
    # 创建模板目录
    os.makedirs(TEMPLATES_DIR, exist_ok=True)
    
    # 生成模板文件
    template_files = []
    for name, template in STRUCTURED_TEMPLATES.items():
        filename = f"{name.replace(' ', '-')}.md"
        filepath = os.path.join(TEMPLATES_DIR, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"# {name}\n\n")
            f.write(f"## 描述\n{template.get('description', '')}\n\n")
            
            if template.get('sections'):
                f.write("## 文档结构\n\n")
                for i, section in enumerate(template['sections'], 1):
                    required_mark = "✅" if section.get('required') else "⭕"
                    f.write(f"### {i}. {section['name']} {required_mark}\n")
                    f.write(f"*{section.get('description', '')}*\n\n")
                    
                    if section.get('template'):
                        f.write("```\n")
                        f.write(section['template'])
                        f.write("\n```\n\n")
            else:
                f.write("## 模板内容\n\n")
                f.write("```\n")
                f.write(template.get('template', ''))
                f.write("\n```\n\n")
            
            if template.get('checkpoints'):
                f.write("## 质检检查点\n\n")
                for i, cp in enumerate(template['checkpoints'], 1):
                    f.write(f"{i}. [ ] {cp}\n")
                f.write("\n")
            
            if template.get('usage_guide'):
                f.write(f"## 使用说明\n**适用场景**: {template['usage_guide']}\n\n")
            
            if template.get('estimated_time'):
                f.write(f"**预计耗时**: {template['estimated_time']}\n\n")
        
        template_files.append({
            "name": name,
            "filename": filename,
            "filepath": filepath,
            "category": template.get('category', ''),
            "description": template.get('description', '')
        })
        
        print(f"  ✅ {name} → {filename}")
    
    # 更新knowledge_graph.json
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 添加结构化模板
    if 'entities' not in graph:
        graph['entities'] = {}
    
    structured_templates = []
    for name, template in STRUCTURED_TEMPLATES.items():
        structured_templates.append({
            "name": name,
            "category": template.get('category', ''),
            "description": template.get('description', ''),
            "sections_count": len(template.get('sections', [])),
            "checkpoints": template.get('checkpoints', []),
            "filename": f"{name.replace(' ', '-')}.md",
            "usage_guide": template.get('usage_guide', ''),
            "estimated_time": template.get('estimated_time', '')
        })
    
    graph['entities']['structured_templates'] = structured_templates
    
    graph['templates_added_at'] = __import__('datetime').datetime.now().isoformat()
    graph['templates_note'] = 'P1-4: 添加结构化模板'
    
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n{'='*60}")
    print(f"✅ 模板结构化完成!")
    print(f"{'='*60}")
    print(f"  生成模板文件: {len(template_files)}")
    print(f"  模板目录: {TEMPLATES_DIR}")
    print(f"\n📋 模板列表:")
    for tf in template_files:
        print(f"  - {tf['name']} ({tf['category']})")
    
    return template_files


if __name__ == "__main__":
    result = create_templates()
    print(f"\n✅ 完成! 生成 {len(result)} 个结构化模板")
