import json

data = json.load(open('references/topics.json', encoding='utf-8'))
topics = data['topics']

new_topics = []

def t(id_, name, kw, desc, prio, depth, skill, queries):
    new_topics.append({
        'id': id_, 'name': name, 'keywords': kw, 'description': desc,
        'priority': prio, 'depth': depth, 'target_skill': skill,
        'learned_count': 0, 'search_queries': queries,
        'quality_score': 0.0, 'avg_quality_score': 0.0
    })

# ================================================================
# 一、system-architect: 1 -> 26 (+25)
# 当前: system-01 系统架构设计
# 空白点: 系统分解/边界/集成/EIP/治理/安全
# ================================================================

# A. 系统架构方法论 (5)
t('system-02', '系统上下文与边界建模',
  ['system context','boundary modeling','context diagram','system scope','stakeholder requirement'],
  '系统上下文图(Context Diagram)设计、系统边界与范围定义、利益相关者需求映射、系统输入输出建模、外部系统依赖梳理、边界接口识别',
  'high', 'advanced', 'system-architect',
  ['system context diagram design','boundary modeling architecture','stakeholder requirement mapping','system scope definition'])

t('system-03', '系统分解与模块化设计',
  ['system decomposition','modular design','subsystem design','module coupling','cohesion'],
  '系统分解方法论(功能/领域/层次分解)、模块化设计原则(高内聚/低耦合)、子系统划分与接口契约、模块间依赖管理、分解粒度权衡',
  'high', 'expert', 'system-architect',
  ['system decomposition methodology','modular architecture design','subsystem interface design','high cohesion low coupling','module dependency management'])

t('system-04', '跨系统集成架构与接口治理',
  ['cross-system integration','system interface','integration architecture','interface governance','contract first'],
  '跨系统集成模式(点对点/星型/总线)、接口契约优先(Contract-First)设计、系统间协议选型(REST/gRPC/MQ)、接口版本管理、跨系统事务边界设计',
  'high', 'expert', 'system-architect',
  ['cross-system integration architecture','interface governance best practices','contract first API design','system integration patterns','cross-system transaction design'])

t('system-05', '架构决策记录与决策追踪',
  ['Architecture Decision Record','ADR','architecture decision','decision tracking','trade-off analysis'],
  'ADR 编写规范(背景/决策/结果/后果)、架构决策追踪系统设计、Trade-off 分析方法、决策评审与更新流程、ADR 与代码/文档的关联',
  'high', 'advanced', 'system-architect',
  ['Architecture Decision Record best practices','ADR writing guidelines','architecture decision tracking','trade-off analysis methodology','ADR lifecycle management'])

t('system-06', '架构演进与路线图规划',
  ['architecture evolution','architecture roadmap','incremental architecture','technical debt management','architecture strategy'],
  '架构演进策略(渐进式 vs 重构)、技术债务量化评估与治理、架构路线图规划(短期/中期/长期)、演进式架构设计原则、架构重构时机判断',
  'high', 'expert', 'system-architect',
  ['architecture evolution strategy','incremental architecture design','technical debt management','architecture roadmap planning','when to refactor architecture'])

# B. 企业级系统集成 (5)
t('system-07', '企业集成模式 (EIP) 深度实践',
  ['Enterprise Integration Patterns','EIP','message router','content-based router','message translator','orchestration'],
  '企业集成模式(EIP)全貌(消息路由/转换/端点/编排)、Content-Based Router 与 Message Router、消息转换器(Message Translator)设计、系统编排(Orchestration) vs 协同(Choreography)、EIP 在 ESB/Integration Broker 中的应用',
  'medium', 'expert', 'system-architect',
  ['Enterprise Integration Patterns EIP','message router pattern','content-based routing','EIP orchestration vs choreography','enterprise service bus design'])

t('system-08', '主数据管理 (MDM) 架构设计',
  ['Master Data Management','MDM','master data','reference data','entity resolution','golden record'],
  'MDM 架构模式(注册/合并/统一)、主数据识别与建模、实体解析与匹配算法、Golden Record 设计、MDM 数据质量治理、主数据与交易数据分离策略',
  'medium', 'expert', 'system-architect',
  ['Master Data Management architecture','entity resolution algorithms','golden record design','MDM data quality','reference data management'])

