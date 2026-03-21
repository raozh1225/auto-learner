# Auto-Learner 真实测试优化报告

**测试时间**: 2026-03-21  
**测试模式**: 真实 LLM (复杂用例)  
**报告版本**: v1.0

---

## 一、测试结果概览

### 1.1 测试配置

| 参数 | 值 |
|------|-----|
| 测试命令 | `python scripts/real_e2e_tester.py --real --timeout 3600 --case complex` |
| LLM 模型 | qwen3.5-35b-a3b |
| LLM 超时 | 3600 秒 |
| 测试用例 | 免费影视网站 (复杂) |

### 1.2 产出物质量

| 文件 | 状态 | 字符数 | 质量评级 |
|------|------|--------|---------|
| prd.md | ✅ 完成 | 6,126 | 优秀 |
| api_spec.yaml | ❌ 不完整 | 20 | 极差 |
| database_schema.sql | ❌ 不完整 | 120 | 极差 |
| backend/main.py | ❌ 未生成 | 0 | 极差 |
| frontend/App.tsx | ❌ 未生成 | 0 | 极差 |
| docker-compose.yaml | ❌ 未生成 | 0 | 极差 |

### 1.3 整体评估

| 指标 | 值 | 评价 |
|------|-----|------|
| 完成率 | 16.7% (1/6) | 严重不足 |
| 平均质量 | N/A | 需改进 |
| LLM 连接 | ✅ 正常 | - |
| 测试完成 | ⚠️ 超时中断 | - |

---

## 二、问题分析

### 2.1 核心问题

#### 问题 1: LLM 返回格式不一致

**现象**: 
- PRD 生成成功，返回了完整的 content
- API 规格只返回了 "Directly output YAML"，没有实际内容
- 数据库文件返回了 reasoning_content 片段

**原因分析**:
```
qwen3.5-35b-a3b 模型的输出格式不稳定：
- 有时返回 content（实际内容）
- 有时返回 reasoning_content（思考过程）
- 不同 prompt 导致不同的输出格式
```

**影响**: 
- 产出物质量不可预测
- 测试结果不稳定

#### 问题 2: reasoning_content 提取逻辑不完善

**现象**:
```python
# llm_client.py 中的提取逻辑
def _extract_answer_from_reasoning(self, reasoning: str) -> str:
    # 从 reasoning_content 中提取实际答案
    # 但提取效果不理想
```

**原因分析**:
- reasoning_content 格式多变
- 提取正则表达式不够健壮
- 缺少对多种格式的支持

#### 问题 3: max_tokens 设置不当

**现象**:
- 不同文档类型使用不同的 max_tokens
- 有些设置过小导致输出截断

**当前设置**:
```python
generate_prd(prompt, max_tokens=3000)
generate_api_spec(prompt, max_tokens=2500)
generate_db_schema(prompt, max_tokens=2000)
generate_backend(prompt, max_tokens=3000)
```

#### 问题 4: Prompt 设计问题

**现象**:
- "直接输出 YAML，不要解释" 导致 LLM 生成 "Directly output YAML"
- LLM 理解 prompt 存在歧义

**问题 Prompt 示例**:
```python
prompt = f"""你是资深 API 设计师。生成 OpenAPI 3.0 YAML 格式的 API 规格：

需求：
{requirement}

直接输出 YAML，不要解释。
"""
```

### 2.2 次要问题

| 问题 | 描述 | 影响 |
|------|------|------|
| 超时处理 | 复杂请求超时 | 测试中断 |
| 错误恢复 | LLM 失败后回退到 mock | 产出物不一致 |
| 日志不足 | 未记录 LLM 原始响应 | 难以调试 |

---

## 三、改进建议

### 3.1 高优先级改进

#### 改进 1: 统一 LLM 输出处理

**目标**: 确保所有 LLM 响应都被正确解析

**方案**:
```python
def _call_llm(self, prompt, max_tokens=2000):
    """调用 LLM 并确保获取有效内容"""
    if not self.client:
        return None
    
    try:
        result = self.client.chat(prompt, max_tokens=max_tokens)
        content = result.get("content", "")
        
        # 验证内容有效性
        if not content or len(content) < 50:
            # 重试一次
            result = self.client.chat(prompt, max_tokens=max_tokens)
            content = result.get("content", "")
        
        # 过滤无效内容
        if content in ["Directly output YAML", "Directly output SQL"]:
            return None
        
        return content
    except Exception as e:
        print(f"    ⚠️ LLM 调用失败: {e}")
        return None
```

#### 改进 2: 优化 Prompt 设计

**目标**: 避免歧义，提高 LLM 理解准确性

**方案**:
```python
# 改进前
prompt = f"""你是资深 API 设计师。生成 OpenAPI 3.0 YAML 格式的 API 规格：

需求：
{requirement}

直接输出 YAML，不要解释。
"""

# 改进后
prompt = f"""你是资深 API 设计师。

任务：为以下需求生成 OpenAPI 3.0 YAML 格式的 API 规格文档。

需求：
{requirement}

要求：
1. 输出完整的 OpenAPI 3.0 规范
2. 包含所有路径定义
3. 包含请求/响应模式
4. 使用 YAML 格式
5. 不要添加任何解释文字

开始输出：
```yaml
openapi: 3.0.0
info:
  title: 
