#!/usr/bin/env python3
"""
DevOps Topics Updater v2.0
更新 DevOps 主题，提升通用性
"""

import json
import sys
from datetime import datetime

def update_devops_topics():
    """更新 DevOps 主题"""
    
    # 改进后的 DevOps 主题
    updated_topics = {
        # 改进 devops-02
        "devops-02": {
            "id": "devops-02",
            "name": "CI/CD 流水线设计原则",
            "keywords": [
                "CI/CD pipeline design principles",
                "pipeline stages jobs",
                "build caching strategies",
                "parallel execution",
                "pipeline optimization",
                "quality gates"
            ],
            "description": "CI/CD流水线设计原则：流水线阶段与作业设计；构建缓存策略；并行执行优化；流水线即代码原则；质量门禁配置；构建失败分析；多环境晋升策略",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "CI/CD pipeline design principles",
                "pipeline optimization best practices",
                "build caching parallel execution",
                "quality gates deployment pipeline"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 改进 devops-03
        "devops-03": {
            "id": "devops-03",
            "name": "GitOps 核心原理与实践",
            "keywords": [
                "GitOps principles",
                "declarative infrastructure",
                "git driven delivery",
                "drift detection",
                "single source of truth",
                "rollback mechanisms"
            ],
            "description": "GitOps核心原理：声明式基础设施原则；Git单一可信源；环境漂移检测；自动同步与人工审批；一键回滚机制；GitOps与CI/CD融合；GitOps成熟度评估",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "GitOps principles declarative deployment",
                "single source of truth GitOps",
                "drift detection infrastructure",
                "GitOps workflow best practices"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 改进 devops-04
        "devops-04": {
            "id": "devops-04",
            "name": "容器化最佳实践原则",
            "keywords": [
                "containerization best practices",
                "multi-stage build",
                "image optimization",
                "layer caching",
                "security scanning",
                "image signing"
            ],
            "description": "容器化最佳实践原则：多阶段构建设计；镜像体积优化策略；构建缓存优化；基础镜像选择原则；镜像安全扫描集成；镜像签名与验证；容器运行时安全配置",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "container best practices principles",
                "multi-stage build optimization",
                "container security scanning",
                "image layer caching strategies"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 改进 devops-05
        "devops-05": {
            "id": "devops-05",
            "name": "容器编排核心概念",
            "keywords": [
                "container orchestration concepts",
                "workload scheduling",
                "resource management",
                "cluster architecture",
                "namespace isolation",
                "network policies"
            ],
            "description": "容器编排核心概念：工作负载调度原理；资源请求/限制设计；集群架构设计；命名空间隔离原则；网络策略设计；集群伸缩机制；高可用架构设计",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "container orchestration concepts",
                "workload scheduling principles",
                "cluster architecture design",
                "namespace network isolation"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 改进 devops-07
        "devops-07": {
            "id": "devops-07",
            "name": "基础设施即代码(IaC)原则",
            "keywords": [
                "IaC design principles",
                "immutable infrastructure",
                "state management",
                "drift detection",
                "IaC testing",
                "configuration management"
            ],
            "description": "IaC设计原则：不可变基础设施理念；IaC设计模式；状态管理与锁定策略；配置漂移检测与修正；IaC测试策略（单元/集成/合规）；多环境/多账号IaC管理",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "IaC design principles best practices",
                "immutable infrastructure patterns",
                "IaC state management drift detection",
                "IaC testing strategies"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 改进 devops-08
        "devops-08": {
            "id": "devops-08",
            "name": "配置与密钥管理原则",
            "keywords": [
                "configuration management principles",
                "secrets management",
                "secret rotation",
                "config injection",
                "environment configuration",
                "credential management"
            ],
            "description": "配置与密钥管理原则：集中化配置管理设计；密钥生命周期管理；Secrets轮换策略；配置注入机制；多环境配置策略；配置版本控制与审计；零信任配置管理",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "secrets management principles best practices",
                "secret rotation lifecycle management",
                "configuration injection patterns",
                "environment configuration strategies"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 改进 devops-10
        "devops-10": {
            "id": "devops-10",
            "name": "网络安全与零信任架构",
            "keywords": [
                "network security",
                "zero trust architecture",
                "TLS certificate management",
                "mTLS",
                "least privilege",
                "identity management"
            ],
            "description": "网络安全与零信任：零信任安全架构原则；TLS证书生命周期管理；双向TLS设计；网络策略白名单；身份与访问管理；最小权限原则；PKI体系基础",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "zero trust architecture principles",
                "TLS certificate lifecycle management",
                "network security policies best practices",
                "least privilege identity management"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 新增 devops-16: 可观测性体系设计原则
        "devops-16": {
            "id": "devops-16",
            "name": "可观测性体系设计原则",
            "keywords": [
                "observability",
                "monitoring strategy",
                "metrics logs traces",
                "SLO SLI",
                "alerting principles",
                "correlation analysis"
            ],
            "description": "可观测性体系设计：指标/日志/链路追踪三位一体设计原则；SLO/SLI定义方法；告警设计原则（减少噪音，提高有效性）；数据关联分析；可观测性成熟度评估",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "observability architecture design principles",
                "SLO SLI definition methodology",
                "alerting best practices reduce noise",
                "metrics logs traces correlation"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 新增 devops-17: 制品管理与版本策略
        "devops-17": {
            "id": "devops-17",
            "name": "制品管理与版本策略",
            "keywords": [
                "artifact management",
                "version control strategy",
                "image registry",
                "binary management",
                "artifact metadata",
                "promotion workflow"
            ],
            "description": "制品管理：制品元数据规范；语义化版本控制；镜像/二进制版本策略；制品Promotion工作流；制品签名与验证；制品清理与生命周期管理",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "artifact management best practices",
                "semantic versioning strategy",
                "image registry management",
                "artifact promotion workflow"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 新增 devops-18: 环境管理与Promotion
        "devops-18": {
            "id": "devops-18",
            "name": "环境管理与Promotion",
            "keywords": [
                "environment management",
                "promotion pipeline",
                "dev staging production",
                "environment parity",
                "configuration differentiation",
                "data isolation"
            ],
            "description": "环境管理：环境分层设计(DEV/STAGING/PROD)；环境一致性保证；配置差异化策略；数据隔离与脱敏；Promotion审批流程；环境配置即代码",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "environment management best practices",
                "promotion pipeline design",
                "environment parity consistency",
                "configuration differentiation strategies"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 新增 devops-19: 质量门禁与自动化测试集成
        "devops-19": {
            "id": "devops-19",
            "name": "质量门禁与自动化测试集成",
            "keywords": [
                "quality gates",
                "automated testing integration",
                "test coverage",
                "security scanning",
                "vulnerability assessment",
                "shift left testing"
            ],
            "description": "质量门禁：质量门禁设计原则；自动化测试金字塔集成；测试覆盖率门槛；安全扫描集成(SAST/DAST/SCA)；漏洞评估与阻断策略；向左移测试(Shift-Left)",
            "priority": "high",
            "depth": "advanced",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "quality gates CI/CD design",
                "automated testing integration best practices",
                "shift left testing security scanning",
                "test coverage gates pipeline"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
        
        # 新增 devops-20: 平台工程与内部开发者平台
        "devops-20": {
            "id": "devops-20",
            "name": "平台工程与内部开发者平台",
            "keywords": [
                "platform engineering",
                "internal developer platform",
                "IDP",
                "golden path",
                "self-service",
                "developer experience"
            ],
            "description": "平台工程：内部开发者平台(IDP)设计；Golden Path（黄金路径）定义；自助服务平台；开发者体验(DX)优化；平台团队职责与价值；平台即产品思维",
            "priority": "medium",
            "depth": "expert",
            "target_skill": "devops-engineer",
            "learned_count": 0,
            "search_queries": [
                "platform engineering best practices",
                "internal developer platform design",
                "golden path developer experience",
                "self-service infrastructure platform"
            ],
            "quality_score": 0.0,
            "avg_quality_score": 0.0
        },
    }
    
    return updated_topics


def main():
    # 读取现有 topics.json
    topics_file = "references/topics.json"
    
    with open(topics_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    topics = data.get('topics', [])
    
    # 获取更新主题
    updated_topics = update_devops_topics()
    
    # 更新现有主题
    updated_count = 0
    added_count = 0
    
    for i, topic in enumerate(topics):
        topic_id = topic.get('id', '')
        
        if topic_id in updated_topics:
            old_name = topic.get('name', '')
            topics[i] = updated_topics[topic_id]
            print(f"[UPDATE] {topic_id}: {old_name} -> {topics[i]['name']}")
            updated_count += 1
    
    # 添加新主题（在 devops-15 之后，monitoring 之前）
    new_topics_to_add = []
    for new_id, new_topic in updated_topics.items():
        if not any(t.get('id') == new_id for t in topics):
            new_topics_to_add.append(new_topic)
            print(f"[NEW] {new_id}: {new_topic['name']}")
            added_count += 1
    
    # 插入新主题
    if new_topics_to_add:
        # 找到 monitoring-01 的位置
        insert_idx = len(topics)
        for i, topic in enumerate(topics):
            if topic.get('id', '').startswith('monitoring-'):
                insert_idx = i
                break
        
        for j, new_topic in enumerate(new_topics_to_add):
            topics.insert(insert_idx + j, new_topic)
    
    # 更新 topics 列表
    data['topics'] = topics
    
    # 保存
    backup_file = f"{topics_file}.backup.{datetime.now().strftime('%Y%m%d%H%M%S')}"
    with open(topics_file, 'r', encoding='utf-8') as f:
        original_content = f.read()
    
    with open(backup_file, 'w', encoding='utf-8') as f:
        f.write(original_content)
    
    print(f"\n[BACKUP] Created: {backup_file}")
    
    with open(topics_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\n[SUMMARY]")
    print(f"  Updated topics: {updated_count}")
    print(f"  Added topics: {added_count}")
    print(f"  Total topics: {len(topics)}")
    
    # 验证
    devops_count = sum(1 for t in topics if t.get('id', '').startswith('devops-'))
    print(f"  DevOps topics: {devops_count}")


if __name__ == "__main__":
    main()
