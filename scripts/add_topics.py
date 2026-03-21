#!/usr/bin/env python3
"""
批量补充主题脚本
"""

import json
import os
import sys
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from config import PATHS
GRAPH_FILE = PATHS.get("graph_file", "references/knowledge_graph.json")
TOPICS_FILE = PATHS.get("topics_file", "references/topics.json")


# 数据库设计主题
DATABASE_TOPICS = [
    {
        "id": "database-1",
        "name": "关系型数据库设计原则",
        "keywords": ["relational design", "normalization", "ER diagram"],
        "concepts": ["第一范式", "第二范式", "第三范式", "BC范式", "ER图", "实体关系"],
        "practices": ["实施规范化设计", "绘制ER图", "识别实体关系", "定义主键外键"],
        "templates": ["ER图模板", "数据库设计文档模板"]
    },
    {
        "id": "database-2", 
        "name": "表结构设计规范",
        "keywords": ["table design", "column types", "constraints"],
        "concepts": ["字段类型", "数据约束", "默认值", "索引策略"],
        "practices": ["选择合适字段类型", "定义约束条件", "设置默认值", "设计索引"],
        "templates": ["建表语句模板", "字段设计规范"]
    },
    {
        "id": "database-3",
        "name": "索引设计与优化",
        "keywords": ["index design", "query optimization", "performance"],
        "concepts": ["B+树索引", "哈希索引", "复合索引", "覆盖索引", "最左前缀原则"],
        "practices": ["识别查询热点", "设计复合索引", "避免全表扫描", "监控慢查询"],
        "templates": ["索引设计检查表", "慢查询分析模板"]
    },
    {
        "id": "database-4",
        "name": "数据库事务与并发控制",
        "keywords": ["transaction", "ACID", "locking", "concurrency"],
        "concepts": ["ACID特性", "隔离级别", "锁机制", "死锁处理", "MVCC"],
        "practices": ["合理设置隔离级别", "使用事务管理", "避免长事务", "处理死锁"],
        "templates": ["事务设计模板", "并发控制检查表"]
    },
    {
        "id": "database-5",
        "name": "分库分表策略",
        "keywords": ["sharding", "partitioning", "data migration"],
        "concepts": ["水平分片", "垂直分片", "分片键", "数据迁移", "一致性哈希"],
        "practices": ["选择分片策略", "设计分片键", "实施数据迁移", "处理跨分片查询"],
        "templates": ["分库分表方案模板"]
    },
    {
        "id": "database-6",
        "name": "缓存设计与Redis应用",
        "keywords": ["cache design", "Redis", "data consistency"],
        "concepts": ["缓存策略", "缓存穿透", "缓存雪崩", "缓存击穿", "Redis数据结构"],
        "practices": ["设计缓存Key", "设置过期策略", "处理缓存穿透", "保证缓存一致性"],
        "templates": ["缓存设计方案模板"]
    },
    {
        "id": "database-7",
        "name": "NoSQL数据库选型",
        "keywords": ["NoSQL", "MongoDB", "Cassandra", "document store"],
        "concepts": ["文档数据库", "列式数据库", "键值数据库", "图数据库", "CAP定理"],
        "practices": ["评估NoSQL场景", "选择合适类型", "设计数据模型", "处理一致性"],
        "templates": ["NoSQL选型评估模板"]
    },
    {
        "id": "database-8",
        "name": "数据库备份与恢复",
        "keywords": ["backup", "recovery", "disaster recovery"],
        "concepts": ["全量备份", "增量备份", "Point-in-time恢复", "异地容灾"],
        "practices": ["制定备份策略", "测试恢复流程", "验证备份完整性", "演练容灾切换"],
        "templates": ["备份策略模板", "灾备演练检查表"]
    },
    {
        "id": "database-9",
        "name": "数据库安全设计",
        "keywords": ["database security", "access control", "encryption"],
        "concepts": ["最小权限原则", "敏感数据加密", "审计日志", "SQL注入防护"],
        "practices": ["实施权限控制", "加密敏感数据", "启用审计日志", "防止SQL注入"],
        "templates": ["数据库安全检查表"]
    },
    {
        "id": "database-10",
        "name": "数据库性能监控",
        "keywords": ["monitoring", "performance metrics", "alerting"],
        "concepts": ["QPS监控", "连接池监控", "慢查询监控", "死锁监控"],
        "practices": ["部署监控指标", "设置告警阈值", "分析性能趋势", "优化关键指标"],
        "templates": ["数据库监控指标模板"]
    },
    {
        "id": "database-11",
        "name": "数据库连接池设计",
        "keywords": ["connection pool", "pool sizing", "timeout"],
        "concepts": ["连接池大小", "连接超时", "空闲连接回收", "连接泄漏检测"],
        "practices": ["合理配置连接池", "设置超时策略", "监控连接使用", "处理连接泄漏"],
        "templates": ["连接池配置模板"]
    },
    {
        "id": "database-12",
        "name": "数据库规范化与反规范化",
        "keywords": ["normalization", "denormalization", "trade-offs"],
        "concepts": ["规范化设计", "反规范化设计", "读写分离", "物化视图"],
        "practices": ["评估规范化程度", "在特定场景反规范化", "使用读写分离", "应用物化视图"],
        "templates": ["规范化评估模板"]
    },
    {
        "id": "database-13",
        "name": "多租户数据库设计",
        "keywords": ["multi-tenant", "schema isolation", "row-level security"],
        "concepts": ["独立数据库", "共享数据库独立Schema", "共享Schema租户隔离"],
        "practices": ["选择隔离方案", "实现租户隔离", "处理跨租户查询", "优化租户资源"],
        "templates": ["多租户设计模板"]
    },
    {
        "id": "database-14",
        "name": "时序数据库设计",
        "keywords": ["time-series", "InfluxDB", "data compression"],
        "concepts": ["时序数据特征", "数据降采样", "TTL策略", "数据压缩"],
        "practices": ["设计时序表结构", "配置数据保留策略", "优化写入性能", "处理大规模数据"],
        "templates": ["时序数据库设计模板"]
    },
    {
        "id": "database-15",
        "name": "全文检索数据库",
        "keywords": ["full-text search", "Elasticsearch", "text indexing"],
        "concepts": ["倒排索引", "分词器", "相关性评分", "搜索优化"],
        "practices": ["设计索引结构", "选择分词策略", "优化搜索查询", "处理相关性调优"],
        "templates": ["全文检索设计模板"]
    }
]

