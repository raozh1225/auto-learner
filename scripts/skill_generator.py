#!/usr/bin/env python3
"""
Skill Generator - Skill 生成器
基于知识图谱自动生成专业 Skill
"""

import json
import os
import sys
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")
WORKSPACE = os.path.dirname(SKILL_DIR)
OUTPUT_DIR = os.path.join(SKILL_DIR, "output")
SKILLS_OUTPUT_DIR = os.path.join(WORKSPACE, "skills")
TEMPLATES_DIR = os.path.join(SKILL_DIR, "templates")


CATEGORY_METADATA = {
    "product-planning": {
        "name": "产品规划",
        "emoji": "📊",
        "description": "产品路线图制定、OKR设定、MVP定义、立项评审",
        "capabilities": [
            "产品愿景与战略制定",
            "产品路线图规划",
            "OKR目标设定",
            "MVP定义与验证",
            "立项评审支持",
            "产品规划文档生成"
        ],
        "workflow": [
            ("市场分析", ["收集市场数据", "竞品分析", "用户调研", "识别机会点"]),
            ("愿景设定", ["明确产品愿景", "设定战略目标", "定义成功指标"]),
            ("路线图规划", ["识别关键里程碑", "排定功能优先级", "评估资源需求"]),
            ("立项评审", ["准备BRD文档", "组织评审会议", "获取决策层批准"])
        ]
    },
    "req-analysis": {
        "name": "需求分析",
        "emoji": "📋",
        "description": "需求收集、PRD编写、用户故事映射、验收标准设计",
        "capabilities": [
            "需求调研与分析",
            "PRD文档编写",
            "用户故事映射",
            "验收标准设计",
            "需求优先级排序",
            "需求评审支持"
        ],
        "workflow": [
            ("需求收集", ["用户访谈", "问卷调查", "数据分析", "竞品参考"]),
            ("需求分析", ["功能分解", "识别非功能需求", "确定约束条件"]),
            ("文档编写", ["编写PRD", "绘制原型", "定义验收标准"]),
            ("评审确认", ["内部评审", "客户确认", "文档归档"])
        ]
    },
    "api-design": {
        "name": "API设计",
        "emoji": "🔌",
        "description": "RESTful API设计、接口规范、版本管理、文档生成",
        "capabilities": [
            "RESTful API设计",
            "GraphQL接口设计",
            "接口文档编写",
            "API版本管理",
            "错误码规范",
            "安全策略设计"
        ],
        "workflow": [
            ("接口规划", ["识别资源", "定义操作", "设计URI"]),
            ("规格设计", ["选择HTTP方法", "设计请求响应格式", "定义错误码"]),
            ("安全设计", ["认证授权策略", "限流策略", "数据加密"]),
            ("文档编写", ["API文档", "SDK文档", "示例代码"])
        ]
    },
    "ui-design": {
        "name": "UI设计",
        "emoji": "🎨",
        "description": "原型设计、交互规范、UI组件库、设计系统",
        "capabilities": [
            "低保真原型设计",
            "高保真原型设计",
            "交互流程设计",
            "UI规范制定",
            "组件库建设",
            "设计稿评审"
        ],
        "workflow": [
            ("需求理解", ["理解业务需求", "分析用户场景", "梳理信息架构"]),
            ("原型设计", ["绘制线框图", "定义交互逻辑", "输出原型稿"]),
            ("视觉设计", ["定义视觉风格", "设计UI组件", "输出设计稿"]),
            ("评审交付", ["内部评审", "客户确认", "设计标注"])
        ]
    },
    "testing": {
        "name": "测试",
        "emoji": "🧪",
        "description": "测试策略、用例设计、自动化测试、质量保障",
        "capabilities": [
            "测试策略制定",
            "测试用例设计",
            "自动化测试开发",
            "性能测试实施",
            "安全测试执行",
            "测试报告编写"
        ],
        "workflow": [
            ("测试计划", ["分析需求", "制定策略", "估算工时"]),
            ("用例设计", ["功能分解", "设计用例", "评审用例"]),
            ("测试执行", ["环境搭建", "执行测试", "记录缺陷"]),
            ("测试总结", ["统计分析", "编写报告", "复盘改进"])
        ]
    },
    "frontend-dev": {
        "name": "前端开发",
        "emoji": "🖥️",
        "description": "前端架构、组件开发、性能优化、工程化",
        "capabilities": [
            "前端架构设计",
            "组件开发",
            "状态管理",
            "性能优化",
            "工程化建设",
            "开发规范制定"
        ],
        "workflow": [
            ("技术方案", ["技术选型", "架构设计", "制定规范"]),
            ("组件开发", ["基础组件", "业务组件", "工具函数"]),
            ("集成测试", ["单元测试", "集成测试", "E2E测试"]),
            ("发布上线", ["构建优化", "部署配置", "监控告警"])
        ]
    },
    "backend-dev": {
        "name": "后端开发",
        "emoji": "⚙️",
        "description": "服务架构、业务开发、接口实现、性能调优",
        "capabilities": [
            "服务端架构设计",
            "业务逻辑开发",
            "数据库设计",
            "接口实现",
            "性能优化",
            "日志监控"
        ],
        "workflow": [
            ("方案设计", ["需求分析", "架构设计", "接口定义"]),
            ("编码实现", ["基础框架", "业务代码", "单元测试"]),
            ("测试验证", ["接口测试", "性能测试", "安全测试"]),
            ("部署运维", ["环境部署", "监控告警", "日志分析"])
        ]
    },
    "tech-architecture": {
        "name": "技术架构",
        "emoji": "🏗️",
        "description": "架构设计、技术选型、性能优化、可靠性设计",
        "capabilities": [
            "系统架构设计",
            "技术选型评估",
            "性能容量规划",
            "高可用设计",
            "安全架构",
            "技术债务管理"
        ],
        "workflow": [
            ("需求分析", ["业务需求", "性能要求", "扩展性需求"]),
            ("架构设计", ["整体架构", "核心模块", "数据架构"]),
            ("技术验证", ["POC验证", "性能测试", "安全评估"]),
            ("架构评审", ["团队评审", "专家评审", "决策确认"])
        ]
    },
    "database": {
        "name": "数据库",
        "emoji": "🗄️",
        "description": "数据库设计、SQL优化、数据迁移、备份恢复",
        "capabilities": [
            "数据库建模",
            "SQL优化",
            "索引设计",
            "数据迁移",
            "备份恢复",
            "监控告警"
        ],
        "workflow": [
            ("需求分析", ["数据需求", "性能要求", "安全要求"]),
            ("数据建模", ["概念模型", "逻辑模型", "物理模型"]),
            ("实施部署", ["DDL编写", "数据迁移", "权限配置"]),
            ("运维优化", ["性能监控", "SQL优化", "容量规划"])
        ]
    },
    "devops": {
        "name": "DevOps",
        "emoji": "🚀",
        "description": "CI/CD流水线、容器化、自动化部署、监控告警",
        "capabilities": [
            "CI/CD流水线搭建",
            "容器编排",
            "自动化部署",
            "环境管理",
            "监控告警",
            "日志收集"
        ],
        "workflow": [
            ("环境规划", ["环境定义", "资源配置", "权限设计"]),
            ("流水线建设", ["代码检查", "构建打包", "测试执行", "部署发布"]),
            ("容器化", ["Dockerfile", "镜像仓库", "编排配置"]),
            ("监控运维", ["指标监控", "日志收集", "告警配置"])
        ]
    },
    "release": {
        "name": "发布管理",
        "emoji": "📦",
        "description": "灰度发布、A/B测试、版本管理、回滚策略",
        "capabilities": [
            "发布计划制定",
            "灰度发布实施",
            "A/B测试执行",
            "版本管理",
            "回滚策略",
            "发布后验证"
        ],
        "workflow": [
            ("发布准备", ["版本规划", "变更评审", "回滚预案"]),
            ("灰度发布", ["小流量验证", "扩大流量", "全量发布"]),
            ("A/B测试", ["方案设计", "流量分配", "效果分析"]),
            ("发布收尾", ["监控观察", "效果评估", "复盘总结"])
        ]
    },
    "monitoring": {
        "name": "监控运维",
        "emoji": "📈",
        "description": "监控系统、日志分析、告警配置、故障处理",
        "capabilities": [
            "监控体系设计",
            "指标采集",
            "日志分析",
            "告警配置",
            "故障响应",
            "容量规划"
        ],
        "workflow": [
            ("监控设计", ["确定指标", "选择工具", "配置采集"]),
            ("告警配置", ["设置阈值", "告警渠道", "升级策略"]),
            ("日志管理", ["日志规范", "收集存储", "分析查询"]),
            ("故障处理", ["故障定位", "应急响应", "复盘改进"])
        ]
    },
    "security": {
        "name": "安全测试",
        "emoji": "🔒",
        "description": "安全测试、漏洞扫描、安全审计、合规检查",
        "capabilities": [
            "安全测试执行",
            "漏洞扫描",
            "渗透测试",
            "安全审计",
            "合规检查",
            "安全加固"
        ],
        "workflow": [
            ("安全评估", ["资产识别", "威胁分析", "风险评估"]),
            ("安全测试", ["漏洞扫描", "渗透测试", "代码审计"]),
            ("问题修复", ["漏洞修复", "配置加固", "策略优化"]),
            ("安全验证", ["复测验证", "安全评审", "上线确认"])
        ]
    }
}