t('system-09', '系统迁移与渐进式改造策略',
  ['system migration','strangler fig','branch by abstraction','parallel run','big bang migration','migration risk'],
  'Strangler Fig 迁移模式、Branch by Abstraction 分支抽象、并行运行与数据同步、Big Bang vs 渐进式迁移决策、迁移风险评估与回滚方案、遗留系统封装与暴露',
  'high', 'expert', 'system-architect',
  ['strangler fig migration pattern','branch by abstraction','system migration strategy','big bang vs incremental migration','legacy system encapsulation'])

t('system-10', '跨系统数据流与数据契约治理',
  ['cross-system data flow','data contract','data ownership','data pipeline','data governance cross system'],
  '跨系统数据流建模、数据契约设计与版本管理、数据所有权与责任划分、Batch/准实时/实时数据管道设计、数据一致性保障策略',
  'high', 'advanced', 'system-architect',
  ['cross-system data flow design','data contract governance','data ownership architecture','data pipeline design patterns','cross-system data consistency'])

t('system-11', '企业应用集成 (EAI) vs 微服务决策框架',
  ['EAI vs microservices','integration decision','SOA legacy','monolithic to services','integration style selection'],
  'EAI 与微服务架构的适用场景对比、SOA 遗产系统处理策略、单体向微服务演进决策树、集成方式选型(共享库/API/消息/MQ)、混合架构设计原则',
  'medium', 'expert', 'system-architect',
  ['EAI vs microservices decision','SOA to microservices migration','integration style selection framework','monolith decomposition strategy','hybrid integration architecture'])

# C. 系统可靠性与容错 (4)
t('system-12', '系统级可靠性设计模式库',
  ['system reliability patterns','resilience patterns','bulkhead','circuit breaker','retry','fallback','timeout','hedged request'],
  '可靠性模式系统化设计(舱壁/熔断/重试/降级/超时/对冲请求)、模式间关系与组合策略、跨系统可靠性指标设计、可靠性模式与 SLA 映射',
  'high', 'expert', 'system-architect',
  ['system reliability design patterns','bulkhead circuit breaker patterns','resilience patterns architecture','reliability vs performance trade-off','SLA reliability design'])

t('system-13', '降级模式与优雅退化策略设计',
  ['graceful degradation','degraded mode','partial functionality','fallback strategy','functionality matrix'],
  '降级策略层次设计(功能/性能/体验)、功能矩阵与降级矩阵定义、核心功能 vs 非核心功能识别、降级触发条件与恢复策略、用户感知降级通知设计',
  'high', 'advanced', 'system-architect',
  ['graceful degradation design','degraded mode architecture','fallback strategy design','functionality degradation matrix','partial system availability'])

t('system-14', '系统健康度评估与决策框架',
  ['system health score','health evaluation','dependency health','cascade failure prevention','circuit breaker threshold'],
  '系统健康度评分模型设计、依赖系统健康状态评估、级联故障预防机制、熔断阈值设计逻辑、健康状态仪表盘与告警联动',
  'high', 'advanced', 'system-architect',
  ['system health score design','cascade failure prevention','dependency health monitoring','circuit breaker threshold design','system health dashboard'])

t('system-15', '分布式追踪与跨系统调用链分析',
  ['distributed tracing','end-to-end tracing','trace analysis','causal chain','cross-system trace'],
  '全链路追踪架构设计(Trace/Span/Event)、跨系统调用链建模、因果链分析与根因定位、Trace 数据存储与查询、追踪采样策略与开销控制',
  'high', 'advanced', 'system-architect',
  ['distributed tracing architecture','end-to-end trace design','trace causality analysis','cross-system tracing','trace sampling strategy'])

# D. 系统安全与合规 (4)
t('system-16', '零信任架构设计与实施路线',
  ['Zero Trust Architecture','ZTA','never trust always verify','microsegmentation','identity based segmentation'],
  '零信任核心原则(永不信任/始终验证)、微分段(Microsegmentation)设计、基于身份的访问控制(IBAC)、零信任实施路线图(从 VPN 到 ZTA)、零信任与现有安全架构的融合',
  'high', 'expert', 'system-architect',
  ['Zero Trust Architecture design','microsegmentation security','ZTA implementation roadmap','identity based access control','Zero Trust vs VPN'])

