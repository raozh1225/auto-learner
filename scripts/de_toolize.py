#!/usr/bin/env python3
"""
去工具化脚本 - 将工具特定内容转换为通用原理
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


# 工具到通用术语的映射
TOOL_REPLACEMENTS = {
    # CI/CD
    r'Jenkins|Jenkinsfile': 'CI/CD 系统',
    r'GitHub Actions': 'CI 系统',
    r'GitLab CI': 'CI 系统',
    r'CircleCI|Travis CI': 'CI 平台',
    r'Jenkins Pipeline': 'CI Pipeline',
    
    # 容器
    r'Docker|Dockerfile': '容器运行时',
    r'Docker Compose': '容器编排工具',
    r'Kubernetes|K8s|k8s': '容器编排平台',
    r'kubectl': '容器编排 CLI',
    r'Helm': '应用包管理器',
    
    # IaC
    r'Terraform': 'IaC 工具',
    r'Ansible': '配置管理工具',
    r'CloudFormation|AWS CloudFormation': '云基础设施编排',
    r'Pulumi': 'IaC 开发工具',
    
    # 监控
    r'Prometheus': '监控系统',
    r'Grafana': '可视化平台',
    r'Datadog|New Relic': 'APM 平台',
    
    # 数据库
    r'PostgreSQL|MySQL': '关系数据库',
    r'MongoDB': '文档数据库',
    r'Redis': '缓存数据库',
    r'Elasticsearch': '搜索引擎',
    
    # 前端
    r'React|Vue|Angular': '前端框架',
    r'Next\.js|Nuxt\.js': 'SSR 框架',
    r'Webpack|Vite': '构建工具',
    
    # 后端
    r'FastAPI|Express|Django|Spring': '后端框架',
    r'Node\.js': '后端运行时',
    
    # 安全
    r'JWT|JSON Web Token': '认证令牌',
    r'OAuth|CAS|LDAP': '认证授权协议',
    r'Vault': '密钥管理服务',
    
    # GitOps
    r'ArgoCD|FluxCD|flux': 'GitOps 控制器',
    
    # 模板名称替换
    r'Jenkins Pipeline 模板': 'CI Pipeline 模板',
    r'GitHub Actions 工作流模板': 'CI 工作流模板',
    r'GitLab CI 配置模板': 'CI 配置模板',
    r'Docker Compose 部署模板': '多容器部署模板',
    r'Kubernetes 部署清单模板': '容器编排部署清单',
    r'Dockerfile 模板': '容器构建模板',
    r'Kubernetes Pod 模板': '容器 Pod 模板',
    r'Terraform 模块模板': 'IaC 模块模板',
    r'Helm Chart 部署模板': '应用包部署模板',
    r'Ansible 角色模板': '配置管理角色模板',
    r'Kubernetes YAML 清单模板': '容器编排清单模板',
    r'Kubernetes Secret 模板': '密钥配置模板',
}


def clean_tool_content(text):
    """清理工具特定内容"""
    if not text or not isinstance(text, str):
        return text
    
    result = text
    
    for pattern, replacement in TOOL_REPLACEMENTS.items():
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    
    return result


def process_topic(topic):
    """处理单个主题"""
    original = json.dumps(topic, ensure_ascii=False)
    
    # 清理各字段
    if 'name' in topic:
        topic['name'] = clean_tool_content(topic['name'])
    
    if 'concepts' in topic:
        topic['concepts'] = [clean_tool_content(c) for c in topic['concepts']]
    
    if 'practices' in topic:
        topic['practices'] = [clean_tool_content(p) for p in topic['practices']]
    
    if 'templates' in topic:
        topic['templates'] = [clean_tool_content(t) for t in topic['templates']]
    
    if 'keywords' in topic:
        topic['keywords'] = [clean_tool_content(k) for k in topic['keywords']]
    
    cleaned = json.dumps(topic, ensure_ascii=False)
    
    return original != cleaned


def main():
    print("="*60)
    print("去工具化处理")
    print("="*60)
    
    # 备份
    backup_file = GRAPH_FILE + f".tool_clean.{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    with open(backup_file, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 备份已保存: {backup_file}")
    
    # 处理每个分类
    changed_topics = []
    total_changes = 0
    
    for cat_id, cat in graph.get('categories', {}).items():
        for topic in cat.get('topics', []):
            changed = process_topic(topic)
            if changed:
                changed_topics.append((cat_id, topic.get('name', 'unknown')))
                total_changes += 1
    
    # 保存
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 处理完成!")
    print(f"   修改的主题: {total_changes}")
    
    if changed_topics[:10]:
        print(f"\n修改的主题示例:")
        for cat_id, name in changed_topics[:10]:
            print(f"   [{cat_id}] {name}")


if __name__ == "__main__":
    main()
