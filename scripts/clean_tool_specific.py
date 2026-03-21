#!/usr/bin/env python3
"""
清理知识图谱中的工具特定内容
将工具特定内容转换为通用原理，保持通用性
"""

import json
import os
import re
import sys

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from config import PATHS
GRAPH_FILE = PATHS.get("graph_file", "references/knowledge_graph.json")

TOOL_PATTERNS = {
    # CI/CD 工具
    "jenkins|Jenkins": "CI/CD 系统",
    "github actions|GitHub Actions": "CI 系统",
    "gitlab ci|GitLab CI": "CI 系统",
    "azure devops|Azure DevOps": "DevOps 平台",
    "bitbucket|Bitbucket Pipelines": "CI 系统",
    "circleci|CircleCI": "CI 系统",
    "travis ci|Travis CI": "CI 系统",
    
    # 容器工具
    "docker|Docker": "容器运行时",
    "dockerfile|Dockerfile": "容器构建文件",
    "docker compose|Docker Compose": "容器编排工具",
    "kubernetes|Kubernetes|K8s|k8s": "容器编排平台",
    "helm|Helm": "包管理器",
    "kubectl|kubectl": "容器编排 CLI",
    
    # GitOps 工具
    "argocd|ArgoCD|argo cd": "GitOps 控制器",
    "fluxcd|FluxCD|flux cd": "GitOps 控制器",
    "flux|Flux": "GitOps 工具",
    
    # IaC 工具
    "terraform|Terraform|Terraform": "IaC 工具",
    "ansible|Ansible": "配置管理工具",
    "cloudformation|CloudFormation|AWS CloudFormation": "云基础设施编排",
    "pulumi|Pulumi": "IaC 工具",
    
    # 密钥管理
    "vault|Vault|HashiCorp Vault": "密钥管理服务",
    "aws secrets|AWS Secrets Manager": "密钥管理服务",
    "azure key|Azure Key Vault": "密钥管理服务",
    "gcp secret|GCP Secret Manager": "密钥管理服务",
    
    # 镜像仓库
    "harbor|Harbor": "镜像仓库",
    "ecr|Amazon ECR": "镜像仓库",
    "gcr|Google Container Registry": "镜像仓库",
    "acr|Azure Container Registry": "镜像仓库",
    
    # 监控工具
    "prometheus|Prometheus": "监控系统",
    "grafana|Grafana": "可视化平台",
    "datadog|DataDog": "监控平台",
    "new relic|New Relic": "监控平台",
    
    # 日志工具
    "elk|ELK|Elasticsearch|Logstash|Kibana": "日志平台",
    "splunk|Splunk": "日志分析平台",
    "loki|Loki": "日志聚合系统",
    
    # 追踪工具
    "jaeger|Jaeger": "分布式追踪",
    "zipkin|Zipkin": "分布式追踪",
    "opentelemetry|OpenTelemetry": "可观测性",
}

TOOL_KEYWORDS = [
    "jenkins", "github actions", "gitlab ci", "azure devops",
    "docker", "dockerfile", "docker compose", "kubernetes", "helm", "kubectl",
    "argocd", "fluxcd", "flux",
    "terraform", "ansible", "cloudformation", "pulumi",
    "vault", "harbor",
    "prometheus", "grafana",
    "elk", "splunk", "loki",
    "jaeger", "zipkin",
]

PRINCIPLE_REPLACEMENTS = {
    "Jenkins Pipeline 模板": "CI Pipeline 模板",
    "GitHub Actions 工作流模板": "CI 工作流模板",
    "GitLab CI 配置模板": "CI 配置模板",
    "Docker Compose 部署模板": "多容器部署模板",
    "Kubernetes 部署清单模板": "容器编排部署清单模板",
    "Dockerfile 模板": "容器构建模板",
    "Kubernetes Pod 模板": "容器 Pod 模板",
    "Terraform 模块模板": "IaC 模块模板",
    "Helm Chart 部署模板": "应用包部署模板",
    "Ansible 角色模板": "配置管理角色模板",
    "Dockerfile 基础镜像模板": "容器基础镜像模板",
    "Kubernetes YAML 清单模板": "容器编排清单模板",
    "Kubernetes Secret 模板": "密钥配置模板",
    "Docker 环境变量模板": "环境变量配置模板",
    "GitOps 密钥配置模板": "声明式密钥配置模板",
    "Jenkinsfile": "CI 配置文件",
    "Deployment.yml": "部署配置清单",
}


