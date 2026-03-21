#!/usr/bin/env python3
"""
从实践中提取设计模式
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


# 预定义设计模式
DESIGN_PATTERNS = {
    "req-analysis": [
        {"name": "用户故事地图", "description": "通过用户故事地图梳理用户旅程和功能优先级"},
        {"name": "KANO模型分析", "description": "使用KANO模型对需求进行分类和优先级排序"},
        {"name": "影响地图", "description": "通过影响地图关联业务目标和开发工作"},
        {"name": "事件风暴", "description": "使用事件风暴方法进行领域建模和事件流分析"}
    ],
    "product-planning": [
        {"name": "OKR目标管理", "description": "通过OKR对齐团队目标和个人目标"},
        {"name": "MoSCoW优先级", "description": "使用MoSCoW方法确定需求优先级"},
        {"name": "精益画布", "description": "使用精益画布评估商业模式的可行性"},
        {"name": "RICE评分", "description": "使用RICE评分量化需求优先级"}
    ],
    "backend-dev": [
        {"name": "分层架构", "description": "将系统分为表现层、业务逻辑层、数据访问层"},
        {"name": "工厂模式", "description": "使用工厂模式创建对象实例"},
        {"name": "策略模式", "description": "定义一系列算法并使其可互换"},
        {"name": "观察者模式", "description": "定义对象间的一对多依赖关系"},
        {"name": "装饰器模式", "description": "动态添加职责到对象"},
        {"name": "仓储模式", "description": "分离数据访问逻辑和业务逻辑"}
    ],
    "frontend-dev": [
        {"name": "组件化设计", "description": "将UI拆分为独立可复用的组件"},
        {"name": "状态管理模式", "description": "集中管理应用状态"},
        {"name": "高阶组件", "description": "使用高阶组件增强组件功能"},
        {"name": "自定义Hooks", "description": "提取和复用状态逻辑"}
    ],
    "database": [
        {"name": "读写分离", "description": "将读操作和写操作分离到不同数据库"},
        {"name": "冷热数据分离", "description": "将冷数据和热数据存储在不同介质"},
        {"name": "分库分表", "description": "水平拆分数据到多个数据库或表"}
    ],
    "api-design": [
        {"name": "RESTful风格", "description": "使用REST原则设计API接口"},
        {"name": "聚合模式", "description": "将多个微服务聚合为一个API"},
        {"name": "API网关模式", "description": "使用网关统一处理横切关注点"}
    ],
    "devops": [
        {"name": "GitOps工作流", "description": "使用Git作为基础设施和应用配置的声明式来源"},
        {"name": "蓝绿部署", "description": "维护两套相同环境实现无停机部署"},
        {"name": "金丝雀发布", "description": "逐步将流量切换到新版本"},
        {"name": "基础设施即代码", "description": "使用代码管理基础设施配置"}
    ],
    "testing": [
        {"name": "测试金字塔", "description": "底层单元测试多、中层集成测试适中、顶层E2E测试少"},
        {"name": "BDD行为驱动", "description": "使用自然语言描述业务行为进行测试"},
        {"name": "契约测试", "description": "验证微服务间的接口契约"}
    ],
    "security": [
        {"name": "零信任架构", "description": "永不信任，始终验证"},
        {"name": "最小权限原则", "description": "只授予完成工作所需的最小权限"},
        {"name": "纵深防御", "description": "在多个层面实施安全控制"}
    ]
}


def extract_patterns():
    """提取设计模式到知识图谱"""
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    added_count = 0
    
    for category_id, patterns in DESIGN_PATTERNS.items():
        if category_id not in graph['categories']:
            continue
        
        topics = graph['categories'][category_id]['topics']
        
        # 为每个主题添加模式
        for i, topic in enumerate(topics[:3]):  # 每个分类最多3个主题添加模式
            if 'patterns' not in topic or topic['patterns'] is None:
                topic['patterns'] = []
            
            # 添加对应的模式
            cat_patterns = patterns if category_id in patterns else []
            for p in cat_patterns[:2]:  # 每个主题最多2个模式
                if p not in topic['patterns']:
                    topic['patterns'].append(f"{p['name']}: {p['description']}")
                    added_count += 1
    
    # 添加专门的模式主题
    if 'patterns' not in graph['categories']:
        graph['categories']['patterns'] = {
            'name': '设计模式',
            'topics': []
        }
    
    # 添加模式主题
    pattern_topics = [
        {
            'id': 'pattern-1',
            'name': '创建型设计模式',
            'concepts': ['单例模式', '工厂模式', '抽象工厂', '建造者模式', '原型模式'],
            'practices': ['使用单例管理全局状态', '使用工厂创建对象', '使用建造者构建复杂对象'],
            'templates': ['单例实现模板', '工厂模式模板']
        },
        {
            'id': 'pattern-2',
            'name': '结构型设计模式',
            'concepts': ['适配器模式', '装饰器模式', '代理模式', '组合模式', '外观模式'],
            'practices': ['使用适配器统一接口', '使用装饰器动态添加功能', '使用代理控制访问'],
            'templates': ['适配器实现模板', '装饰器模式模板']
        },
        {
            'id': 'pattern-3',
            'name': '行为型设计模式',
            'concepts': ['观察者模式', '策略模式', '命令模式', '迭代器模式', '责任链模式'],
            'practices': ['使用观察者解耦对象', '使用策略替换算法', '使用命令封装操作'],
            'templates': ['观察者模式模板', '策略模式模板']
        },
        {
            'id': 'pattern-4',
            'name': '架构模式',
            'concepts': ['分层架构', '微服务架构', '事件驱动架构', 'CQRS', 'DDD'],
            'practices': ['实施分层架构', '拆分微服务', '使用事件驱动通信'],
            'templates': ['分层架构模板', '微服务架构模板']
        },
        {
            'id': 'pattern-5',
            'name': '分布式系统模式',
            'concepts': ['熔断器模式', '限流模式', '重试模式', '幂等性设计', '分布式事务'],
            'practices': ['实现熔断器防止级联失败', '实施限流保护系统', '设计幂等接口'],
            'templates': ['熔断器实现模板', '限流算法模板']
        }
    ]
    
    existing_ids = {t['id'] for t in graph['categories'].get('patterns', {}).get('topics', [])}
    for p_topic in pattern_topics:
        if p_topic['id'] not in existing_ids:
            graph['categories']['patterns']['topics'].append(p_topic)
            added_count += 1
            print(f"  + {p_topic['id']}: {p_topic['name']}")
    
    # 保存
    backup_file = GRAPH_FILE + f".patterns_backup.{datetime.now().strftime('%Y%m%d%H%M%S')}"
    with open(backup_file, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    return added_count


def main():
    print("="*60)
    print("提取设计模式")
    print("="*60)
    
    added = extract_patterns()
    
    print(f"\n✅ 已添加 {added} 个设计模式")
    print("\n设计模式分类:")
    for cat, patterns in DESIGN_PATTERNS.items():
        print(f"  [{cat}]: {len(patterns)} 个模式")


if __name__ == "__main__":
    main()
