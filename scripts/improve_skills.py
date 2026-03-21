#!/usr/bin/env python3
"""
改进低分 Skills：发布管理 + 前端开发
"""

import json
import os
import sys
import re
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

WORKSPACE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace"
SKILL_DIR = os.path.join(WORKSPACE, "auto-learner")
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")

# 发布管理额外主题
RELEASE_EXTRA_TOPICS = [
    {
        "id": "release-5",
        "name": "发布回滚策略",
        "keywords": ["rollback", "rollback strategy", "deployment rollback"],
        "concepts": ["自动回滚", "手动回滚", "回滚触发条件", "回滚演练"],
        "practices": ["定义回滚触发条件", "制定回滚步骤", "实施自动回滚", "定期演练回滚"],
        "templates": ["回滚检查清单", "回滚演练模板"]
    },
    {
        "id": "release-6",
        "name": "发布窗口与变更管理",
        "keywords": ["release window", "change management", "change advisory board"],
        "concepts": ["发布窗口", "变更审批", "变更分类", "紧急变更"],
        "practices": ["规划发布窗口", "制定变更流程", "处理紧急变更", "协调相关部门"],
        "templates": ["发布计划模板", "变更申请模板"]
    },
    {
        "id": "release-7",
        "name": "应用生命周期管理",
        "keywords": ["application lifecycle", "version management", "deprecation"],
        "concepts": ["版本策略", "生命周期阶段", "废弃公告", "终止支持"],
        "practices": ["制定版本策略", "规划生命周期", "发布废弃公告", "管理终止支持"],
        "templates": ["版本管理策略模板", "废弃公告模板"]
    },
    {
        "id": "release-8",
        "name": "发布监控与效果评估",
        "keywords": ["release monitoring", "deployment metrics", "release validation"],
        "concepts": ["发布指标", "错误率监控", "性能影响", "业务指标"],
        "practices": ["设置发布指标", "监控错误率", "评估性能影响", "跟踪业务指标"],
        "templates": ["发布监控检查表", "效果评估报告模板"]
    }
]

# 前端开发额外主题
FRONTEND_EXTRA_TOPICS = [
    {
        "id": "frontend-extra-1",
        "name": "前端组件设计规范",
        "keywords": ["component design", "component library", "design system"],
        "concepts": ["原子设计", "组件封装", "Props设计", "插槽机制"],
        "practices": ["设计原子组件", "封装业务组件", "设计Props接口", "使用插槽"],
        "templates": ["React组件模板", "Vue组件模板", "组件文档模板"]
    },
    {
        "id": "frontend-extra-2",
        "name": "前端状态管理方案",
        "keywords": ["state management", "Redux", "Vuex", "context"],
        "concepts": ["全局状态", "本地状态", "服务端状态", "URL状态"],
        "practices": ["分离全局和本地状态", "使用状态管理库", "优化状态更新", "处理异步状态"],
        "templates": ["Redux Store模板", "Vuex模块模板", "状态管理方案"]
    },
    {
        "id": "frontend-extra-3",
        "name": "前端路由设计",
        "keywords": ["routing", "navigation", "protected routes"],
        "concepts": ["路由配置", "路由守卫", "懒加载", "嵌套路由"],
        "practices": ["设计路由结构", "实现路由守卫", "配置懒加载", "处理嵌套路由"],
        "templates": ["路由配置文件模板", "路由守卫模板"]
    },
    {
        "id": "frontend-extra-4",
        "name": "前端表单设计",
        "keywords": ["form design", "form validation", "form handling"],
        "concepts": ["表单状态", "验证规则", "异步验证", "表单布局"],
        "practices": ["设计表单结构", "实现验证逻辑", "处理异步验证", "优化表单性能"],
        "templates": ["表单组件模板", "验证规则模板", "表单布局模板"]
    },
    {
        "id": "frontend-extra-5",
        "name": "前端性能优化",
        "keywords": ["performance optimization", "lazy loading", "code splitting"],
        "concepts": ["代码分割", "懒加载", "缓存策略", "渲染优化"],
        "practices": ["实施代码分割", "配置懒加载", "优化缓存", "减少重渲染"],
        "templates": ["性能优化检查表", "Webpack配置模板"]
    },
    {
        "id": "frontend-extra-6",
        "name": "前端可访问性设计",
        "keywords": ["accessibility", "ARIA", "keyboard navigation", "screen reader"],
        "concepts": ["语义化HTML", "ARIA属性", "键盘导航", "屏幕阅读器支持"],
        "practices": ["使用语义化标签", "添加ARIA属性", "实现键盘导航", "测试屏幕阅读器"],
        "templates": ["可访问性检查清单"]
    },
    {
        "id": "frontend-extra-7",
        "name": "前端国际化设计",
        "keywords": ["i18n", "internationalization", "localization", "translation"],
        "concepts": ["多语言切换", "日期格式化", "货币格式化", " RTL支持"],
        "practices": ["配置国际化库", "提取翻译文本", "处理日期货币格式", "支持RTL布局"],
        "templates": ["国际化配置模板", "翻译文件模板"]
    },
    {
        "id": "frontend-extra-8",
        "name": "前端测试策略",
        "keywords": ["frontend testing", "unit test", "component test", "E2E test"],
        "concepts": ["单元测试", "组件测试", "集成测试", "E2E测试"],
        "practices": ["编写单元测试", "测试组件行为", "进行集成测试", "编写E2E测试"],
        "templates": ["Jest测试模板", "Cypress测试模板", "测试覆盖报告模板"]
    }
]