# 安全主题
SECURITY_TOPICS = [
    {
        "id": "security-1",
        "name": "Web安全基础与OWASP Top 10",
        "keywords": ["OWASP", "web security", "vulnerability"],
        "concepts": ["注入攻击", "XSS", "CSRF", "认证失效", "敏感数据泄露"],
        "practices": ["防范SQL注入", "防止XSS攻击", "实现CSRF Token", "加密敏感数据"],
        "templates": ["安全检查清单模板"]
    },
    {
        "id": "security-2",
        "name": "身份认证与授权",
        "keywords": ["authentication", "authorization", "OAuth", "JWT"],
        "concepts": ["多因素认证", "单点登录", "RBAC权限模型", "JWT令牌"],
        "practices": ["实现MFA", "集成OAuth2", "设计RBAC", "使用JWT"],
        "templates": ["认证流程模板", "权限设计模板"]
    },
    {
        "id": "security-3",
        "name": "密码安全与加密",
        "keywords": ["password security", "hashing", "encryption"],
        "concepts": ["密码哈希", "盐值", "AES加密", "密钥管理"],
        "practices": ["使用bcrypt哈希", "实施加密存储", "管理加密密钥", "处理密码重置"],
        "templates": ["密码安全检查表"]
    },
    {
        "id": "security-4",
        "name": "API安全设计",
        "keywords": ["API security", "rate limiting", "input validation"],
        "concepts": ["API认证", "限流策略", "输入验证", "CORS策略"],
        "practices": ["实现API认证", "设置限流规则", "验证输入参数", "配置CORS"],
        "templates": ["API安全检查表"]
    },
    {
        "id": "security-5",
        "name": "网络安全与传输安全",
        "keywords": ["TLS", "HTTPS", "certificate", "SSL"],
        "concepts": ["TLS握手", "证书管理", "HSTS", "安全Headers"],
        "practices": ["启用HTTPS", "配置TLS", "使用HSTS", "添加安全Headers"],
        "templates": ["网络安全配置模板"]
    },
    {
        "id": "security-6",
        "name": "安全日志与监控",
        "keywords": ["security logging", "SIEM", "threat detection"],
        "concepts": ["审计日志", "日志分析", "威胁检测", "事件响应"],
        "practices": ["记录安全日志", "分析异常行为", "配置告警规则", "制定响应流程"],
        "templates": ["安全日志模板"]
    },
    {
        "id": "security-7",
        "name": "容器与云原生安全",
        "keywords": ["container security", "K8s security", "cloud security"],
        "concepts": ["镜像安全", "运行时安全", "网络安全策略", "密钥管理"],
        "practices": ["扫描镜像漏洞", "实施最小权限", "配置网络策略", "使用密钥管理服务"],
        "templates": ["容器安全检查表"]
    },
    {
        "id": "security-8",
        "name": "数据安全与隐私保护",
        "keywords": ["data security", "privacy", "GDPR", "data masking"],
        "concepts": ["数据分类", "数据脱敏", "隐私合规", "数据删除权"],
        "practices": ["分类敏感数据", "实施数据脱敏", "满足合规要求", "处理数据删除请求"],
        "templates": ["数据安全检查表", "隐私合规模板"]
    },
    {
        "id": "security-9",
        "name": "渗透测试与漏洞扫描",
        "keywords": ["penetration testing", "vulnerability scanning", " CVE"],
        "concepts": ["渗透测试方法", "漏洞扫描", "CVE编号", "漏洞评级"],
        "practices": ["执行渗透测试", "定期漏洞扫描", "修复高危漏洞", "跟踪CVE"],
        "templates": ["渗透测试报告模板"]
    },
    {
        "id": "security-10",
        "name": "安全开发流程(DevSecOps)",
        "keywords": ["DevSecOps", "secure SDLC", "security testing"],
        "concepts": ["安全需求", "安全设计", "代码审计", "安全测试"],
        "practices": ["引入安全需求", "评审安全设计", "执行代码审计", "集成安全测试"],
        "templates": ["安全开发检查表"]
    }
]