t('system-17', '威胁建模与安全架构评审',
  ['threat modeling','STRIDE','PASTA','attack surface','security review','architecture security assessment'],
  'STRIDE/PASTA 威胁建模方法论、攻击面分析(Attack Surface)、数据流安全分析(DFD)、威胁建模工具(Threat Dragon/Microsoft TMT)、安全架构评审流程与checklist',
  'high', 'expert', 'system-architect',
  ['threat modeling methodology','STRIDE security','attack surface analysis','PASTA threat modeling','security architecture review'])

t('system-18', '跨安全域数据交换架构',
  ['cross-domain security','data diode','air gap','DMZ','secure data exchange','data sovereignty'],
  '跨域数据交换模式(数据二极管/气隙/DMZ)、安全域划分与信任边界、数据主权与合规要求、跨域数据脱敏与加密、DMZ 架构设计',
  'medium', 'expert', 'system-architect',
  ['cross-domain security architecture','data diode design','DMZ architecture','secure data exchange patterns','data sovereignty compliance'])

t('system-19', '合规需求到技术架构的映射',
  ['compliance mapping','regulatory requirements','GDPR ISO27001','compliance to architecture','control mapping'],
  '合规框架(等保/GDPR/ISO27001/SOC2)到技术架构的映射、控制项识别与优先级、证据收集与合规审计、可自动化控制的合规项识别',
  'medium', 'expert', 'system-architect',
  ['compliance requirements architecture mapping','GDPR technical controls','ISO27001 architecture design','compliance automation','regulatory compliance architecture'])

# E. 系统治理与生命周期 (3)
t('system-20', '架构守护与合规检查自动化',
  ['architecture governance','guardrails','compliance check','automated governance','architecture rules'],
  '架构守护原则与规则定义、架构合规检查自动化(代码扫描/设计审查)、Gatekeeper 模式与审批流、架构约束与创新平衡、Architecture-as-Code 实践',
  'medium', 'advanced', 'system-architect',
  ['architecture governance automation','guardrails design','automated architecture compliance','architecture as code','architecture review automation'])

t('system-21', '系统退役与数据归档策略',
  ['system retirement','decommission','data archival','legacy system','end of life','data retention'],
  '系统退役评估标准、退役执行流程与checklist、数据归档策略(热/冷/删除)、合规留存要求、遗留系统维护成本评估与决策',
  'medium', 'advanced', 'system-architect',
  ['system retirement strategy','data archival best practices','legacy system decommission','end of life planning','data retention compliance'])

t('system-22', '架构知识管理与团队能力建设',
  ['architecture knowledge','knowledge management','architecture documentation','team capability','architecture training'],
  '架构知识库设计(ADRs/架构图/决策记录)、知识传承与文档化、团队架构能力评估与培养、架构复盘会议实践、架构书籍与论文学习路径',
  'medium', 'advanced', 'system-architect',
  ['architecture knowledge management','architecture documentation best practices','team architecture capability','architecture knowledge transfer','architecture training program'])

# F. 系统性能与容量 (2)
t('system-23', '端到端性能建模与容量规划',
  ['end-to-end performance','capacity planning','performance modeling','throughput','bottleneck analysis'],
  '端到端性能建模(请求路径/响应时间分解)、系统瓶颈识别与量化、容量规划方法论(当前/峰值/未来)、性能预算(Performance Budget)、成本与性能权衡分析',
  'high', 'expert', 'system-architect',
  ['end-to-end performance modeling','capacity planning methodology','system bottleneck analysis','performance budget design','cost performance trade-off'])

t('system-24', '多租户系统的隔离与配额设计',
  ['multi-tenant isolation','resource quota','tenant capacity','shared vs dedicated','cost allocation tenant'],
  '多租户隔离级别设计(数据库/Schema/服务/实例)、资源配额管理(计算/存储/请求量)、租户容量模型与计费、隔离级别与成本效率的权衡',
  'high', 'expert', 'system-architect',
  ['multi-tenant isolation architecture','resource quota management','tenant capacity planning','multi-tenant cost allocation','shared vs dedicated architecture'])

