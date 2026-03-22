# Auto-Learner 变更日志

## 版本历史

- [v9.0](#v90---2026-03-22) - 2026-03-22
- [v8.0 (里程碑版本)](#v80---2026-03-22) - 2026-03-22
- [v7.0](#v70---2026-03-22) - 2026-03-22
- [v6.5](#v65---2026-03-22) - 2026-03-22
- [v6.0](#v60---2026-03-22) - 2026-03-22
- [v5.5](#v55---2026-03-22) - 2026-03-22
- [v5.4](#v54---2026-03-22) - 2026-03-22
- [v5.3](#v53---2026-03-22) - 2026-03-22
- [v5.2](#v52---2026-03-22) - 2026-03-22
- [v5.1](#v51---2026-03-22) - 2026-03-22
- [v5.0](#v50---2026-03-22) - 2026-03-22
- [v4.2](#v42---初始版本) - 初始版本

---

## v9.0 - 2026-03-22

**Dashboard 管理面板 v9.0 + 20轮前端深度评估**

### 新增功能

- **Web Dashboard 管理面板**
  - Flask 后端 API (`scripts/dashboard.py`)
  - 登录认证 (密码哈希)
  - XSS 防护 (HTML 转义)
  - 仪表盘统计展示
  - 配置信息查看
  - 知识图谱可视化 (SVG)
  - 主题列表 + 搜索 + 分页
  - 执行日志查看 + 过滤
  - 技能生成列表
  - 主题详情弹窗

- **前端文件**
  - `templates/login.html` - 登录页面 (CSP + XSS修复)
  - `templates/dashboard.html` - 主面板模板
  - `static/css/dashboard.css` - 完整样式表 (v9.0)
  - `static/js/dashboard.js` - 交互逻辑 (v9.0)

### 前端优化 (v9.0)

**性能优化**:
- API 请求重试机制 (指数退避，最多3次)
- 请求取消 (AbortController)
- 数据缓存 (CacheManager, TTL 60秒)
- 防抖搜索 (300ms debounce)
- 性能监控 (PerformanceMonitor)

**安全加固**:
- XSS 防护 (`{{ error | e }}`)
- CSP 内容安全策略
- fetch credentials 配置
- 表单验证增强

**用户体验**:
- Toast 通知系统
- 加载状态管理 (嵌套计数器)
- 区块切换动画 (fadeIn)
- Modal 弹窗动画 (scale + opacity)
- Section 淡入动画

**浏览器兼容**:
- CSS vendor 前缀 (-webkit, -moz, -ms, -o)
- Flexbox 降级方案
- 响应式断点 (1024px, 768px)
- 打印样式 (@media print)
- 减少动画支持 (prefers-reduced-motion)

### 20轮深度评估

- 生成 `docs/FRONTEND_ANALYSIS_v9.0_20260322.md`
- 覆盖代码架构、性能、安全、可访问性、响应式、测试等20个维度
- 识别 60+ 问题，优先级分类
- 提供短期/中期/长期改进路线图

### 环境配置

- `.env` 新增 Dashboard 配置项

### 后续工作

- ~~单元测试和 E2E 测试覆盖~~ ✅ 已完成
- ~~PWA 支持 (manifest + Service Worker)~~ ✅ 已完成
- ~~TypeScript 迁移评估~~ ✅ 已完成
- React/Vue 框架迁移评估

### 测试覆盖 ✅ 已完成

- `package.json` - Jest + Playwright 测试配置
- `tests/setup.js` - Jest 测试环境配置 (含 Response, fetch, localStorage mock)
- `static/js/tests/dashboard.test.js` - JavaScript 单元测试 **47个测试用例**
  - escapeHtml, debounce, formatDate, 分页, 配置常量
  - CacheManager, ToastManager, State, API.request
  - ErrorHandler, KnowledgeGraph
- `tests/test_dashboard.py` - Python API 测试 **18个测试用例**
  - XSS防护, 配置脱敏, 健康检查
  - 认证端点, 受保护端点
  - 数据清理, 日志解析
- `tests/e2e/dashboard.spec.js` - Playwright E2E 测试 **20+ 测试场景**
  - 登录, 导航, 配置, 主题, 日志, 弹窗, 响应式

### PWA 支持 ✅ 已完成

- `static/manifest.json` - PWA 应用清单
  - 主题色 #667eea, 深色背景 #1a1a2e
  - 图标 192x192, 512x512
- `static/js/sw.js` - Service Worker 离线支持
  - 静态资源缓存 (Cache-First)
  - API 请求缓存 (Network-First)
  - 离线降级页面
  - 推送通知预留
- `templates/dashboard.html` - 已添加 manifest 引用和 SW 注册

### TypeScript 评估 ✅ 已完成

- `docs/TYPESCRIPT_MIGRATION_ASSESSMENT.md` - 详细迁移评估报告
  - 迁移成本收益分析
  - 渐进式迁移策略
  - 推荐：延迟迁移，优先使用 JSDoc
  - 预估工时: 17小时

### 测试结果 ✅ 全部通过

| 测试类型 | 通过 | 失败 | 总计 |
|----------|------|------|------|
| JavaScript 单元测试 | 47 | 0 | ✅ |
| Python API 测试 | 18 | 0 | ✅ |

### 相关文档

- `docs/DEEP_ANALYSIS_v9.0_20260322.md` - Python项目深度分析
- `docs/FRONTEND_ANALYSIS_v9.0_20260322.md` - 前端20轮评估报告
- `docs/TYPESCRIPT_MIGRATION_ASSESSMENT.md` - TypeScript迁移评估

---

## v8.0 - 2026-03-22

**里程碑版本** - 50 轮深度评估完成

### 新增功能

- **秘密管理完善** - 环境变量读取机制
- **批处理优化** - GraphWriteBuffer 批量合并
- **缓存失效策略** - LRU 淘汰 + 过期时间
- **异常安全** - FallbackChain 降级链
- **文档生成** - 优化报告自动化

### 架构改进

- 知识图谱索引搜索 O(1)
- 线程池 max_workers 扩容至 4
- API Metrics 线程安全 (deque 限制)

### 测试

- 163 测试全部通过

---

## v7.0 - 2026-03-22

**输入验证强化**

### 新增功能

- **安全环境变量读取**
  ```python
  safe_get_int(env_var, default)
  safe_get_float(env_var, default)
  safe_get_bool(env_var, default)
  ```

### 配置更新

- `SEARXNG` - 安全函数
- `LLM` - 安全函数
- `LEARNING` - 安全函数
- `FULL_CONTENT_EXTRACTION` - 安全函数

---

## v6.5 - 2026-03-22

**状态管理与错误恢复**

### 新增功能

- **FallbackChain 类** - 降级处理链
- **circuit_breaker_protected 装饰器** - 熔断保护

### 性能优化

- **LRU 缓存淘汰**
  ```python
  MAX_CACHE_FILES = 1000
  _enforce_cache_size_limit()
  ```

---

## v6.0 - 2026-03-22

**API 设计、依赖管理与监控**

### 新增功能

- **APIResponse 增强**
  - 新增 `error_code` 字段
  - `success_response()` / `error_response()` 工厂方法
- **统一响应格式** - /api/health 使用 APIResponse 包装
- **pyproject.toml** - 标准 Python 包配置

### 依赖管理

- 移除 config.yaml 硬编码密钥
- 新增 pyproject.toml

### 监控告警

- **AlertThresholds 类** - 告警阈值配置
- **AlertManager 类** - 告警管理器

### 健康检查

- 熔断器状态
- 缓存统计
- 运行时间

---

## v5.5 - 2026-03-22

**第二轮评估完成**

### 优化轮次

- Round 11: API设计与数据建模
- Round 12: 依赖管理与部署
- Round 13: 国际化与可访问性
- Round 14: 监控告警与灾备
- Round 15: 代码组织与模块化
- Round 16: 技术债务清理
- Round 17: CI/CD与自动化
- Round 18: 性能分析与优化
- Round 19: 安全审计与合规
- Round 20: 最终验收

---

## v5.4 - 2026-03-22

**质量评估统一**

### 新增模块

- **quality_engine.py** - 统一质量评估引擎
  ```python
  class QualityEngine:
      def evaluate(extracted) -> QualityResult
      def calculate_score(extracted) -> float
  ```

### 集成更新

- `extraction_handler.py` - 使用 quality_engine
- `quality_integration.py` - 使用 quality_engine

### 测试增强

- 12 个安全函数测试 (TestSanitization)

---

## v5.3 - 2026-03-22

**并发安全优化**

### 并发缓冲

- **GraphWriteBuffer** - 批量合并知识
  ```python
  class GraphWriteBuffer:
      def add(knowledge) -> None
      def flush() -> int
  ```

### 句子截断

- 句子边界保护
- 避免截断中间句子

### 主题文件并发

- `_topic_file_lock = threading.RLock()`
- 并发读写保护

---

## v5.2 - 2026-03-22

**安全防护与熔断器**

### 安全防护

- **Prompt 注入防护**
  ```python
  sanitize_topic_input()  # 清理主题输入
  sanitize_content()     # 清理内容
  ```
- **危险字符移除** - `{`, `}`, `[`, `]`, `\`, `"`, `'`, etc.
- **注入模式检测** - ignore previous, disregard instructions

### HTTP 连接池

| 配置 | 修改前 | 修改后 |
|------|--------|--------|
| max_connections | 10 | **50** |
| max_keepalive | 5 | **20** |
| keepalive_expiry | 30s | **120s** |

### 熔断器完善

- 状态变化日志
- Half-Open 多次探测
- 原子操作保证

### 错误分类

- `is_retryable_error()` - 可重试 vs 不可重试

---

## v5.1 - 2026-03-22

**缓存统一与异常隔离**

### 缓存优化

- **统一缓存检查** - 单一入口
- **缓存加盐** - `_CACHE_SALT` 防止碰撞
- **缓存审计** - 命中率统计

### Monkey Patch 内移

- `patch_knowledge_graph_save()` 移入 knowledge_graph.py

### 异常隔离

- 并行处理中的异常捕获
- 单个报告失败不影响整体

---

## v5.0 - 2026-03-22

**全文提取与结构化优化**

### 新增模块

- **full_content_extractor.py** - 全文提取
  - 批量提取
  - 连接池复用
  - 句子边界截断

### 阈值调整

| 配置 | 修改前 | 修改后 |
|------|--------|--------|
| MIN_QUALITY | 0.4 | **0.6** |
| MIN_CONCEPTS | - | **5** |
| MIN_PRACTICES | - | **3** |

### 结构化提取

- **concepts** - level, definition, examples
- **practices** - steps, tools, pitfalls

---

## v4.2 - 初始版本

### 基础功能

- 知识图谱管理
- 主题管理
- LLM 客户端
- 质量评估
- 报告处理
- API 服务
- 搜索管理

---

## 统计数据

| 指标 | 数值 |
|------|------|
| 总版本数 | 11 |
| 评估轮次 | 50 |
| 测试数量 | 163 |
| 发现问题 | 150+ |
| 已修复问题 | 140+ |
| 新增文档 | 28 |

---

## 架构评分

| 维度 | v4.2 | v8.0 |
|------|------|------|
| 代码质量 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| 安全性 | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| 性能 | ⭐⭐ | ⭐⭐⭐⭐ |
| 可维护性 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| 可测试性 | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| 可观测性 | ⭐⭐ | ⭐⭐⭐⭐⭐ |

---

*文档生成时间: 2026-03-22*
*Auto-Learner 项目变更日志*