# API设计主题
API_TOPICS = [
    {
        "id": "api-1",
        "name": "RESTful API设计原则",
        "keywords": ["REST", "RESTful", "resource", "HTTP methods"],
        "concepts": ["资源设计", "URI规范", "HTTP方法", "状态码", "版本管理"],
        "practices": ["设计RESTful接口", "使用标准HTTP方法", "返回合适状态码", "管理API版本"],
        "templates": ["REST API设计模板"]
    },
    {
        "id": "api-2",
        "name": "GraphQL API设计",
        "keywords": ["GraphQL", "schema", "query", "mutation"],
        "concepts": ["Schema定义", "Query类型", "Mutation类型", "订阅类型", "DataLoader"],
        "practices": ["设计GraphQL Schema", "实现Query和Mutation", "处理N+1问题", "设计订阅"],
        "templates": ["GraphQL Schema模板"]
    },
    {
        "id": "api-3",
        "name": "API错误处理与异常设计",
        "keywords": ["error handling", "exception", "error code"],
        "concepts": ["统一错误格式", "错误码设计", "异常分类", "错误信息"],
        "practices": ["设计统一错误格式", "定义错误码体系", "分类处理异常", "返回友好错误信息"],
        "templates": ["API错误处理模板"]
    },
    {
        "id": "api-4",
        "name": "API版本管理与演进",
        "keywords": ["API versioning", "backward compatibility", "deprecation"],
        "concepts": ["URL版本", "Header版本", "向后兼容", "废弃策略"],
        "practices": ["选择版本策略", "保持向后兼容", "制定废弃流程", "沟通变更计划"],
        "templates": ["API版本管理模板"]
    },
    {
        "id": "api-5",
        "name": "API限流与流量控制",
        "keywords": ["rate limiting", "throttling", "quota management"],
        "concepts": ["限流算法", "令牌桶", "滑动窗口", "配额管理"],
        "practices": ["实现限流算法", "设置合理配额", "返回限流信息", "处理突发流量"],
        "templates": ["API限流设计模板"]
    },
    {
        "id": "api-6",
        "name": "API认证与安全",
        "keywords": ["API authentication", "OAuth", "API key", "signature"],
        "concepts": ["API Key认证", "HMAC签名", "OAuth2", "JWT认证"],
        "practices": ["实现API Key认证", "使用HMAC签名", "集成OAuth2", "验证JWT令牌"],
        "templates": ["API认证设计模板"]
    },
    {
        "id": "api-7",
        "name": "API文档与SDK设计",
        "keywords": ["API documentation", "OpenAPI", "SDK", "SDK design"],
        "concepts": ["OpenAPI规范", "Swagger文档", "SDK封装", "示例代码"],
        "practices": ["编写OpenAPI文档", "生成SDK代码", "提供示例代码", "维护API变更日志"],
        "templates": ["API文档模板"]
    },
    {
        "id": "api-8",
        "name": "WebSocket与实时API",
        "keywords": ["WebSocket", "real-time", "bidirectional", "SSE"],
        "concepts": ["WebSocket协议", "心跳机制", "断线重连", "消息格式"],
        "practices": ["实现WebSocket连接", "设计心跳机制", "处理断线重连", "定义消息格式"],
        "templates": ["WebSocket设计模板"]
    },
    {
        "id": "api-9",
        "name": "API网关设计",
        "keywords": ["API gateway", "routing", "aggregation", "protocol translation"],
        "concepts": ["请求路由", "协议转换", "服务聚合", "流量管理"],
        "practices": ["配置路由规则", "实现协议转换", "聚合多个服务", "实施流量管理"],
        "templates": ["API网关配置模板"]
    },
    {
        "id": "api-10",
        "name": "微服务API设计模式",
        "keywords": ["microservices", "API patterns", "BFF", "aggregator"],
        "concepts": ["BFF模式", "聚合模式", "防腐层", "链式调用"],
        "practices": ["设计BFF服务", "聚合多个API", "使用防腐层", "优化调用链"],
        "templates": ["微服务API设计模板"]
    }
]