# G. 领域驱动与系统化设计 (2)
t('system-25', '限界上下文与系统边界的映射实践',
  ['bounded context mapping','context map','DDD strategic design','system boundary alignment','anticorruption layer'],
  '限界上下文到系统边界的映射方法、Context Map 模式(共享内核/客户/供应商/防腐层)、上下文映射与系统集成的关系、领域事件在跨系统流转中的应用',
  'high', 'expert', 'system-architect',
  ['bounded context mapping','context map patterns','DDD strategic design system','anticorruption layer design','domain event cross-system'])

t('system-26', '系统可观测性架构设计规范',
  ['system observability architecture','unified observability','metric trace log correlation','observability data model'],
  '统一的系统可观测性架构设计、日志/指标/追踪的关联分析、可观测性数据模型设计(RED/USE 方法)、跨系统追踪上下文传播、O11y 工具链选型',
  'high', 'expert', 'system-architect',
  ['system observability architecture','unified metric trace log','observability data model','cross-system trace context','O11y toolchain design'])

# ================================================================
# 二、tech-architect 补充: 30 -> 36 (+6)
# ================================================================

t('tech-arch-31', '架构决策框架与 Trade-off 分析方法',
  ['architecture decision framework','trade-off analysis','architectural decision','cost benefit analysis','decision matrix'],
  '架构决策方法论(ADR/决策树/成本收益分析)、Trade-off 矩阵设计(性能/成本/复杂度/安全性权衡)、决策评审会流程、NFR 到架构方案的映射、决策后悔药与回滚策略',
  'high', 'expert', 'tech-architect',
  ['architecture decision framework','trade-off analysis methodology','architectural decision making','NFR to architecture mapping','cost benefit architecture'])

t('tech-arch-32', '多云与混合云架构设计',
  ['multi-cloud','hybrid cloud','cloud portability','cloud vendor lock-in','multi-cloud networking'],
  '多云战略与混合云架构设计、云厂商解耦策略(容器化/无服务器/标准接口)、跨云网络架构(专线/VPN/SD-WAN)、多云数据同步与一致性、成本优化(按需/预留/ Spot 组合)',
  'high', 'expert', 'tech-architect',
  ['multi-cloud architecture design','hybrid cloud strategy','cloud portability architecture','multi-cloud networking','cloud vendor lock-in avoidance'])

t('tech-arch-33', '无服务器架构 (Serverless/FaaS) 设计',
  ['Serverless','FaaS','AWS Lambda','function as a service','serverless architecture patterns'],
  'Serverless 架构模式(事件驱动/编排/编排对比)、函数设计原则(单一职责/冷启动/超时处理)、Serverless 与容器/VM 的选型决策、成本模型(按调用/按时间)与优化、FaaS 与 Backend-as-a-Service(BaaS) 组合',
  'high', 'expert', 'tech-architect',
  ['Serverless architecture design','AWS Lambda design patterns','FaaS vs container decision','serverless cost optimization','function as a service patterns'])

t('tech-arch-34', '低代码与无代码平台架构设计',
  ['low code platform architecture','no code','visual development','workflow engine','extensibility design'],
  '低代码/无代码平台架构设计、运行时与设计时架构分离、可视化流程引擎设计、扩展机制(脚本/API/插件)、平台稳定性与性能保障、多租户隔离设计',
  'medium', 'expert', 'tech-architect',
  ['low code platform architecture','no code platform design','workflow engine architecture','extensibility design patterns','low code multi-tenant'])

t('tech-arch-35', '消息中间件深度选型对比',
  ['Kafka vs RabbitMQ vs RocketMQ vs Pulsar','message queue comparison','messaging middleware selection','exactly once','order guarantee'],
  'Kafka/RabbitMQ/RocketMQ/Pulsar 深度对比(吞吐量/延迟/顺序保证/事务/生态)、Exactly-Once 语义实现差异、延迟消息与优先级队列、消息持久化策略、选型决策矩阵',
  'high', 'expert', 'tech-architect',
  ['Kafka vs RabbitMQ comparison','message queue selection matrix','Kafka exactly once semantics','RocketMQ delay message','Pulsar architecture comparison'])

