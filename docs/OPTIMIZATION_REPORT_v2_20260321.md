# Auto-Learner 真实测试深度优化报告 v2.0

**测试时间**: 2026-03-21  
**测试模式**: 真实 LLM (复杂用例)  
**报告版本**: v2.0  
**分析基础**: 产出物 20260321_084545

---

## 一、测试执行概况

### 1.1 测试配置

| 参数 | 值 |
|------|-----|
| 测试命令 | `python scripts/real_e2e_tester.py --real --timeout 3600 --case complex` |
| LLM 模型 | qwen3.5-35b-a3b |
| LLM 超时 | 3600 秒 (已修复动态超时问题) |
| 测试用例 | 免费影视网站 (复杂) |
| 执行状态 | ⚠️ 部分完成 (超时中断) |

### 1.2 产出物分析

| 文件 | 大小 | 有效内容 | 质量评级 |
|------|------|---------|---------|
| prd.md | 7,138 字节 | ~63行有效 + 混入reasoning | ⚠️ 部分合格 |
| api_spec.yaml | 322 字节 | 无有效内容 | ❌ 不合格 |
| database_schema.sql | 0 | 未生成 | ❌ 未完成 |
| backend/main.py | 0 | 未生成 | ❌ 未完成 |
| frontend/App.tsx | 0 | 未生成 | ❌ 未完成 |
| docker-compose.yaml | 0 | 未生成 | ❌ 未完成 |

**完成率**: ~16.7% (1/6，且质量不达标)

---

## 二、深度问题分析

### 2.1 核心问题：LLM 输出格式不稳定

#### 问题现象

```
PRD 文档结构分析:
├── 第 1-63 行: ✅ 有效 PRD 内容
├── 第 64-86 行: ⚠️ 重复/格式错误内容
└── 第 87-126 行: ❌ reasoning_content 混入
```

#### 根本原因

1. **content 和 reasoning_content 边界模糊**
   - qwen3.5-35b-a3b 模型的输出格式不稳定
   - 有时在 content 中返回完整内容
   - 有时在 reasoning_content 中返回思考过程

2. **内容拼接逻辑缺陷**
   ```python
   # 当前逻辑
   if not content and reasoning:
       content = self._extract_answer_from_reasoning(reasoning)
   ```
   - 只在 content 为空时提取 reasoning
   - 未处理 content 部分有效、部分无效的情况

3. **reasoning_content 提取不完善**
   - `_extract_answer_from_reasoning` 函数可能返回整个 reasoning
   - 缺少对思考模式关键词的过滤

### 2.2 Prompt 设计问题

#### 问题 Prompt (API 规格)

```python
prompt = f"""你是资深 API 设计师。生成 OpenAPI 3.0 YAML 格式的 API 规格：

需求：
{requirement}

直接输出 YAML，不要解释。
"""
```

**问题分析**:
1. "直接输出 YAML，不要解释" 被 LLM 理解为输出说明文字
2. 缺少具体的输出格式示例
3. 未明确要求起始代码块格式

#### 成功 Prompt (PRD)

```python
prompt = f"""你是资深产品经理。根据以下需求生成中文 PRD 文档：

需求：
{requirement}

参考模板：{templates}

直接输出完整 PRD，包含：产品概述、用户故事、功能需求、非功能需求、验收标准。
"""
```

**成功原因**:
1. 明确列出了需要包含的章节
2. 提供了参考模板结构
3. 角色定位清晰

### 2.3 测试中断问题

#### 中断原因

1. **单个文档生成时间过长**
   - 每个文档的 max_tokens 设置较大 (2000-3000)
   - LLM 响应时间不稳定

2. **缺少超时分段控制**
   - 整体测试超时 600 秒
   - 单个文档可能需要更长时间

3. **无进度保存机制**
   - 中断后无法继续
   - 必须从头开始

---

## 三、改进方案

### 3.1 高优先级改进

#### 改进 1: 增强内容验证和过滤

**目标**: 确保返回的内容是有效的业务内容，而非 reasoning

```python
def _validate_content(self, content: str, content_type: str) -> str:
    """验证并清理生成的内容"""
    if not content:
        return ""
    
    # 移除 reasoning 模式内容
    reasoning_patterns = [
        r'Thinking Process.*?(?=\n\n|\*\*|$)',
        r'\*\*.*?分析.*?\*\*.*?(?=\n\n|$)',
        r'\*\*.*?步骤.*?\*\*.*?(?=\n\n|$)',
        r'Draft Options.*?(?=\n\n|$)',
    ]
    
    for pattern in reasoning_patterns:
        content = re.sub(pattern, '', content, flags=re.DOTALL | re.IGNORECASE)
    
    # 验证内容类型
    validators = {
        'yaml': lambda c: 'openapi:' in c.lower() or 'paths:' in c.lower(),
        'sql': lambda c: 'create table' in c.lower() or 'insert into' in c.lower(),
        'python': lambda c: 'def ' in c or 'class ' in c or 'import ' in c,
        'tsx': lambda c: 'export' in c or 'function' in c or 'const' in c,
    }
    
    validator = validators.get(content_type, lambda c: len(c) > 100)
    
    if not validator(content):
        return ""
    
    return content.strip()
```