# 发布管理主题
RELEASE_TOPICS = [
    {
        "id": "release-1",
        "name": "灰度发布策略",
        "keywords": ["canary release", "blue-green", "feature toggle"],
        "concepts": ["金丝雀发布", "蓝绿部署", "特性开关", "流量切换"],
        "practices": ["设计灰度策略", "配置流量分配", "监控系统指标", "快速回滚"],
        "templates": ["灰度发布检查表"]
    },
    {
        "id": "release-2",
        "name": "发布流程与审批",
        "keywords": ["release process", "approval", "change management"],
        "concepts": ["发布审批", "变更管理", "回滚方案", "发布窗口"],
        "practices": ["定义发布流程", "设置审批环节", "准备回滚方案", "选择发布窗口"],
        "templates": ["发布流程模板"]
    },
    {
        "id": "release-3",
        "name": "A/B测试与特性开关",
        "keywords": ["A/B testing", "feature flags", "experimentation"],
        "concepts": ["A/B测试", "特性开关", "实验框架", "流量分配"],
        "practices": ["设计A/B测试", "实现特性开关", "配置实验", "分析测试结果"],
        "templates": ["A/B测试设计模板"]
    },
    {
        "id": "release-4",
        "name": "持续交付与部署流水线",
        "keywords": ["CD", "deployment pipeline", "automated release"],
        "concepts": ["持续交付", "部署流水线", "自动化部署", "部署策略"],
        "practices": ["构建部署流水线", "实现自动化部署", "选择部署策略", "监控部署过程"],
        "templates": ["部署流水线模板"]
    },
    {
        "id": "release-5",
        "name": "发布自动化流水线",
        "keywords": ["CI/CD pipeline", "automation", "release automation"],
        "concepts": ["流水线编排", "自动化构建", "制品管理", "环境一致性"],
        "practices": ["设计多阶段流水线", "实现自动化构建验证", "配置制品仓库", "确保环境一致性"],
        "templates": ["发布流水线模板", "制品管理策略"]
    },
    {
        "id": "release-6",
        "name": "配置中心设计",
        "keywords": ["config center", "feature flag service", "dynamic config"],
        "concepts": ["配置管理", "特性开关服务", "动态配置", "配置版本控制"],
        "practices": ["设计配置中心架构", "实现配置动态下发", "管理特性开关", "追踪配置变更历史"],
        "templates": ["配置中心设计方案", "特性开关管理模板"]
    },
    {
        "id": "release-7",
        "name": "环境管理策略",
        "keywords": ["environment management", "dev staging prod", "environment parity"],
        "concepts": ["环境隔离", "开发测试生产环境", "环境一致性", "环境制备"],
        "practices": ["设计环境隔离策略", "保证环境间一致性", "实现环境快速制备", "管理环境配置差异"],
        "templates": ["环境管理策略文档", "环境配置矩阵"]
    },
    {
        "id": "release-8",
        "name": "运行时配置热更新",
        "keywords": ["hot reload", "runtime config", "zero-downtime"],
        "concepts": ["热更新机制", "配置热加载", "优雅重启", "无停机部署"],
        "practices": ["实现配置热更新", "处理热加载边界情况", "设计优雅重启流程", "验证热更新一致性"],
        "templates": ["热更新方案设计模板", "优雅重启检查清单"]
    },
    {
        "id": "release-9",
        "name": "功能降级与熔断机制",
        "keywords": ["circuit breaker", "fallback", "degradation", "resilience"],
        "concepts": ["熔断器模式", "功能降级", "兜底方案", "服务保护"],
        "practices": ["实现熔断器机制", "设计功能降级策略", "配置降级触发条件", "验证降级方案有效性"],
        "templates": ["熔断器配置模板", "降级策略设计文档"]
    },
    {
        "id": "release-10",
        "name": "故障注入测试",
        "keywords": ["chaos engineering", "fault injection", "resilience testing"],
        "concepts": ["混沌工程", "故障注入", "韧性测试", "故障演练"],
        "practices": ["设计故障注入场景", "执行混沌实验", "评估系统韧性", "优化故障恢复能力"],
        "templates": ["故障注入测试计划", "混沌实验报告模板"]
    },
    {
        "id": "release-11",
        "name": "版本管理与制品库",
        "keywords": ["version control", "artifact repository", "package management"],
        "concepts": ["语义化版本", "制品仓库", "依赖管理", "版本追溯"],
        "practices": ["制定版本命名规范", "管理制品仓库", "追踪版本依赖", "建立版本追溯机制"],
        "templates": ["版本管理规范", "制品仓库配置模板"]
    },
    {
        "id": "release-12",
        "name": "发布窗口与值班管理",
        "keywords": ["release window", "on-call", "release schedule"],
        "concepts": ["发布窗口", "值班制度", "变更审批", "发布协调"],
        "practices": ["制定发布窗口策略", "建立值班响应机制", "协调跨团队发布", "监控发布后稳定性"],
        "templates": ["发布窗口规划模板", "值班响应流程"]
    }
]