def add_extra_topics():
    """添加额外主题"""
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 添加发布管理主题
    release_added = 0
    if 'release' in graph['categories']:
        existing_ids = {t['id'] for t in graph['categories']['release']['topics']}
        for topic in RELEASE_EXTRA_TOPICS:
            if topic['id'] not in existing_ids:
                graph['categories']['release']['topics'].append({
                    'id': topic['id'],
                    'name': topic['name'],
                    'keywords': topic['keywords'],
                    'concepts': topic['concepts'],
                    'practices': topic['practices'],
                    'templates': topic['templates'],
                    'patterns': []
                })
                release_added += 1
                print(f"  + release/{topic['id']}: {topic['name']}")
    
    # 添加前端开发主题
    frontend_added = 0
    if 'frontend-dev' in graph['categories']:
        existing_ids = {t['id'] for t in graph['categories']['frontend-dev']['topics']}
        for topic in FRONTEND_EXTRA_TOPICS:
            if topic['id'] not in existing_ids:
                graph['categories']['frontend-dev']['topics'].append({
                    'id': topic['id'],
                    'name': topic['name'],
                    'keywords': topic['keywords'],
                    'concepts': topic['concepts'],
                    'practices': topic['practices'],
                    'templates': topic['templates'],
                    'patterns': []
                })
                frontend_added += 1
                print(f"  + frontend/{topic['id']}: {topic['name']}")
    
    # 保存
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    return release_added, frontend_added