#### 改进 2: 优化 Prompt 设计

**API 规格 Prompt 改进**:

```python
prompt = f"""你是资深 API 设计师。

任务：为以下需求生成 OpenAPI 3.0 YAML 规格文档。

需求：
{requirement}

输出要求：
1. 必须以 "openapi: 3.0.0" 开头
2. 包含 info、paths、components 三个主要部分
3. 所有路径使用 RESTful 风格
4. 使用 YAML 格式，不要 JSON
5. 不要添加任何解释或说明

请直接输出以下格式的 YAML：

```yaml
openapi: 3.0.0
info:
  title: [项目名称]
  version: 1.0.0
paths:
  [路径定义]
components:
  schemas:
    [数据模型]
```
"""
```

**数据库结构 Prompt 改进**:

```python
prompt = f"""你是资深 DBA。

任务：为以下需求生成 PostgreSQL 建表语句。

需求：
{requirement}

输出要求：
1. 使用 CREATE TABLE IF NOT EXISTS 语法
2. 包含主键、外键、索引定义
3. 使用 VARCHAR 而非 TEXT
4. 添加必要的注释
5. 不要添加任何解释

请直接输出以下格式的 SQL：

```sql
-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    -- 字段定义
);
```
"""
```

#### 改进 3: 分段超时控制

```python
def run_test(self, case_id: str, timeout_per_doc: int = 300):
    """运行测试，支持分段超时"""
    test_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = os.path.join(ARTIFACTS_DIR, test_id)
    os.makedirs(output_dir, exist_ok=True)
    
    docs = [
        ("prd.md", self.generate_prd),
        ("api_spec.yaml", self.generate_api_spec),
        ("database_schema.sql", self.generate_db_schema),
        ("backend/main.py", self.generate_backend),
        ("frontend/App.tsx", self.generate_frontend),
        ("docker-compose.yaml", self.generate_deployment),
    ]
    
    results = {}
    for filename, generator in docs:
        print(f"\n[{len(results)+1}/{len(docs)}] 生成 {filename}...")
        
        try:
            content = generator(requirement, skill_context)
            content = self._validate_content(content, filename.split('.')[-1])
            
            if content:
                filepath = os.path.join(output_dir, filename)
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
                results[filename] = {"status": "success", "size": len(content)}
                print(f"    ✅ 已保存: {filename} ({len(content)} 字节)")
            else:
                results[filename] = {"status": "empty", "size": 0}
                print(f"    ⚠️ 内容为空: {filename}")
                
        except Exception as e:
            results[filename] = {"status": "error", "error": str(e)}
            print(f"    ❌ 生成失败: {filename} - {e}")
    
    return results
```

### 3.2 中优先级改进

#### 改进 4: 添加重试机制

```python
def generate_with_retry(self, generator, requirement, skill_context, max_retries=3):
    """带重试的生成方法"""
    for attempt in range(max_retries):
        try:
            content = generator(requirement, skill_context)
            content = self._validate_content(content, 'yaml')  # 根据类型验证
            
            if content:
                return content
            
            print(f"    ⚠️ 第 {attempt+1} 次生成内容无效，重试...")
        except Exception as e:
            print(f"    ⚠️ 第 {attempt+1} 次生成失败: {e}")
    
    return None
```

#### 改进 5: 增强日志记录

```python
def _call_llm(self, prompt, max_tokens=2000):
    """调用 LLM 并记录详细日志"""
    import logging
    logger = logging.getLogger(__name__)
    
    # 记录请求
    logger.info(f"LLM 请求: prompt_len={len(prompt)}, max_tokens={max_tokens}")
    
    try:
        result = self.client.chat(prompt, max_tokens=max_tokens)
        
        # 记录响应
        content = result.get("content", "")
        reasoning = result.get("reasoning_content", "")
        
        logger.info(f"LLM 响应: content_len={len(content)}, reasoning_len={len(reasoning)}")
        
        # 保存原始响应用于调试
        debug_dir = os.path.join(OUTPUT_DIR, "debug")
        os.makedirs(debug_dir, exist_ok=True)
        
        debug_file = os.path.join(debug_dir, f"llm_response_{int(time.time())}.json")
        with open(debug_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        return content
    except Exception as e:
        logger.error(f"LLM 调用失败: {e}")
        return None
```

### 3.3 低优先级改进

#### 改进 6: 支持模型切换

```python
# 配置不同任务使用不同模型
MODEL_CONFIG = {
    'prd': 'qwen3.5-35b-a3b',
    'api': 'gpt-4',  # 使用更稳定的模型生成 API 规格
    'database': 'qwen3.5-35b-a3b',
    'code': 'qwen3.5-35b-a3b',
}

def get_model_for_task(task_type: str) -> str:
    """根据任务类型获取模型"""
    return MODEL_CONFIG.get(task_type, 'qwen3.5-35b-a3b')
```

