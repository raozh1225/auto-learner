#!/usr/bin/env python3
"""
直接向知识图谱添加 DevOps 核心主题的知识
使用原则化的、通用的内容
"""

import json
import os
import sys
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from config import PATHS
GRAPH_FILE = PATHS.get("graph_file", "references/knowledge_graph.json")

DEVOPS_CORE_KNOWLEDGE = {
    "devops-16": {
        "name": "可观测性体系设计原则",
        "keywords": [
            "observability",
            "monitoring strategy",
            "metrics logs traces",
            "SLO SLI",
            "alerting principles",
            "correlation analysis"
        ],
        "concepts": [
            "可观测性三要素",
            "指标监控",
            "日志聚合",
            "链路追踪",
            "SLO/SLI定义",
            "告警疲劳",
            "错误预算",
            "RED方法",
            "USE方法",
            "服务等级目标",
            "服务等级指标"
        ],
        "practices": [
            "建立指标-日志-追踪三位一体的可观测性体系",
            "定义清晰的SLO并与业务目标对齐",
            "实施基于SLO的告警策略减少噪音",
            "建立错误预算机制平衡稳定性与迭代速度",
            "实施黄金信号监控(RED/USE方法)",
            "建立告警分级和升级机制"
        ],
        "templates": [
            "SLO定义模板",
            "告警规则配置模板",
            "监控仪表盘模板",
            "告警升级策略模板"
        ],
        "patterns": []
    },
    "devops-17": {
        "name": "制品管理与版本策略",
        "keywords": [
            "artifact management",
            "version control strategy",
            "image registry",
            "binary management",
            "artifact metadata",
            "promotion workflow"
        ],
        "concepts": [
            "语义化版本",
            "制品元数据",
            "镜像版本控制",
            "制品Promotion",
            "制品签名验证",
            "制品生命周期",
            "不可变制品",
            "制品缓存策略",
            "制品元信息追踪"
        ],
        "practices": [
            "实施语义化版本控制规范",
            "建立制品元数据规范追踪依赖关系",
            "实施制品Promotion工作流(dev→staging→prod)",
            "建立制品签名与完整性验证机制",
            "制定制品清理策略避免存储浪费",
            "实施不可变制品策略防止运行时修改"
        ],
        "templates": [
            "制品元数据规范模板",
            "制品Promotion流程模板",
            "制品清理策略模板",
            "版本控制规范模板"
        ],
        "patterns": []
    },
    "devops-18": {
        "name": "环境管理与Promotion",
        "keywords": [
            "environment management",
            "promotion pipeline",
            "dev staging production",
            "environment parity",
            "configuration differentiation",
            "data isolation"
        ],
        "concepts": [
            "环境分层",
            "环境一致性",
            "配置差异化",
            "数据隔离",
            "环境即代码",
            "Promotion审批",
            "配置注入",
            "环境模板化",
            "数据脱敏"
        ],
        "practices": [
            "建立清晰的环境分层(dev/staging/prod)",
            "确保环境间配置差异的版本化管理",
            "实施环境一致性保证机制",
            "建立数据隔离和脱敏策略",
            "实施配置与代码分离",
            "建立环境Promotion审批流程"
        ],
        "templates": [
            "环境配置清单模板",
            "数据隔离策略模板",
            "环境Promotion检查表",
            "配置差异化方案模板"
        ],
        "patterns": []
    },
    "devops-19": {
        "name": "质量门禁与自动化测试集成",
        "keywords": [
            "quality gates",
            "automated testing integration",
            "test coverage",
            "security scanning",
            "vulnerability assessment",
            "shift left testing"
        ],
        "concepts": [
            "质量门禁",
            "自动化测试金字塔",
            "测试覆盖率",
            "安全扫描",
            "SAST/DAST/SCA",
            "Shift-Left",
            "门禁规则",
            "质量门槛",
            "测试策略"
        ],
        "practices": [
            "设计基于质量门禁的流水线阻断机制",
            "实施测试金字塔策略优化测试投入",
            "集成SAST/DAST/SCA安全扫描工具",
            "设定合理的测试覆盖率门槛",
            "实施Shift-Left策略尽早发现问题",
            "建立漏洞评级和修复优先级机制"
        ],
        "templates": [
            "质量门禁配置模板",
            "测试策略定义模板",
            "安全扫描集成模板",
            "覆盖率门槛配置模板"
        ],
        "patterns": []
    },
    "devops-20": {
        "name": "平台工程与内部开发者平台",
        "keywords": [
            "platform engineering",
            "internal developer platform",
            "IDP",
            "golden path",
            "self-service",
            "developer experience"
        ],
        "concepts": [
            "内部开发者平台",
            "平台工程",
            "Golden Path",
            "自助服务",
            "开发者体验",
            "平台即产品",
            "抽象复杂度",
            "平台团队",
            "能力门户"
        ],
        "practices": [
            "定义Golden Path降低开发者认知负担",
            "建立自助式基础设施服务门户",
            "将基础设施能力产品化",
            "持续优化开发者体验",
            "建立平台团队与业务团队的协作模式",
            "实施平台指标衡量平台价值"
        ],
        "templates": [
            "Golden Path定义模板",
            "自助服务平台架构模板",
            "开发者门户设计模板",
            "平台SLA定义模板"
        ],
        "patterns": []
    }
}


def main():
    print("=" * 60)
    print("添加 DevOps 核心主题到知识图谱")
    print("=" * 60)
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    categories = graph.get('categories', {})
    
    if 'devops' not in categories:
        print("❌ 未找到 devops 分类")
        return
    
    topics = categories['devops'].get('topics', [])
    
    added_count = 0
    for topic_id, knowledge in DEVOPS_CORE_KNOWLEDGE.items():
        existing = any(t.get('id') == topic_id for t in topics)
        
        if existing:
            print(f"\n⏭️ 跳过已存在: {topic_id}")
            continue
        
        new_topic = {
            "id": topic_id,
            "name": knowledge['name'],
            "english_topic": knowledge['name'],
            "keywords": knowledge['keywords'],
            "extracted_at": datetime.now().isoformat(),
            "concepts": knowledge['concepts'],
            "practices": knowledge['practices'],
            "templates": knowledge['templates'],
            "patterns": knowledge.get('patterns', [])
        }
        
        topics.append(new_topic)
        added_count += 1
        print(f"\n✅ 添加: {topic_id} - {knowledge['name']}")
        print(f"   概念: {len(knowledge['concepts'])} 个")
        print(f"   实践: {len(knowledge['practices'])} 个")
        print(f"   模板: {len(knowledge['templates'])} 个")
    
    categories['devops']['topics'] = topics
    
    graph['last_updated'] = datetime.now().isoformat()
    
    backup_file = GRAPH_FILE + f".devops_backup.{datetime.now().strftime('%Y%m%d%H%M%S')}"
    with open(backup_file, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n" + "=" * 60)
    print(f"✅ 完成! 添加了 {added_count} 个主题")
    print(f"💾 备份: {backup_file}")
    print("=" * 60)


if __name__ == "__main__":
    main()
