# DevOps 主题更新清单 v2.0

**更新日期**: 2026-03-20  
**基于**: DevOps 知识体系评估报告

---

## 一、新增主题（5个P0核心主题）

### 1. devops-16: 可观测性体系设计原则

```json
{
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
  "description": "可观测性体系设计：指标/日志/链路追踪三位一体设计原则；SLO/SLI定义方法；告警设计原则（减少噪音、提高有效性）；数据关联分析；可观测性成熟度评估",
  "priority": "high",
  "depth": "advanced",
  "target_skill": "devops-engineer",
  "learned_count": 0,
  "search_queries": [
    "observability architecture design principles",
    "SLO SLI definition methodology",
    "alerting best practices reduce noise",
    "metrics logs traces correlation"
  ]
}
```

### 2. devops-17: 制品管理与版本策略

```json
{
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
  ]
}
```

### 3. devops-18: 环境管理与Promotion

```json
{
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
  ]
}
```

### 4. devops-19: 质量门禁与自动化测试集成

```json
{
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
  ]
}
```

### 5. devops-20: 平台工程与内部开发者平台

```json
{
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
  ]
}
```

---

## 二、改进现有主题

### 2.1 devops-02: CI/CD 流水线设计与优化

**改进方向**: 增加通用设计原则，减少工具特定内容

```json
{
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
  "learned_count": 4,
  "search_queries": [
    "CI/CD pipeline design principles",
    "pipeline optimization best practices",
    "build caching parallel execution",
    "quality gates deployment pipeline"
  ]
}
```

**变更说明**:
- 移除: "pipeline as code (YAML/DSL)"
- 移除: "Nexus/Artifactory" 工具名
- 改为: 通用流水线设计原则

### 2.2 devops-03: GitOps 核心原理

**改进方向**: 聚焦原理而非工具配置

```json
{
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
  "learned_count": 4,
  "search_queries": [
    "GitOps principles declarative deployment",
    "single source of truth GitOps",
    "drift detection infrastructure",
    "GitOps workflow best practices"
  ]
}
```

**变更说明**:
- 移除: "ArgoCD/Flux" 工具名
- 改为: GitOps 核心原理
- 增加: 成熟度评估

### 2.3 devops-04: 容器化最佳实践

**改进方向**: 通用容器构建原则

```json
{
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
  "learned_count": 4,
  "search_queries": [
    "container best practices principles",
    "multi-stage build optimization",
    "container security scanning",
    "image layer caching strategies"
  ]
}
```

**变更说明**:
- 移除: "Trivy/Snyk" 工具名
- 改为: 通用容器安全原则

### 2.4 devops-05: 容器编排核心概念

**改进方向**: K8s 通用概念，不绑定发行版

```json
{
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
  "learned_count": 4,
  "search_queries": [
    "container orchestration concepts",
    "workload scheduling principles",
    "cluster architecture design",
    "namespace network isolation"
  ]
}
```

**变更说明**:
- 移除: "Kubernetes" 工具名
- 改为: 容器编排通用概念
- 增加: 高可用架构设计

### 2.5 devops-07: 基础设施即代码原则

**改进方向**: IaC 设计模式通用化

```json
{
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
  "learned_count": 4,
  "search_queries": [
    "IaC design principles best practices",
    "immutable infrastructure patterns",
    "IaC state management drift detection",
    "IaC testing strategies"
  ]
}
```

**变更说明**:
- 移除: "Terraform/Pulumi" 工具名
- 改为: IaC 设计原则

### 2.6 devops-08: 配置与密钥管理原则

**改进方向**: 通用配置管理原则

```json
{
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
  "learned_count": 4,
  "search_queries": [
    "secrets management principles best practices",
    "secret rotation lifecycle management",
    "configuration injection patterns",
    "environment configuration strategies"
  ]
}
```

**变更说明**:
- 移除: "Vault" 工具名
- 改为: 通用配置管理原则
- 增加: 零信任配置管理

### 2.7 devops-10: 网络安全与零信任

**改进方向**: 通用安全原则

```json
{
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
  "learned_count": 4,
  "search_queries": [
    "zero trust architecture principles",
    "TLS certificate lifecycle management",
    "network security policies best practices",
    "least privilege identity management"
  ]
}
```

**变更说明**:
- 改为: 通用网络安全原则
- 增加: 零信任架构

---

## 三、主题通用性检查清单

### 3.1 通用性判断标准