def clean_tool_content(text: str) -> str:
    """清理文本中的工具特定内容"""
    if not text or not isinstance(text, str):
        return text
    
    original = text
    
    # 替换模板名称
    for old, new in PRINCIPLE_REPLACEMENTS.items():
        if old in text:
            text = text.replace(old, new)
    
    # 替换工具特定关键词为通用术语
    for pattern, replacement in TOOL_PATTERNS.items():
        regex = re.compile(pattern, re.IGNORECASE)
        text = regex.sub(replacement, text)
    
    # 如果文本主要是工具名称，尝试转换为通用描述
    if text.strip() in TOOL_PATTERNS.keys():
        for pattern, replacement in TOOL_PATTERNS.items():
            if re.search(pattern, text, re.IGNORECASE):
                return replacement
    
    return text


def has_tool_content(text: str) -> bool:
    """检查文本是否包含工具特定内容"""
    if not text or not isinstance(text, str):
        return False
    
    text_lower = text.lower()
    for keyword in TOOL_KEYWORDS:
        if keyword in text_lower:
            return True
    return False


def clean_topic(topic: dict) -> tuple:
    """清理主题数据，返回(清理后的主题, 修改计数)"""
    cleaned = topic.copy()
    changes = 0
    
    # 清理 name
    if 'name' in cleaned:
        new_name = clean_tool_content(cleaned['name'])
        if new_name != cleaned['name']:
            changes += 1
            cleaned['name'] = new_name
    
    # 清理 keywords
    if 'keywords' in cleaned:
        original_keywords = cleaned['keywords'][:]
        cleaned['keywords'] = [clean_tool_content(k) for k in cleaned['keywords']]
        for i, (old, new) in enumerate(zip(original_keywords, cleaned['keywords'])):
            if old != new:
                changes += 1
    
    # 清理 concepts
    if 'concepts' in cleaned:
        cleaned['concepts'] = [clean_tool_content(c) for c in cleaned['concepts']]
    
    # 清理 practices
    if 'practices' in cleaned:
        cleaned['practices'] = [clean_tool_content(p) for p in cleaned['practices']]
    
    # 清理 templates
    if 'templates' in cleaned:
        cleaned['templates'] = [clean_tool_content(t) for t in cleaned['templates']]
    
    # 清理 checklists
    if 'checklists' in cleaned:
        cleaned['checklists'] = [clean_tool_content(c) for c in cleaned['checklists']]
    
    # 记录修改
    if changes > 0:
        print(f"    清理: {topic.get('id', 'unknown')} - {changes} 处变更")
    
    return cleaned, changes


def main():
    print("=" * 60)
    print("清理知识图谱中的工具特定内容")
    print("=" * 60)
    
    # 加载
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    print(f"\n📊 原始统计:")
    print(f"   分类数: {len(graph.get('categories', {}))}")
    
    # 统计工具特定内容
    tool_content_count = 0
    topics_checked = 0
    
    # 清理每个分类
    cleaned_categories = {}
    total_changes = 0
    
    for cat_id, category in graph.get('categories', {}).items():
        topics = category.get('topics', [])
        print(f"\n📁 分类: {cat_id} ({len(topics)} 主题)")
        
        cleaned_topics = []
        for topic in topics:
            topics_checked += 1
            
            # 检查是否包含工具内容
            topic_text = json.dumps(topic, ensure_ascii=False)
            if has_tool_content(topic_text):
                tool_content_count += 1
                cleaned_topic, changes = clean_topic(topic)
                total_changes += changes
                cleaned_topics.append(cleaned_topic)
            else:
                cleaned_topics.append(topic)
        
        cleaned_categories[cat_id] = {
            'name': category.get('name', ''),
            'topics': cleaned_topics,
            'learnings': category.get('learnings', [])
        }
    
    # 构建清理后的图谱
    cleaned_graph = {
        'schema_version': graph.get('schema_version', '1.0'),
        'domain': graph.get('domain', ''),
        'categories': cleaned_categories,
        'entities': graph.get('entities', {}),
        'skills': graph.get('skills', []),
        'last_updated': graph.get('last_updated', ''),
        'cleaned_at': __import__('datetime').datetime.now().isoformat(),
        'tool_content_cleaned': True
    }
    
    # 备份并保存
    backup_file = GRAPH_FILE + f".tool_backup.{__import__('datetime').datetime.now().strftime('%Y%m%d%H%M%S')}"
    with open(backup_file, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    print(f"\n💾 备份已保存: {backup_file}")
    
    # 保存清理后的图谱
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(cleaned_graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 清理完成!")
    print(f"   检查主题: {topics_checked}")
    print(f"   包含工具内容: {tool_content_count}")
    print(f"   总变更数: {total_changes}")
    print(f"\n📁 保存到: {GRAPH_FILE}")


if __name__ == "__main__":
    main()