def add_topics_to_graph(topics, category_id):
    """添加主题到知识图谱"""
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    if category_id not in graph['categories']:
        graph['categories'][category_id] = {
            'name': category_id,
            'topics': []
        }
    
    added = 0
    existing_ids = {t['id'] for t in graph['categories'][category_id]['topics']}
    
    for topic in topics:
        if topic['id'] not in existing_ids:
            new_topic = {
                'id': topic['id'],
                'name': topic['name'],
                'english_topic': topic['name'],
                'keywords': topic.get('keywords', []),
                'extracted_at': datetime.now().isoformat(),
                'concepts': topic.get('concepts', []),
                'practices': topic.get('practices', []),
                'templates': topic.get('templates', []),
                'patterns': []
            }
            graph['categories'][category_id]['topics'].append(new_topic)
            added += 1
            print(f"  + {topic['id']}: {topic['name']}")
    
    # 保存
    backup_file = GRAPH_FILE + f".backup.{datetime.now().strftime('%Y%m%d%H%M%S')}"
    with open(backup_file, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    return added


def add_topics_to_topics_json(topics, category_id):
    """添加主题到 topics.json"""
    with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
        topics_data = json.load(f)
    
    added = 0
    existing_ids = {t['id'] for t in topics_data['topics']}
    
    for topic in topics:
        if topic['id'] not in existing_ids:
            new_topic = {
                'id': topic['id'],
                'name': topic['name'],
                'keywords': topic.get('keywords', []),
                'description': topic['name'],
                'priority': 'high',
                'depth': 'advanced',
                'target_skill': f'{category_id}-dev' if category_id not in ['database', 'api-design'] else category_id,
                'learned_count': 0,
                'quality_score': 0.0,
                'avg_quality_score': 0.0,
                'search_queries': topic.get('keywords', [])
            }
            topics_data['topics'].append(new_topic)
            added += 1
    
    with open(TOPICS_FILE, 'w', encoding='utf-8') as f:
        json.dump(topics_data, f, indent=2, ensure_ascii=False)
    
    return added


def main():
    print("="*60)
    print("批量补充主题")
    print("="*60)
    
    # 1. 数据库设计
    print("\n[1/4] 添加数据库设计主题...")
    added_graph = add_topics_to_graph(DATABASE_TOPICS, 'database')
    added_topics = add_topics_to_topics_json(DATABASE_TOPICS, 'database')
    print(f"  已添加 {added_graph} 个到图谱, {added_topics} 个到 topics.json")
    
    # 2. 安全
    print("\n[2/4] 添加安全主题...")
    added_graph = add_topics_to_graph(SECURITY_TOPICS, 'security')
    added_topics = add_topics_to_topics_json(SECURITY_TOPICS, 'security')
    print(f"  已添加 {added_graph} 个到图谱, {added_topics} 个到 topics.json")
    
    # 3. API设计
    print("\n[3/4] 添加API设计主题...")
    added_graph = add_topics_to_graph(API_TOPICS, 'api-design')
    added_topics = add_topics_to_topics_json(API_TOPICS, 'api-design')
    print(f"  已添加 {added_graph} 个到图谱, {added_topics} 个到 topics.json")
    
    # 4. 发布管理
    print("\n[4/4] 添加发布管理主题...")
    added_graph = add_topics_to_graph(RELEASE_TOPICS, 'release')
    added_topics = add_topics_to_topics_json(RELEASE_TOPICS, 'release')
    print(f"  已添加 {added_graph} 个到图谱, {added_topics} 个到 topics.json")
    
    print("\n" + "="*60)
    print("✅ 主题补充完成!")
    print("="*60)


if __name__ == "__main__":
    main()