#### 改进 7: 流式输出支持

```python
def generate_with_stream(self, prompt, max_tokens=3000):
    """使用流式输出生成内容"""
    full_content = ""
    
    for chunk in self.client.stream_chat(prompt, max_tokens=max_tokens):
        if chunk.get("content"):
            full_content += chunk["content"]
        
        # 实时保存进度
        if len(full_content) % 500 == 0:
            self._save_progress(full_content)
    
    return full_content
```

---

## 四、测试验证计划

### 4.1 单元测试

```python
def test_content_validation():
    """测试内容验证功能"""
    generator = RealArtifactGenerator(use_mock=False)
    
    # 测试有效内容
    valid_yaml = "openapi: 3.0.0\ninfo:\n  title: Test"
    assert generator._validate_content(valid_yaml, 'yaml') == valid_yaml
    
    # 测试无效内容
    invalid_yaml = "Directly output YAML"
    assert generator._validate_content(invalid_yaml, 'yaml') == ""
    
    # 测试 reasoning 内容
    reasoning = "Thinking Process:\n1. Analyze the request"
    assert generator._validate_content(reasoning, 'yaml') == ""
```

### 4.2 集成测试

```python
def test_api_spec_generation():
    """测试 API 规格生成"""
    generator = RealArtifactGenerator(use_mock=False, timeout=600)
    
    requirement = "创建用户登录系统"
    skill_context = {}
    
    content = generator.generate_api_spec(requirement, skill_context)
    
    assert content is not None
    assert len(content) > 500
    assert 'openapi:' in content.lower()
    assert 'paths:' in content.lower()
```

### 4.3 端到端测试

```bash
# 运行简单用例测试
python scripts/real_e2e_tester.py --real --timeout 600 --case simple

# 验证产出物完整性
ls -la output/artifacts/{test_id}/
# 应包含 6 个文件，每个文件 > 1KB
```

---

## 五、实施计划

### 5.1 第一阶段（1-2天）

- [x] 修复动态超时问题 (已完成)
- [ ] 改进 1: 增强内容验证和过滤
- [ ] 改进 2: 优化 Prompt 设计
- [ ] 改进 3: 分段超时控制

### 5.2 第二阶段（2-3天）

- [ ] 改进 4: 添加重试机制
- [ ] 改进 5: 增强日志记录
- [ ] 单元测试和集成测试

### 5.3 第三阶段（1周）

- [ ] 改进 6: 支持模型切换
- [ ] 改进 7: 流式输出支持
- [ ] 性能优化和稳定性测试

---

## 六、预期效果

### 6.1 当前状态

| 指标 | 值 |
|------|-----|
| 产出完成率 | 16.7% (1/6) |
| 有效内容率 | ~50% (PRD部分有效) |
| 测试成功率 | 低 (超时中断) |

### 6.2 改进后预期

| 指标 | 预期值 |
|------|--------|
| 产出完成率 | > 90% |
| 有效内容率 | > 85% |
| 测试成功率 | > 80% |
| 平均质量得分 | > 75/100 |

---

## 七、风险评估

### 7.1 技术风险

| 风险 | 影响 | 概率 | 缓解措施 |
|------|------|------|---------|
| LLM 输出格式不稳定 | 高 | 高 | 内容验证 + 多次重试 |
| 模型响应时间过长 | 中 | 中 | 分段超时 + 进度保存 |
| reasoning_content 混入 | 中 | 高 | 增强过滤逻辑 |

### 7.2 业务风险

| 风险 | 影响 | 概率 | 缓解措施 |
|------|------|------|---------|
| 产出质量不达标 | 高 | 中 | Prompt 优化 + 质量检查 |
| 测试不稳定 | 中 | 中 | 重试机制 + 降级策略 |

---

## 八、结论

本次深度分析揭示了 Auto-Learner 系统在真实 LLM 场景下的核心问题：

### 关键发现

1. **LLM 输出格式不稳定** 是最主要的问题
   - content 和 reasoning_content 边界模糊
   - 不同 prompt 导致不同输出格式

2. **Prompt 设计需要优化**
   - 部分 prompt 存在歧义
   - 缺少具体的输出格式示例

3. **缺少内容验证机制**
   - 未验证生成内容的有效性
   - 无法过滤无效的 reasoning 内容

4. **测试流程需要改进**
   - 缺少分段超时控制
   - 无进度保存机制

### 优先级排序

1. **立即修复**: 内容验证和过滤逻辑
2. **短期优化**: Prompt 设计和分段超时
3. **中期增强**: 重试机制和日志记录
4. **长期规划**: 模型切换和流式输出

通过实施本报告中的改进方案，预计可将产出完成率从 16.7% 提升至 90% 以上，显著提高系统在真实场景下的可靠性。

---

**报告生成时间**: 2026-03-21 09:15  
**报告生成者**: Auto-Learner 深度分析系统  
**存档位置**: `docs/OPTIMIZATION_REPORT_v2_20260321.md`