t('tech-arch-36', '边缘计算与 CDN 逻辑下沉架构',
  ['edge computing','CDN','edge node','fog computing','content delivery optimization'],
  '边缘计算架构设计(边缘节点/边缘应用/边缘自治)、CDN 逻辑下沉设计(动态内容边缘化)、边缘与中心云的协同模式、边缘计算场景(IoT/实时分析/AR)、边缘安全与合规',
  'medium', 'expert', 'tech-architect',
  ['edge computing architecture design','CDN edge node design','fog computing architecture','edge cloud collaboration','edge computing security'])

# ================================================================
# 三、devops-engineer 补充: 20 -> 25 (+5)
# ================================================================

t('devops-21', 'Kubernetes Operator 模式与自定义控制器',
  ['Kubernetes Operator','operator pattern','custom controller','CRD','Kubernetes extensibility'],
  'Operator 模式原理与使用场景、Custom Resource Definition(CRD) 设计、Operator SDK 与 controller-runtime、Operator 开发最佳实践(幂等/并发安全)、社区 Operator 生态与选型',
  'medium', 'expert', 'devops-engineer',
  ['Kubernetes Operator pattern','CRD custom resource design','Operator SDK best practices','Kubernetes controller development','Operator vs Helm comparison'])

t('devops-22', 'Kubernetes 安全策略与网络策略',
  ['Kubernetes security','PSP','NetworkPolicy','Pod Security Standards','RBAC Kubernetes'],
  'Kubernetes Pod Security Standards(PSS)与 Pod Security Policy(PSP)、NetworkPolicy 网络隔离设计、RBAC 权限模型最小权限原则、服务账号与 Secret 安全、运行时安全(RuntimeClass/SecComp)',
  'high', 'advanced', 'devops-engineer',
  ['Kubernetes security best practices','Pod Security Standards','Kubernetes NetworkPolicy','RBAC Kubernetes design','Kubernetes secret security'])

t('devops-23', 'Kubernetes 存储编排与有状态应用',
  ['Kubernetes storage','StatefulSet','PersistentVolume','storage class','CSI driver'],
  'Kubernetes 存储架构(PV/PVC/StorageClass)、StatefulSet 有状态应用管理、CSI(Container Storage Interface)驱动开发、存储调度与拓扑感知、本地持久化存储(Local PV)与性能优化',
  'medium', 'advanced', 'devops-engineer',
  ['Kubernetes storage architecture','StatefulSet best practices','CSI driver development','PersistentVolume design','Kubernetes local storage optimization'])

t('devops-24', 'Internal Developer Platform 与 Backstage 实践',
  ['Internal Developer Platform','IDP','Backstage','Developer Experience','Golden Path','platform engineering'],
  'Internal Developer Platform(IDP)设计原则、Backstage 实践(软件目录/模板/Scaffold)、Golden Path(黄金路径)设计、Developer Experience 度量(DORA/XSpace)、IDP 技术选型与演进',
  'high', 'advanced', 'devops-engineer',
  ['Internal Developer Platform design','Backstage best practices','Golden Path developer','Developer Experience metrics','IDP architecture'])

t('devops-25', 'Terraform Provider 开发与 IaC 测试',
  ['Terraform Provider development','IaC testing','Terratest','policy as code','IaC security scanning'],
  'Terraform Provider 插件开发流程、IaC 测试框架(Terratest/Puppet spec)、Policy-as-Code(OPA/Sentinel)集成、IaC 安全扫描(Checkov/Tfsec)、IaC 变更管理与审批流',
  'medium', 'advanced', 'devops-engineer',
  ['Terraform Provider development','IaC testing best practices','Terratest framework','Policy as Code IaC','IaC security scanning'])

# ================================================================
# 四、frontend-developer 补充: 51 -> 55 (+4)
# ================================================================

t('frontend-49', 'Islands 架构与 Partial Hydration 设计',
  ['Islands architecture','partial hydration',' Astro','Qwik','progressive hydration','interactive island'],
  'Islands 架构原理与适用场景(内容密集型 vs 交互密集型)、Partial Hydration 设计(渐进式水合)、岛屿隔离与状态管理、SSR 水合性能优化(Streaming/懒水合)',
  'high', 'expert', 'frontend-developer',
  ['Islands architecture design','partial hydration best practices','Astro islands patterns','progressive hydration','SSR hydration optimization'])