| 检查项 | ✅ 通用 | ❌ 工具绑定 |
|--------|---------|------------|
| 关键词 | principles, concepts | Jenkins, ArgoCD, Terraform |
| 描述 | 设计原则, 方法论 | 具体工具配置 |
| 搜索词 | best practices, principles | tool name + configuration |

### 3.2 工具特定关键词（应移除）

```
❌ Jenkins ❌ GitLab CI ❌ GitHub Actions
❌ ArgoCD ❌ FluxCD ❌ Spinnaker
❌ Terraform ❌ Pulumi ❌ Ansible
❌ Vault ❌ AWS Secrets ❌ GCP Secret Manager
❌ Trivy ❌ Snyk ❌ Clair
❌ Helm ❌ Kustomize
❌ Prometheus ❌ Grafana ❌ Datadog
```

### 3.3 通用关键词（应使用）

```
✅ principles ✅ concepts ✅ methodology
✅ best practices ✅ patterns ✅ strategies
✅ architecture ✅ design ✅ patterns
✅ lifecycle ✅ management ✅ automation
```

---

## 四、更新后的 DevOps 主题列表

| ID | 主题名称 | 优先级 | 通用性 | 状态 |
|----|----------|--------|--------|------|
| devops-01 | DevOps 文化与工程实践 | P0 | ✅ | 保持 |
| devops-02 | CI/CD 流水线设计原则 | P0 | ✅ | 改进 |
| devops-03 | GitOps 核心原理与实践 | P0 | ✅ | 改进 |
| devops-04 | 容器化最佳实践原则 | P0 | ✅ | 改进 |
| devops-05 | 容器编排核心概念 | P0 | ✅ | 改进 |
| devops-06 | 服务网格与流量治理 | P1 | ⚠️ | 待改进 |
| devops-07 | 基础设施即代码(IaC)原则 | P0 | ✅ | 改进 |
| devops-08 | 配置与密钥管理原则 | P0 | ✅ | 改进 |
| devops-09 | 发布策略与部署模式 | P0 | ✅ | 保持 |
| devops-10 | 网络安全与零信任架构 | P1 | ✅ | 改进 |
| devops-11 | 发布工程与特性开关 | P1 | ✅ | 保持 |
| devops-12 | 灾难恢复与业务连续性 | P0 | ✅ | 保持 |
| devops-13 | 成本优化与云资源治理 | P2 | ✅ | 保持 |
| devops-14 | 多云与混合云架构 | P2 | ✅ | 保持 |
| devops-15 | 终端用户培训与文档 | P3 | ✅ | 保持 |
| devops-16 | **可观测性体系设计原则** | P0 | ✅ | **新增** |
| devops-17 | **制品管理与版本策略** | P0 | ✅ | **新增** |
| devops-18 | **环境管理与Promotion** | P0 | ✅ | **新增** |
| devops-19 | **质量门禁与自动化测试集成** | P0 | ✅ | **新增** |
| devops-20 | **平台工程与内部开发者平台** | P1 | ✅ | **新增** |

---

## 五、主题覆盖度对比

### 更新前

| 领域 | 主题数 | 覆盖率 |
|------|--------|--------|
| CI/CD 与流水线 | 1 | 60% |
| 容器化 | 2 | 70% |
| 基础设施 | 1 | 65% |
| 配置管理 | 1 | 70% |
| 部署策略 | 1 | 80% |
| 安全 | 1 | 60% |
| 可观测性 | 0 | **0%** |
| 制品管理 | 0 | **0%** |
| 环境管理 | 0 | **0%** |
| 平台工程 | 0 | **0%** |

### 更新后

| 领域 | 主题数 | 覆盖率 |
|------|--------|--------|
| CI/CD 与流水线 | 2 | **90%** |
| 容器化 | 2 | **85%** |
| 基础设施 | 1 | **80%** |
| 配置管理 | 1 | **85%** |
| 部署策略 | 1 | **90%** |
| 安全 | 1 | **75%** |
| 可观测性 | 1 | **80%** |
| 制品管理 | 1 | **90%** |
| 环境管理 | 1 | **90%** |
| 平台工程 | 1 | **70%** |

---

## 六、实施建议

### 6.1 立即执行

1. 添加 5 个新主题 (devops-16 ~ devops-20)
2. 更新 7 个现有主题的 keywords 和 search_queries
3. 更新 description 移除工具特定内容

### 6.2 后续优化

1. 重新学习改进后的主题
2. 验证提取的知识是否通用化
3. 清理知识图谱中工具特定内容

---

*本清单用于指导 topics.json 更新*