def load_knowledge_graph():
    if os.path.exists(GRAPH_FILE):
        with open(GRAPH_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def get_category_entities(graph: dict, domain: str) -> dict:
    """获取指定分类的实体（从主题和全局实体中提取）"""
    
    category = graph.get("categories", {}).get(domain, {})
    topics = category.get("topics", [])
    
    templates = []
    checklists = []
    patterns = []
    concepts = []
    practices = []
    
    for topic in topics:
        for t in topic.get("templates", []):
            if isinstance(t, str) and t not in [x.get("name") if isinstance(x, dict) else x for x in templates]:
                templates.append({"name": t, "source": topic.get("name", "")})
        
        for p in topic.get("practices", []):
            if isinstance(p, str) and p not in practices:
                practices.append(p)
        
        for c in topic.get("concepts", []):
            if isinstance(c, str) and c not in concepts:
                concepts.append(c)
        
        for pat in topic.get("patterns", []):
            if isinstance(pat, str) and pat not in patterns:
                patterns.append(pat)
    
    global_entities = graph.get("entities", {})
    
    for item in global_entities.get("templates", []):
        name = item.get("name", "")
        if any(kw in name.lower() for kw in domain.lower().split("-")):
            existing = [x.get("name") if isinstance(x, dict) else x for x in templates]
            if name not in existing:
                templates.append(item)
    
    domain_checklists = global_entities.get("checklists", {}).get(domain, {})
    if isinstance(domain_checklists, dict) and domain_checklists.get("items"):
        checklists.extend(domain_checklists.get("items", []))
    
    structured_practices = global_entities.get("structured_practices", {})
    domain_practices = structured_practices.get(domain, {}).get("practices", {})
    for name, info in domain_practices.items():
        if name not in patterns:
            patterns.append(name)
    
    return {
        "templates": templates,
        "checklists": checklists,
        "patterns": patterns,
        "concepts": concepts,
        "practices": practices,
        "topic_count": len(topics)
    }


def generate_domain_skill(graph: dict, domain: str) -> dict:
    """生成指定领域的 Skill"""
    
    category = graph.get("categories", {}).get(domain, {})
    topics = category.get("topics", [])
    
    # 获取分类元数据
    meta = CATEGORY_METADATA.get(domain, {
        "name": domain,
        "emoji": "📁",
        "description": f"{domain} 专业助手",
        "capabilities": ["专业领域支持"],
        "workflow": [("工作流程", ["步骤1", "步骤2"])]
    })
    
    # 获取分类实体
    entities = get_category_entities(graph, domain)
    
    skill = {
        "name": domain,
        "description": f"{meta['emoji']} {meta['description']}",
        "version": "1.0.0",
        "generated_at": datetime.now().isoformat(),
        "author": "Auto-Learner",
        "knowledge_sources": len(topics),
        "category_meta": meta,
        "templates": entities["templates"],
        "checklists": entities["checklists"],
        "patterns": entities["patterns"],
        "concepts": entities["concepts"],
        "practices": entities["practices"],
        "topics": topics
    }
    
    return skill


def build_skill_content(skill_info: dict) -> str:
    """构建完整的 Skill 内容"""
    
    skill_name = skill_info["name"]
    meta = skill_info.get("category_meta", {})
    
    graph = load_knowledge_graph()
    
    DOMAIN_TEMPLATE_KEYWORDS = {
        'req-analysis': ['PRD', 'BRD', '用户故事', '用户画像', 'KANO', '需求', '验收标准', 'BPMN', '产品规格'],
        'api-design': ['API', '接口', 'REST', 'GraphQL', 'OpenAPI', '错误码', '版本控制', '认证'],
        'product-planning': ['Roadmap', 'OKR', 'MVP', 'BRD', '产品愿景', '产品策略', '路线图', '立项'],
        'ui-design': ['UI', 'UX', '原型', 'Figma', '交互', '设计系统', '线框图', '可用性', '用户研究'],
        'frontend-dev': ['React', 'Vue', '前端', '组件', 'Hooks', 'TypeScript', 'HTML', 'CSS', '状态管理'],
        'backend-dev': ['后端', 'FastAPI', 'Node.js', 'Spring', 'API', '认证', '授权', '业务逻辑'],
        'database': ['数据库', 'SQL', 'MySQL', 'PostgreSQL', 'MongoDB', '索引', '规范化', '查询优化'],
        'devops': ['Docker', 'Kubernetes', 'CI/CD', 'DevOps', 'GitOps', '容器', '部署', '流水线'],
        'testing': ['测试', 'Test', 'E2E', 'Playwright', 'Cypress', 'Jest', 'Pytest', '单元测试', '集成测试'],
        'security': ['安全', 'Security', 'OWASP', '渗透测试', '漏洞', '加固', 'XSS', 'SQL注入'],
        'tech-architecture': ['架构', 'Architecture', '微服务', 'DDD', '设计模式', '技术选型', '系统设计'],
        'system-design': ['系统设计', 'System Design', '架构', '模块', '高可用', '分布式'],
        'monitoring': ['监控', 'Monitoring', 'Prometheus', 'Grafana', '日志', '告警', '可观测性'],
        'release': ['发布', '灰度', 'A/B测试', '特性开关', '回滚', '版本', '持续部署'],
        'b2b-saas': ['SaaS', '多租户', 'RBAC', 'SSO', 'SLA', '企业', 'B2B', '集成'],
    }
    
    def is_template_relevant_to_domain(template_name: str, domain: str) -> bool:
        """检查模板是否与领域相关"""
        keywords = DOMAIN_TEMPLATE_KEYWORDS.get(domain, [])
        
        if not keywords:
            return True
        
        template_lower = template_name.lower()
        for kw in keywords:
            if kw.lower() in template_lower:
                return True
        
        irrelevant_patterns = {
            'req-analysis': ['Docker', 'Kubernetes', 'CI/CD', 'React', 'Vue', '数据库', 'SQL'],
            'api-design': ['Docker', 'Kubernetes', 'React', 'Vue', '数据库', 'SQL'],
            'product-planning': ['Docker', 'Kubernetes', 'React', 'Vue', 'API', 'SQL', '测试'],
            'frontend-dev': ['PRD', 'BRD', '需求分析', 'KANO', '产品规划', 'OKR', '用户故事', '验收标准', '用户画像', '产品规格', '业务流程', 'Roadmap', '路线图'],
            'backend-dev': ['PRD', 'BRD', '需求分析', 'KANO', '产品规划', 'OKR', 'UI', 'UX'],
            'testing': ['PRD', 'BRD', '需求分析', 'KANO', '产品规划', 'UI', 'UX'],
            'database': ['PRD', 'BRD', '需求分析', 'UI', 'UX', 'React', 'Vue'],
            'ui-design': ['PRD', 'BRD', '需求分析', 'KANO', 'OKR', '后端', 'API', '数据库', 'SQL'],
            'devops': ['PRD', 'BRD', '需求分析', 'KANO', 'OKR', 'UI', 'UX', '用户故事'],
            'security': ['PRD', 'BRD', '需求分析', 'KANO', 'OKR', 'UI', 'UX', '用户故事'],
            'tech-architecture': ['PRD', 'BRD', '需求分析', 'KANO', 'OKR', 'UI', 'UX', '用户故事'],
            'system-design': ['PRD', 'BRD', '需求分析', 'KANO', 'OKR', 'UI', 'UX', '用户故事'],
            'monitoring': ['PRD', 'BRD', '需求分析', 'KANO', 'OKR', 'UI', 'UX', '用户故事'],
            'release': ['PRD', 'BRD', '需求分析', 'KANO', 'OKR', 'UI', 'UX', '用户故事'],
            'b2b-saas': ['React', 'Vue', 'UI', 'UX', 'PRD', 'BRD', '需求分析', 'KANO', 'OKR'],
        }
        
        irrelevant = irrelevant_patterns.get(domain, [])
        for pattern in irrelevant:
            if pattern.lower() in template_lower:
                return False
        
        return True
    
    templates = skill_info.get("templates", [])
    template_items = []
    template_descriptions = []
    
    structured_templates = graph.get("entities", {}).get("structured_templates", []) if graph else []
    for st in structured_templates:
        name = st.get("name", "")
        description = st.get("description", "")
        checkpoints = st.get("checkpoints", [])
        if name and name not in [t.get("name") if isinstance(t, dict) else t for t in template_items]:
            if is_template_relevant_to_domain(name, skill_name):
                template_items.append({"name": name, "type": "structured"})
                if description:
                    template_descriptions.append({"name": name, "desc": description, "checkpoints": checkpoints[:3]})
    
    for t in templates[:15]:
        if isinstance(t, dict):
            name = t.get('name', '')
            if name and name not in [ti.get("name") if isinstance(ti, dict) else ti for ti in template_items]:
                if is_template_relevant_to_domain(name, skill_name):
                    template_items.append({"name": name, "type": "basic"})
        elif isinstance(t, str) and t:
            if t not in [ti.get("name") if isinstance(ti, dict) else ti for ti in template_items]:
                if is_template_relevant_to_domain(t, skill_name):
                    template_items.append({"name": t, "type": "basic"})
    
    template_list_items = []
    forbidden_templates = ['requirements.txt', 'package.json', 'pip freeze', 'requirements.txt 文件']
    
    for ti in template_items:
        name = ti.get("name", "")
        
        if not name or len(name) < 3:
            continue
        
        if name in forbidden_templates:
            continue
        
        is_english = all(ord(c) < 128 for c in name if c.isalpha())
        if is_english:
            continue
        
        if ti.get("type") == "structured":
            for sd in template_descriptions:
                if sd["name"] == ti["name"]:
                    cp = ", ".join(sd["checkpoints"][:3]) if sd["checkpoints"] else ""
                    # 针对product-planning使用更详细的格式
                    if skill_name == "product-planning":
                        template_list_items.append(f"- **{ti['name']}**: {sd['desc']} (检查点: {cp})")
                    else:
                        template_list_items.append(f"- **{ti['name']}**: {sd['desc'][:60]}... (检查点: {cp})")
                    break
        else:
            template_list_items.append(f"- {ti['name']}")
    template_list = "\n".join(template_list_items) if template_list_items else "- 暂无模板"
    
    checklists = skill_info.get("checklists", [])
    checklist_items = []
    structured_checklists = graph.get("entities", {}).get("checklists", {}) if graph else {}
    
    DOMAIN_CHECKLIST_KEYWORDS = {
        'req-analysis': ['PRD', 'BRD', '需求', '用户故事', '验收标准', '需求评审', '产品规格'],
        'api-design': ['API', '接口', 'REST', '错误码', '版本控制', '认证授权'],
        'product-planning': ['Roadmap', 'OKR', 'MVP', 'BRD', '产品规划', '立项', '评审'],
        'ui-design': ['UI', 'UX', '原型', '交互', '设计稿', '可用性'],
        'frontend-dev': ['前端', '组件', '代码', 'React', 'Vue', 'TypeScript'],
        'backend-dev': ['后端', 'API', '服务', '接口', '认证'],
        'database': ['数据库', 'SQL', '表结构', '索引', '数据迁移'],
        'devops': ['部署', 'CI/CD', '流水线', '容器', 'Docker'],
        'testing': ['测试', '用例', '测试用例', '缺陷', '回归'],
        'security': ['安全', '漏洞', '渗透', 'XSS', 'SQL注入', '认证'],
        'tech-architecture': ['架构', '设计', '技术选型', '评审'],
        'monitoring': ['监控', '告警', '日志', '指标', '可观测性'],
        'release': ['发布', '灰度', '回滚', '版本', 'A/B测试'],
        'b2b-saas': ['SaaS', '多租户', 'RBAC', 'SSO', 'SLA', '集成'],
    }
    
    def is_checklist_relevant_to_domain(check_text: str, domain: str) -> bool:
        """检查清单项是否与领域相关"""
        keywords = DOMAIN_CHECKLIST_KEYWORDS.get(domain, [])
        
        if not keywords:
            return True
        
        check_lower = check_text.lower()
        for kw in keywords:
            if kw.lower() in check_lower:
                return True
        
        return False
    
    if not checklist_items:
        domain_checklists = structured_checklists.get(skill_name, {})
        if isinstance(domain_checklists, dict) and domain_checklists.get("items"):
            for item in domain_checklists.get("items", [])[:15]:
                check = item.get("check", "")
                severity = item.get("severity", "medium")
                if check:
                    icon = {"critical": "🔴", "high": "🟡", "medium": "🟢"}.get(severity, "⚪")
                    checklist_items.append(f"{icon} {check}")
        
        if not checklist_items:
            for cat_key, cat_data in structured_checklists.items():
                if isinstance(cat_data, dict) and cat_data.get("items"):
                    for item in cat_data.get("items", [])[:5]:
                        check = item.get("check", "")
                        severity = item.get("severity", "medium")
                        if check and is_checklist_relevant_to_domain(check, skill_name):
                            icon = {"critical": "🔴", "high": "🟡", "medium": "🟢"}.get(severity, "⚪")
                            checklist_items.append(f"{icon} {check}")
        
        if not checklist_items:
            for c in checklists[:15]:
                if isinstance(c, dict):
                    check_text = c.get('check', c.get('item', ''))
                    if check_text and is_checklist_relevant_to_domain(check_text, skill_name):
                        icon = {"critical": "🔴", "high": "🟡", "medium": "🟢"}.get(c.get('severity', ''), "⚪")
                        checklist_items.append(f"{icon} {check_text}")
                elif isinstance(c, str) and is_checklist_relevant_to_domain(c, skill_name):
                    checklist_items.append(f"⚪ {c}")
    
    checklist_list = "\n".join([f"- {c}" for c in checklist_items]) if checklist_items else "- 暂无检查清单"
    
    pattern_items = []
    for p in skill_info.get("patterns", [])[:10]:
        if isinstance(p, dict):
            pattern_items.append(f"- {p.get('name', 'Unnamed')}")
        else:
            pattern_items.append(f"- {p}")
    pattern_list = "\n".join(pattern_items) if pattern_items else "- 暂无设计模式"
    
    topics = skill_info.get("topics", [])
    topic_items = []
    for t in topics:
        name = t.get("name", "")
        concepts_count = len(t.get("concepts", []))
        practices_count = len(t.get("practices", []))
        quality = t.get("quality_score", 0)
        if concepts_count > 0 or practices_count > 0:
            q_str = f"(质量{quality:.0%})" if quality > 0 else ""
            topic_items.append(f"- **{name}**: {concepts_count}概念, {practices_count}实践 {q_str}")
    topic_list = "\n".join(topic_items) if topic_items else "- 暂无主题"
    
    concepts = skill_info.get("concepts", [])[:20]
    concepts_list = ", ".join(concepts) if concepts else "暂无"
    
    practices = skill_info.get("practices", [])[:15]
    practices_items = []
    for p in practices:
        if isinstance(p, dict):
            practices_items.append(f"- {p.get('description', str(p))}")
        elif isinstance(p, str) and len(p) >= 10:
            practices_items.append(f"- {p}")
    practices_list = "\n".join(practices_items) if practices_items else "- 暂无"
    
    concept_graph = graph.get("entities", {}).get("concept_graph", {}) if graph else {}
    if concept_graph and skill_name in concept_graph:
        domain_concepts = concept_graph[skill_name].get("concepts", {})
        if domain_concepts:
            concept_relations = []
            for name, data in list(domain_concepts.items())[:5]:
                deps = data.get("depends_on", [])[:2]
                provides = data.get("provides_to", [])[:2]
                dep_str = f"←{', '.join(deps)}" if deps else ""
                pro_str = f"→{', '.join(provides)}" if provides else ""
                if dep_str or pro_str:
                    concept_relations.append(f"- **{name}** {dep_str} {pro_str}")
            if concept_relations:
                practices_list += "\n\n### 概念关系\n" + "\n".join(concept_relations)
    
    workflow_sections = []
    for i, (step_name, step_items) in enumerate(meta.get("workflow", []), 1):
        step_content = "\n".join([f"  - {item}" for item in step_items])
        workflow_sections.append(f"### {i}. {step_name}\n{step_content}")
    workflow_content = "\n\n".join(workflow_sections)
    
    capabilities = meta.get("capabilities", [])
    capabilities_list = "\n".join([f"- {cap}" for cap in capabilities])
    
    emoji = meta.get('emoji', '📁')
    metadata_json = '{"emoji":"' + emoji + '","requires":{"skills":["searxng"]}}'
    
    skill_md = f"""---
name: {skill_name}
description: {meta.get('description', skill_info['description'])}
author: Auto-Learner v3.0
version: {skill_info['version']}
generated_at: {skill_info['generated_at']}
emoji: {emoji}
metadata: {metadata_json}
---

# {emoji} {meta.get('name', skill_name)} - 专业助手

> 基于 {skill_info['knowledge_sources']} 个知识主题自动生成 | 最后更新: {datetime.now().strftime('%Y-%m-%d')}

## 概述

{meta.get('description', '专业领域助手')}

### 核心概念
{concepts_list}

## 能力

{capabilities_list}

## 已学习主题

{topic_list}

## 最佳实践

{practices_list}

## 工作流

{workflow_content}

## 模板库

{template_list}

## 检查清单

{checklist_list}

## 设计模式

{pattern_list}

## 使用方法

### 1. 启动助手
在 DevPal 中使用以下命令激活：
```
使用 {meta.get('name', skill_name)} 助手
```

### 2. 搜索最新资料
如需最新信息，可调用 SearXNG 搜索：
```bash
/searxng <搜索关键词>
```

### 3. 参考模板
使用模板库中的模板快速生成文档。

---

*此 Skill 由 Auto-Learner 自动生成并持续更新*
"""
    
    return skill_md


def create_skill_files(skill_info: dict) -> str:
    """创建 Skill 文件"""
    
    skill_name = skill_info["name"]
    try:
        from constants import validate_safe_path
        safe_name = validate_safe_path(skill_name)
    except (ImportError, ValueError):
        safe_name = re.sub(r'[^\w\-_. ]', '_', skill_name)[:100]
    
    skill_dir = os.path.join(SKILLS_OUTPUT_DIR, safe_name)
    
    os.makedirs(skill_dir, exist_ok=True)
    os.makedirs(os.path.join(skill_dir, "scripts"), exist_ok=True)
    os.makedirs(os.path.join(skill_dir, "references"), exist_ok=True)
    
    skill_md = build_skill_content(skill_info)
    
    with open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write(skill_md)
    
    config = {
        "name": skill_name,
        "version": skill_info["version"],
        "generated_from": "auto-learner",
        "category_meta": skill_info.get("category_meta", {})
    }
    with open(os.path.join(skill_dir, "config.json"), "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    
    meta = {
        "name": skill_name,
        "description": skill_info["description"],
        "version": skill_info["version"],
        "author": skill_info["author"],
        "generated_at": skill_info["generated_at"],
        "knowledge_sources": skill_info["knowledge_sources"]
    }
    with open(os.path.join(skill_dir, "_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    
    # 保存完整知识
    knowledge_data = {
        "topics": skill_info.get("topics", []),
        "concepts": skill_info.get("concepts", []),
        "practices": skill_info.get("practices", []),
        "templates": skill_info.get("templates", []),
        "patterns": skill_info.get("patterns", [])
    }
    with open(os.path.join(skill_dir, "references", "knowledge.json"), "w", encoding="utf-8") as f:
        json.dump(knowledge_data, f, indent=2, ensure_ascii=False)
    
    return skill_dir


def generate_skill(domain: str = None) -> str:
    """生成 Skill 主函数"""
    
    graph = load_knowledge_graph()
    
    if not graph:
        return "❌ 知识图谱为空，请先运行学习流程"
    
    supported_domains = list(graph.get("categories", {}).keys())
    
    if domain and domain in supported_domains:
        skill_info = generate_domain_skill(graph, domain)
    else:
        return f"❌ 不支持的领域: {domain}\n可用领域: {', '.join(supported_domains)}"
    
    skill_dir = create_skill_files(skill_info)
    
    meta = skill_info.get("category_meta", {})
    
    summary = f"""
╔══════════════════════════════════════════════════════════════╗
║  ✅ Skill 生成完成！                                      ║
╚══════════════════════════════════════════════════════════════╝

{meta.get('emoji', '📁')} Skill: {skill_info['name']}
📝 名称: {meta.get('name', domain)}
📁 路径: {skill_dir}
📅 生成时间: {skill_info['generated_at']}

📊 知识来源: {skill_info['knowledge_sources']} 个主题
💡 核心概念: {len(skill_info['concepts'])} 个
✅ 最佳实践: {len(skill_info['practices'])} 项
📋 模板数: {len(skill_info['templates'])}
☐ 检查清单: {len(skill_info['checklists'])}
🔄 设计模式: {len(skill_info['patterns'])}

📂 生成的文件:
   - SKILL.md (主配置)
   - config.json (配置)
   - _meta.json (元数据)
   - references/knowledge.json (知识库)

    ✨ 使用方法:
   "使用 {meta.get('name', skill_info['name'])} 助手"
"""
    
    return summary


def generate_all_skills() -> str:
    """生成所有领域的 Skill"""
    
    graph = load_knowledge_graph()
    
    if not graph:
        return "❌ 知识图谱为空，请先运行学习流程"
    
    results = []
    for domain in graph.get("categories", {}).keys():
        result = generate_skill(domain)
        results.append(result)
    
    return "\n".join(["="*60] + results)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Skill Generator")
    parser.add_argument("-d", "--domain", help="指定生成领域")
    parser.add_argument("--list", action="store_true", help="列出可用领域")
    parser.add_argument("--all", action="store_true", help="生成所有领域")
    
    args = parser.parse_args()
    
    graph = load_knowledge_graph()
    if not graph:
        print("❌ 知识图谱为空，请先运行学习流程")
        return
    
    if args.list:
        print("📚 可生成的 Skill 领域:")
        for cat_id in graph.get("categories", {}):
            cat = graph["categories"][cat_id]
            meta = CATEGORY_METADATA.get(cat_id, {})
            print(f"  {meta.get('emoji', '📁')} {cat_id}: {meta.get('name', cat.get('name'))} ({len(cat.get('topics', []))} topics)")
        return
    
    if args.all:
        result = generate_all_skills()
    else:
        result = generate_skill(args.domain)
    
    print(result)


if __name__ == "__main__":
    main()