t('frontend-50', 'Module Federation 深度实践',
  ['Module Federation','webpack module federation','micro frontend runtime','shared dependencies','version management'],
  'Module Federation 运行时联邦设计、共享依赖策略(Shared Modules/Remotes)、版本协商与动态更新、应用间状态共享与隔离、Module Federation 在 Vue/React/Angular 中的差异',
  'high', 'expert', 'frontend-developer',
  ['Module Federation deep dive','webpack Module Federation best practices','micro frontend runtime','Module Federation shared dependencies','version management MF'])

t('frontend-51', 'CDN 架构设计与性能优化',
  ['CDN architecture','content delivery network','edge caching','cache invalidation','origin shield'],
  'CDN 架构设计(Anycast/边缘节点/回源策略)、缓存策略设计(Cache-Control/Edge TTL)、缓存失效机制(被动失效/主动PUSH)、Origin Shield 与多级 CDN、CDN 安全配置(WAF/DDoS/鉴权)',
  'high', 'advanced', 'frontend-developer',
  ['CDN architecture design','content delivery optimization','CDN cache invalidation','edge caching strategies','CDN security configuration'])

t('frontend-52', 'BFF 模式深度实践与聚合层设计',
  ['BFF pattern','Backend for Frontend','API aggregation','field pruning','response transformation'],
  'BFF 职责边界与路由策略、API 聚合与字段裁剪、数据格式转换(GraphQL REST)、BFF 层缓存设计、BFF 监控与性能优化(链路追踪/P99)',
  'high', 'advanced', 'frontend-developer',
  ['BFF pattern deep dive','Backend for Frontend design','API aggregation best practices','BFF caching strategy','BFF performance monitoring'])

# ================================================================
# 五、qa-engineer 补充: 25 -> 28 (+3)
# ================================================================

t('qa-26', 'OpenTelemetry 集成与可观测性测试',
  ['OpenTelemetry','OTel','observability testing','trace testing','metric testing'],
  'OpenTelemetry 全链路埋点集成、追踪数据质量测试(span/属性/因果链)、指标与日志的关联测试、OTel SDK 配置与数据采样、合规与性能开销测试',
  'medium', 'advanced', 'qa-engineer',
  ['OpenTelemetry testing','observability test design','trace data quality testing','OTel SDK configuration','observability performance testing'])

t('qa-27', '架构可测试性设计与测试策略',
  ['testability architecture','testable design','dependency injection','mocking strategy','contract testing architecture'],
  '架构可测试性设计原则(依赖注入/接口抽象/可插拔)、Mock 策略与 Mock 服务器设计、Contract 测试在架构中的位置、测试金字塔与架构的匹配、遗留系统的可测试性改造',
  'high', 'advanced', 'qa-engineer',
  ['testable architecture design','testability patterns','mocking strategy design','contract testing architecture','legacy system testability'])

t('qa-28', '系统级端到端测试策略设计',
  ['system E2E testing','end-to-end strategy','synthetic monitoring','chaos testing integration','production testing'],
  '系统级 E2E 测试策略(用户旅程/关键路径)、Synthetic Monitoring 与探针设计、混沌测试与 E2E 的结合、Production 测试策略(Shadow/Canary/Feature Flag)、测试数据管理与环境治理',
  'high', 'advanced', 'qa-engineer',
  ['system E2E testing strategy','synthetic monitoring design','chaos testing E2E','production testing patterns','E2E test data management'])

# ================================================================
# 追加到 topics.json
# ================================================================

topics.extend(new_topics)

print('Summary:')
counts = {}
for nt in new_topics:
    counts[nt['target_skill']] = counts.get(nt['target_skill'], 0) + 1
for skill, cnt in sorted(counts.items()):
    before = len([t for t in topics if t['target_skill']==skill and t not in new_topics])
    print(f'  {skill}: {before} -> {before+cnt} (+{cnt})')
print(f'Total new: {len(new_topics)}')
print(f'Total topics: {len(topics)}')

with open('references/topics.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print('Saved.')