"""
```

#### 改进 3: 增加内容验证

**目标**: 确保生成的内容符合预期格式

**方案**:
```python
def validate_content(content: str, content_type: str) -> bool:
    """验证生成内容的有效性"""
    if not content or len(content) < 100:
        return False
    
    validators = {
        "yaml": lambda c: "openapi:" in c or "paths:" in c,
        "sql": lambda c: "CREATE TABLE" in c or "CREATE TABLE IF NOT EXISTS" in c,
        "python": lambda c: "def " in c or "class " in c or "import " in c,
        "tsx": lambda c: "export" in c or "function" in c or "const" in c,
    }
    
    validator = validators.get(content_type, lambda c: True)
    return validator(content)
```

### 3.2 中优先级改进

#### 改进 4: 调整 max_tokens

| 文档类型 | 当前值 | 建议值 | 说明 |
|---------|--------|--------|------|
| PRD | 3000 | 4000 | 需要更多详细内容 |
| API 规格 | 2500 | 3000 | YAML 结构较长 |
| 数据库 | 2000 | 2500 | 需要完整表定义 |
| 后端代码 | 3000 | 4000 | 需要完整代码结构 |
| 前端代码 | 3000 | 4000 | 需要完整组件 |
| 部署配置 | 2000 | 2000 | 当前足够 |

#### 改进 5: 增强错误处理

**方案**:
```python
def generate_artifact(self, requirement, skill_context, artifact_type):
    """通用的产出物生成方法"""
    max_retries = 2
    
    for attempt in range(max_retries):
        try:
            content = self._call_llm(prompt, max_tokens=4000)
            
            if validate_content(content, artifact_type):
                return content
            
            print(f"    ⚠️ 第 {attempt+1} 次生成内容无效，重试...")
        except Exception as e:
            print(f"    ⚠️ 第 {attempt+1} 次生成失败: {e}")
    
    print(f"    ❌ {artifact_type} 生成失败，使用模板")
    return self._mock_content(artifact_type, requirement)
```

#### 改进 6: 添加调试日志

**方案**:
```python
def _call_llm(self, prompt, max_tokens=2000):
    """调用 LLM 并记录调试信息"""
    if not self.client:
        return None
    
    # 记录请求
    logger.debug(f"LLM 请求: prompt={prompt[:100]}..., max_tokens={max_tokens}")
    
    try:
        result = self.client.chat(prompt, max_tokens=max_tokens)
        
        # 记录响应
        logger.debug(f"LLM 响应: content_len={len(result.get('content', ''))}")
        logger.debug(f"LLM 响应详情: {json.dumps(result, ensure_ascii=False)[:500]}")
        
        return result.get("content", "")
    except Exception as e:
        logger.error(f"LLM 调用失败: {e}")
        return None
```

### 3.3 低优先级改进

#### 改进 7: 支持多种 LLM 模型

**目标**: 提高输出质量的稳定性

**方案**: 
- 支持配置多个 LLM 模型
- 对不同类型的任务使用不同模型
- 实现模型故障转移

#### 改进 8: 实现流式输出

**目标**: 支持长文本生成，避免截断

**方案**:
- 使用 streaming API
- 分段接收响应
- 实时保存中间结果

---

## 四、测试验证计划

### 4.1 单元测试

```python
def test_llm_output_format():
    """测试 LLM 输出格式处理"""
    client = LLMClient()
    
    # 测试正常响应
    result = client.chat("Say hello", max_tokens=50)
    assert result.get("content") or result.get("reasoning_content")
    
    # 测试长文本响应
    result = client.chat("Write a long story", max_tokens=1000)
    assert len(result.get("content", "")) > 100
```

### 4.2 集成测试

```python
def test_real_e2e_generation():
    """测试实际产出生成"""
    generator = RealArtifactGenerator(use_mock=False, timeout=600)
    
    # 测试 PRD 生成
    prd = generator.generate_prd("用户登录系统", {})
    assert len(prd) > 500
    assert "需求" in prd or "功能" in prd
    
    # 测试 API 规格生成
    api_spec = generator.generate_api_spec("用户登录系统", {})
    assert "openapi" in api_spec or "paths" in api_spec
```

### 4.3 端到端测试

```bash
# 运行完整测试
python scripts/real_e2e_tester.py --real --timeout 600 --case simple

# 验证产出物
ls output/artifacts/{test_id}/
# 应包含：prd.md, api_spec.yaml, database_schema.sql, etc.
```

---

## 五、实施计划

### 5.1 第一阶段（1-2天）

- [ ] 改进 1: 统一 LLM 输出处理
- [ ] 改进 2: 优化 Prompt 设计
- [ ] 改进 3: 增加内容验证

### 5.2 第二阶段（2-3天）

- [ ] 改进 4: 调整 max_tokens
- [ ] 改进 5: 增强错误处理
- [ ] 改进 6: 添加调试日志

### 5.3 第三阶段（1周）

- [ ] 改进 7: 支持多种 LLM 模型
- [ ] 改进 8: 实现流式输出

---

## 六、预期效果

### 6.1 改进前

| 指标 | 值 |
|------|-----|
| 产出完成率 | 16.7% |
| 平均质量 | N/A |
| 测试成功率 | 低 |

### 6.2 改进后（预期）

| 指标 | 预期值 |
|------|--------|
| 产出完成率 | > 90% |
| 平均质量 | > 75/100 |
| 测试成功率 | > 80% |

---

## 七、结论

本次真实测试揭示了 Auto-Learner 系统在以下方面的不足：

1. **LLM 输出处理**: 对 reasoning_content 格式的处理不完善
2. **Prompt 设计**: 部分 prompt 存在歧义，导致 LLM 理解错误
3. **内容验证**: 缺少对生成内容的有效性验证
4. **错误处理**: LLM 失败时的恢复机制不够健壮

通过实施本报告中的改进建议，预计可将产出完成率从 16.7% 提升至 90% 以上，显著提高系统的可靠性和实用性。

---

**报告生成时间**: 2026-03-21 08:45  
**报告生成者**: Auto-Learner 深度分析系统