def check_universality():
    """检查知识通用性"""
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    print("\n" + "="*60)
    print("知识通用性检查")
    print("="*60)
    
    # 工具特定关键词
    TOOL_KEYWORDS = {
        'CI/CD': ['Jenkins', 'GitHub Actions', 'GitLab CI', 'CircleCI', 'Travis CI'],
        '容器': ['Docker', 'Dockerfile', 'Kubernetes', 'K8s', 'Helm', 'kubectl'],
        'IaC': ['Terraform', 'Ansible', 'CloudFormation', 'Pulumi'],
        '监控': ['Prometheus', 'Grafana', 'Datadog', 'New Relic'],
        '数据库': ['PostgreSQL', 'MySQL', 'MongoDB', 'Redis', 'Elasticsearch'],
        '前端': ['React', 'Vue', 'Angular', 'Next.js', 'Nuxt.js', 'Webpack'],
        '后端': ['FastAPI', 'Express', 'Django', 'Spring', 'Node.js'],
        '安全': ['Vault', 'OAuth', 'JWT', 'CAS', 'LDAP']
    }
    
    # 通用原则关键词
    PRINCIPLE_KEYWORDS = [
        '设计原则', '最佳实践', '方法论', '流程', '策略', '规范',
        '模式', '架构', '标准', '指南', '原则', '理论'
    ]
    
    tool_mentions = {}
    total_mentions = 0
    total_content = 0
    
    for cat_id, cat in graph.get('categories', {}).items():
        for topic in cat.get('topics', []):
            content = json.dumps(topic, ensure_ascii=False).lower()
            total_content += len(content)
            
            for category, tools in TOOL_KEYWORDS.items():
                for tool in tools:
                    if tool.lower() in content:
                        key = f"{category}/{tool}"
                        tool_mentions[key] = tool_mentions.get(key, 0) + 1
                        total_mentions += 1
    
    # 计算工具特定比例
    tool_ratio = total_mentions / (total_content / 1000) * 100 if total_content > 0 else 0
    
    print(f"\n工具特定内容统计:")
    print(f"  总提及次数: {total_mentions}")
    print(f"  工具/千字比例: {tool_ratio:.2f}%")
    
    print(f"\n按类别分布:")
    by_category = {}
    for key, count in sorted(tool_mentions.items(), key=lambda x: -x[1]):
        parts = key.split('/', 1)  # 只分割第一个 /
        if len(parts) == 2:
            cat = parts[0]
            if cat not in by_category:
                by_category[cat] = 0
            by_category[cat] += count
    
    for cat, count in sorted(by_category.items(), key=lambda x: -x[1]):
        pct = count / total_mentions * 100 if total_mentions > 0 else 0
        print(f"  {cat}: {count}次 ({pct:.1f}%)")
    
    # 找出最工具特定的主题
    print(f"\n建议去工具化的主题:")
    if tool_ratio < 1:
        status = "优秀 - 高度通用化"
        suggestion = "工具特定内容较少，以通用原理为主"
    elif tool_ratio < 3:
        status = "良好 - 基本通用"
        suggestion = "工具特定内容适中，可考虑进一步抽象"
    elif tool_ratio < 5:
        status = "一般 - 部分工具绑定"
        suggestion = "建议将工具特定内容转为通用描述"
    else:
        status = "不足 - 过度工具绑定"
        suggestion = "需要大量去工具化工作"
    
    print(f"  状态: {status}")
    print(f"  建议: {suggestion}")
    
    # 找出最工具特定的主题
    print(f"\n建议去工具化的主题:")
    for cat_id, cat in graph.get('categories', {}).items():
        for topic in cat.get('topics', []):
            content = json.dumps(topic, ensure_ascii=False).lower()
            topic_tools = []
            for tools in TOOL_KEYWORDS.values():
                for tool in tools:
                    if tool.lower() in content:
                        topic_tools.append(tool)
            
            if len(topic_tools) >= 3:
                print(f"  [{cat_id}] {topic.get('name', 'unknown')}: {', '.join(set(topic_tools))}")
    
    return tool_ratio, tool_mentions


def main():
    print("="*60)
    print("改进低分 Skills")
    print("="*60)
    
    print("\n[1/3] 添加发布管理主题...")
    release_added, frontend_added = add_extra_topics()
    print(f"  已添加 {release_added + frontend_added} 个主题")
    
    print("\n[2/3] 检查知识通用性...")
    tool_ratio, tool_mentions = check_universality()
    
    print("\n[3/3] 重新生成 Skills...")
    # 重新生成将在下一步执行
    
    print("\n" + "="*60)
    print("✅ 改进完成")
    print("="*60)


if __name__ == "__main__":
    main()
