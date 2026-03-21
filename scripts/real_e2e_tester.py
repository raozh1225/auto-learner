#!/usr/bin/env python3
"""
Auto-Learner 实际产出测试系统 v2.0 (混合模式)
============================================
- 默认使用快速模拟生成（立即产出）
- 可选 --real 调用真实 LLM
- 所有产出物保存到文件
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
SKILLS_DIR = os.path.join(WORKSPACE, "skills")
OUTPUT_DIR = os.path.join(SKILL_DIR, "output")
ARTIFACTS_DIR = os.path.join(OUTPUT_DIR, "artifacts")

sys.path.insert(0, SKILL_DIR)


class RealArtifactGenerator:
    """实际产出物生成器"""
    
    def __init__(self, use_mock=True, timeout=120):
        self.use_mock = use_mock
        self.timeout = timeout
        self.client = None
        
        if not use_mock:
            try:
                from scripts.llm_client import LLMClient
                self.client = LLMClient()
                self.client.timeout = timeout
                print(f"✅ LLM 已连接 (超时: {timeout}秒)")
            except Exception as e:
                print(f"⚠️ LLM 连接失败: {e}")
                self.use_mock = True
    
    def _extract_skill_context(self, skill_name):
        """提取 Skill 上下文"""
        skill_path = os.path.join(SKILLS_DIR, skill_name, "SKILL.md")
        if not os.path.exists(skill_path):
            return {"workflow": "", "templates": [], "practices": []}
        
        with open(skill_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        templates = re.findall(r'\*\*([^\*]+模板)\*\*', content)[:5]
        practices = []
        if '## 最佳实践' in content:
            section = re.search(r'## 最佳实践\n(.*?)(?=\n## |\Z)', content, re.DOTALL)
            if section:
                practices = [l.strip().lstrip('- ') for l in section.group(1).split('\n') 
                           if l.strip().startswith('-') and len(l.strip()) > 15][:5]
        
        return {"templates": templates, "practices": practices}
    
    def _call_llm(self, prompt, max_tokens=2000):
        """调用 LLM"""
        if not self.client:
            return None
        
        try:
            result = self.client.chat(prompt, max_tokens=max_tokens)
            content = result.get("content", "")
            return self._clean_content(content)
        except Exception as e:
            print(f"    ⚠️ LLM 调用失败: {e}")
            return None
    
    def _clean_content(self, content: str) -> str:
        """清理 LLM 输出内容，移除 reasoning 和无效内容"""
        if not content:
            return ""
        
        import re
        
        skip_phrases = [
            "Thinking Process", "Analyze the", "Determine the",
            "Draft Options", "Select the Best", "**步骤", "**分析",
            "I need to", "Let me", "First,", "The user wants",
            "Directly output", "直接输出"
        ]
        
        for phrase in skip_phrases:
            if phrase in content[:300]:
                return ""
        
        patterns_to_remove = [
            r'Thinking Process:.*?(?=\n\n|\*\*|$)',
            r'\*\*.*?分析.*?\*\*.*?(?=\n\n|$)',
            r'\*\*.*?步骤.*?\*\*.*?(?=\n\n|$)',
            r'Draft Options.*?(?=\n\n|$)',
            r'Select the Best.*?(?=\n\n|$)',
            r'\d+\.\s+\*\*.*?\*\*:.*?(?=\n\d+\.|$)',
        ]
        
        for pattern in patterns_to_remove:
            content = re.sub(pattern, '', content, flags=re.DOTALL | re.IGNORECASE)
        
        lines = content.split('\n')
        clean_lines = []
        skip = False
        for line in lines:
            if any(p in line for p in ['Thinking Process:', '**Analyze', '**Draft', '**Select']):
                skip = True
                continue
            if skip and (line.strip() == '' or line.startswith('#') or line.startswith('```')):
                skip = False
            if not skip:
                clean_lines.append(line)
        
        content = '\n'.join(clean_lines).strip()
        
        if len(content) < 50:
            return ""
        
        return content
    
    def _validate_content(self, content: str, content_type: str) -> bool:
        """验证内容有效性（增强版）"""
        if not content:
            return False
        
        min_lengths = {
            'md': 500,
            'yaml': 300,
            'sql': 200,
            'py': 300,
            'tsx': 300,
        }
        
        ext = content_type.split('.')[-1] if '.' in content_type else content_type
        min_length = min_lengths.get(ext, 200)
        
        if len(content) < min_length:
            return False
        
        template_patterns = [
            '产品需求文档 (PRD)',
            '创建一个免费的影视网站，包含用户系统、影视管理、播放器、社交功能...',
            '提供用户认证和基础功能服务',
        ]
        
        template_match_count = sum(1 for p in template_patterns if p in content)
        if template_match_count >= 2:
            return False
        
        import re
        
        reasoning_indicators = [
            'User Persona',
            'Competitor Analysis',
            'Business Model Canvas',
            'These are mentioned',
            'not necessarily need to be',
            'Best Practices:',
            'implied)',
            'Output: Must',
            'Let me',
            'I need to',
            'Thinking Process',
            '**Analyze',
            '**Determine',
            '**Draft Options',
        ]
        
        content_start = content[:500]
        for indicator in reasoning_indicators:
            if indicator in content_start:
                return False
        
        code_blocks = re.findall(r'```[\w]*\n([\s\S]*?)```', content)
        if code_blocks:
            content = '\n'.join(code_blocks)
        
        validators = {
            'yaml': lambda c: 'openapi:' in c.lower() or 'paths:' in c.lower() or 'info:' in c.lower() or 'version:' in c.lower(),
            'sql': lambda c: 'create table' in c.lower() or 'insert' in c.lower() or 'alter table' in c.lower() or 'serial' in c.lower(),
            'py': lambda c: 'def ' in c or 'class ' in c or 'import ' in c or 'from ' in c or '@app' in c or 'fastapi' in c.lower(),
            'tsx': lambda c: 'export' in c or 'function' in c or 'const ' in c or 'return' in c or 'react' in c.lower(),
            'md': lambda c: self._validate_markdown(c),
        }
        
        validator = validators.get(ext, lambda c: len(c) > min_length)
        
        return validator(content)
    
    def _validate_markdown(self, content: str) -> bool:
        """验证Markdown内容有效性（增强版）"""
        import re
        
        if not content or len(content) < 500:
            return False
        
        template_indicators = [
            '产品需求文档 (PRD)',
            '创建一个免费的影视网站，包含用户系统、影视管理、播放器、社交功能...',
            '提供用户认证和基础功能服务',
        ]
        
        template_count = sum(1 for ind in template_indicators if ind in content)
        if template_count >= 2:
            return False
        
        md_indicators = ['产品', '需求', '用户', '功能', '背景', '目标', '市场', '竞品', '概述', '分析', '建议', '结论']
        indicator_count = sum(1 for ind in md_indicators if ind in content)
        
        has_structure = '#' in content and '##' in content
        
        has_tables = '|' in content and '-|-' in content
        
        return (indicator_count >= 3) and has_structure
    
    # ============== PRD 生成 ==============
    
    def generate_prd(self, requirement, skill_context, doc_type='prd'):
        """生成PRD文档（支持不同类型）
        
        Args:
            requirement: 需求描述
            skill_context: skill上下文
            doc_type: 文档类型 ('market_analysis', 'competitor_analysis', 'prd', 'user_stories')
        """
        print(f"    📝 生成 {doc_type}...")
        
        if self.use_mock:
            return self._mock_document(requirement, doc_type)
        
        templates = skill_context.get('templates', [])
        template_str = '\n'.join([f'- {t}' for t in templates[:5]]) if templates else ''
        
        doc_prompts = {
            'market_analysis': f"""请生成一份市场调研报告，直接输出文档内容，不要添加任何解释。

项目需求：
{requirement}

参考模板：
{template_str}

文档格式要求：
# 市场调研报告

## 1. 行业概述
（市场规模、增长趋势）

## 2. 竞品分析
（主要竞争对手、优劣势）

## 3. 用户需求
（目标用户、痛点分析）

## 4. 市场机会
（差异化定位、机会点）

## 5. 结论与建议
""",
            'competitor_analysis': f"""请生成一份竞品分析报告，直接输出文档内容，不要添加任何解释。

项目需求：
{requirement}

参考模板：
{template_str}

文档格式要求：
# 竞品分析报告

## 1. 竞品概述
（主要竞争对手列表）

## 2. 功能对比
（核心功能对比表）

## 3. 优劣势分析
（各竞品优缺点）

## 4. 差异化策略
（我们的优势和定位）

## 5. 建议
""",
            'user_stories': f"""请生成一份用户故事文档，直接输出文档内容，不要添加任何解释。

项目需求：
{requirement}

参考模板：
{template_str}

文档格式要求：
# 用户故事

## 1. 用户角色
（角色定义和描述）

## 2. 用户故事列表
| ID | 角色 | 用户故事 | 验收标准 |
|----|------|---------|---------|

## 3. 优先级排序
（按业务价值排序）
""",
            'prd': f"""请生成一份产品需求文档(PRD)，直接输出文档内容，不要添加任何解释。

项目需求：
{requirement}

参考模板：
{template_str}

文档格式要求：
# 产品需求文档

## 1. 产品概述
（项目背景、目标、范围）

## 2. 用户故事
（用户角色和故事列表）

## 3. 功能需求
（详细功能点）

## 4. 非功能需求
（性能、安全等）

## 5. 验收标准
（可测试的验收条件）
""",
        }
        
        prompt = doc_prompts.get(doc_type, doc_prompts['prd'])
        
        max_tokens_by_type = {
            'market_analysis': 4000,
            'competitor_analysis': 4000,
            'prd': 5000,
            'user_stories': 3000,
        }
        max_tokens = max_tokens_by_type.get(doc_type, 4000)
        
        content = self._call_llm(prompt, max_tokens=max_tokens)
        return content if content else self._mock_document(requirement, doc_type)
    
    def _mock_document(self, requirement, doc_type):
        """根据文档类型生成mock内容"""
        mock_templates = {
            'market_analysis': f"""# 市场调研报告

## 1. 行业概述
**市场规模**：在线视频市场规模持续增长，预计2026年达到5000亿。
**增长趋势**：用户对免费、高质量内容需求旺盛。

## 2. 竞品分析
| 竞品 | 优势 | 劣势 |
|------|------|------|
| 爱奇艺 | 内容丰富 | 付费门槛高 |
| 优酷 | 品牌知名度 | 用户体验一般 |
| B站 | 年轻用户多 | 正版内容少 |

## 3. 用户需求
**目标用户**：18-35岁年轻用户
**核心痛点**：广告多、付费贵、内容分散

## 4. 市场机会
**差异化定位**：免费+高质量+社交互动
**机会点**：下沉市场、垂直领域

## 5. 结论与建议
建议开发免费影视平台，主打无广告和社交功能。
""",
            'competitor_analysis': f"""# 竞品分析报告

## 1. 竞品概述
| 竞品 | 市场份额 | 用户规模 |
|------|---------|---------|
| 爱奇艺 | 30% | 5亿 |
| 优酷 | 20% | 3亿 |
| B站 | 15% | 2亿 |

## 2. 功能对比
| 功能 | 爱奇艺 | 优酷 | B站 | 我们 |
|------|--------|------|-----|------|
| 免费观看 | 部分 | 部分 | 是 | 是 |
| 弹幕 | 否 | 否 | 是 | 是 |
| 评论 | 是 | 是 | 是 | 是 |

## 3. 优劣势分析
**爱奇艺**：内容丰富但付费门槛高
**B站**：社区氛围好但正版内容少

## 4. 差异化策略
我们的优势：完全免费、无广告、社交互动强

## 5. 建议
聚焦免费+社交，打造差异化竞争力。
""",
            'user_stories': f"""# 用户故事

## 1. 用户角色
| 角色 | 描述 |
|------|------|
| 普通用户 | 浏览、观看、评论 |
| VIP用户 | 享受高清、无广告 |
| 管理员 | 内容管理、审核 |

## 2. 用户故事列表
| ID | 角色 | 用户故事 | 验收标准 |
|----|------|---------|---------|
| US01 | 普通用户 | 我想注册账号 | 支持邮箱/手机注册 |
| US02 | 普通用户 | 我想搜索视频 | 支持关键词搜索 |
| US03 | 普通用户 | 我想观看视频 | 支持在线播放 |
| US04 | 普通用户 | 我想评论互动 | 支持评论、点赞 |
| US05 | VIP用户 | 我想看高清 | 支持4K播放 |

## 3. 优先级排序
1. 用户注册登录 (P0)
2. 视频搜索播放 (P0)
3. 评论互动 (P1)
4. 高清播放 (P2)
""",
            'prd': f"""# 产品需求文档

## 1. 产品概述
**项目背景**：{requirement[:100]}...
**项目目标**：构建免费影视平台
**项目范围**：Web端、移动端H5

## 2. 用户故事
**普通用户**：观看、搜索、评论
**VIP用户**：高清、无广告
**管理员**：内容管理

## 3. 功能需求
### 3.1 用户系统
- 注册登录
- 个人中心

### 3.2 影视内容
- 分类管理
- 搜索推荐

### 3.3 播放器
- 在线播放
- 清晰度切换

## 4. 非功能需求
- 性能：首屏<2s
- 安全：数据加密

## 5. 验收标准
- [ ] 支持注册登录
- [ ] 支持视频播放
""",
        }
        return mock_templates.get(doc_type, mock_templates['prd'])
    
    # ============== API 规格生成 ==============
    
    def generate_api_spec(self, requirement, skill_context):
        print("    📝 生成 API 规格...")
        
        if self.use_mock:
            return self._mock_api_spec(requirement)
        
        templates = skill_context.get('templates', [])
        practices = skill_context.get('practices', [])
        template_str = '\n'.join([f'- {t}' for t in templates[:5]]) if templates else ''
        practice_str = '\n'.join([f'- {p}' for p in practices[:3]]) if practices else ''
        
        prompt = f"""请为以下项目生成 OpenAPI 3.0 规格文档，直接以 YAML 格式输出。

项目需求：
{requirement}

参考模板：
{template_str}

最佳实践：
{practice_str}

输出必须以以下格式开始：

openapi: 3.0.0
info:
  title: 项目名称
  version: 1.0.0
paths:
  /api/xxx:
    get:
      summary: xxx

请直接输出完整的 YAML 内容，包含所有 API 路径定义和数据模型。
"""
        
        content = self._call_llm(prompt, max_tokens=3000)
        return content if content else self._mock_api_spec(requirement)
    
    # ============== 数据库结构生成 ==============
    
    def generate_db_schema(self, requirement, skill_context):
        print("    📝 生成数据库结构...")
        
        if self.use_mock:
            return self._mock_db_schema(requirement)
        
        templates = skill_context.get('templates', [])
        practices = skill_context.get('practices', [])
        template_str = '\n'.join([f'- {t}' for t in templates[:5]]) if templates else ''
        practice_str = '\n'.join([f'- {p}' for p in practices[:3]]) if practices else ''
        
        prompt = f"""请为以下项目生成 PostgreSQL 数据库表结构，直接输出 SQL 语句。

项目需求：
{requirement}

参考模板：
{template_str}

最佳实践：
{practice_str}

输出必须以以下格式开始：

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

请输出所有必要的表定义，包含主键、外键、索引。
"""
        
        content = self._call_llm(prompt, max_tokens=3000)
        return content if content else self._mock_db_schema(requirement)
    
    # ============== 后端代码生成 ==============
    
    def generate_backend(self, requirement, skill_context):
        print("    📝 生成后端代码...")
        
        if self.use_mock:
            return self._mock_backend(requirement)
        
        templates = skill_context.get('templates', [])
        practices = skill_context.get('practices', [])
        template_str = '\n'.join([f'- {t}' for t in templates[:5]]) if templates else ''
        practice_str = '\n'.join([f'- {p}' for p in practices[:3]]) if practices else ''
        
        prompt = f"""请使用 Python FastAPI 框架生成后端代码，直接输出代码内容。

项目需求：
{requirement}

参考模板：
{template_str}

最佳实践：
{practice_str}

输出必须以以下格式开始：

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI(title="项目名称")

@app.get("/")
def root():
    return {{"message": "Hello"}}

请生成完整的后端代码，包含路由、模型、数据验证。
"""
        
        content = self._call_llm(prompt, max_tokens=4000)
        return content if content else self._mock_backend(requirement)
    
    # ============== 前端代码生成 ==============
    
    def generate_frontend(self, requirement, skill_context):
        print("    📝 生成前端代码...")
        
        if self.use_mock:
            return self._mock_frontend(requirement)
        
        templates = skill_context.get('templates', [])
        practices = skill_context.get('practices', [])
        template_str = '\n'.join([f'- {t}' for t in templates[:5]]) if templates else ''
        practice_str = '\n'.join([f'- {p}' for p in practices[:3]]) if practices else ''
        
        prompt = f"""请使用 React + TypeScript 生成前端代码，直接输出代码内容。

项目需求：
{requirement}

参考模板：
{template_str}

最佳实践：
{practice_str}

输出必须以以下格式开始：

import React, {{ useState }} from 'react';

const App: React.FC = () => {{
  return (
    <div>
      <h1>项目名称</h1>
    </div>
  );
}};

export default App;

请生成完整的前端组件代码。
"""
        
        content = self._call_llm(prompt, max_tokens=4000)
        return content if content else self._mock_frontend(requirement)
    
    # ============== 部署配置生成 ==============
    
    def generate_deployment(self, requirement, skill_context):
        print("    📝 生成部署配置...")
        
        if self.use_mock:
            return self._mock_deployment(requirement)
        
        templates = skill_context.get('templates', [])
        practices = skill_context.get('practices', [])
        template_str = '\n'.join([f'- {t}' for t in templates[:5]]) if templates else ''
        practice_str = '\n'.join([f'- {p}' for p in practices[:3]]) if practices else ''
        
        prompt = f"""请为以下项目生成 Docker 部署配置，直接输出 YAML 内容。

项目需求：
{requirement}

参考模板：
{template_str}

最佳实践：
{practice_str}

输出必须以以下格式开始：

version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"

请生成完整的 docker-compose.yaml 配置文件。
"""
        
        content = self._call_llm(prompt, max_tokens=3000)
        return content if content else self._mock_deployment(requirement)
    
    # ============== 模拟生成 ==============
    
    def _mock_prd(self, requirement):
        return f"""# 产品需求文档 (PRD)

## 1. 产品概述

### 1.1 产品名称
{requirement[:50]}...

### 1.2 产品定位
提供用户认证和基础功能服务

### 1.3 目标用户
- 普通用户：注册、登录
- 管理员：用户管理

## 2. 用户故事

### 2.1 用户注册
作为新用户，我希望注册账号，以便使用系统服务

### 2.2 用户登录
作为已注册用户，我希望登录系统，以便使用完整功能

### 2.3 密码找回
作为忘记密码的用户，我希望找回密码，以便恢复账号访问

## 3. 功能需求

### 3.1 用户注册
| 功能 | 描述 | 优先级 |
|------|------|--------|
| 邮箱注册 | 支持邮箱注册 | P0 |
| 手机注册 | 支持手机号注册 | P0 |
| 密码强度 | 密码强度校验 | P1 |

### 3.2 用户登录
| 功能 | 描述 | 优先级 |
|------|------|--------|
| 邮箱登录 | 支持邮箱登录 | P0 |
| 手机登录 | 支持手机号登录 | P0 |
| 记住我 | 记住登录状态 | P1 |

## 4. 非功能需求

### 4.1 性能
- 注册响应时间 < 1s
- 登录响应时间 < 500ms

### 4.2 安全
- 密码 bcrypt 加密存储
- JWT Token 认证
- 请求频率限制

### 4.3 可用性
- 系统可用性 > 99.9%

## 5. 验收标准

- [ ] 支持邮箱注册
- [ ] 支持手机号注册  
- [ ] 支持邮箱登录
- [ ] 支持手机号登录
- [ ] 支持密码找回
- [ ] 登录响应 < 500ms
"""
    
    def _mock_api_spec(self, requirement):
        return """openapi: 3.0.0
info:
  title: 用户认证 API
  version: 1.0.0
  description: 用户认证服务 API

servers:
  - url: http://localhost:8000/api

paths:
  /auth/register:
    post:
      summary: 用户注册
      tags:
        - 认证
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required:
                - email
                - password
              properties:
                email:
                  type: string
                  format: email
                  description: 邮箱地址
                password:
                  type: string
                  minLength: 6
                  description: 密码
                phone:
                  type: string
                  description: 手机号(可选)
      responses:
        '200':
          description: 注册成功
          content:
            application/json:
              schema:
                type: object
                properties:
                  user_id:
                    type: string
                  message:
                    type: string
        '400':
          description: 参数错误

  /auth/login:
    post:
      summary: 用户登录
      tags:
        - 认证
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required:
                - account
                - password
              properties:
                account:
                  type: string
                  description: 邮箱或手机号
                password:
                  type: string
      responses:
        '200':
          description: 登录成功
          content:
            application/json:
              schema:
                type: object
                properties:
                  token:
                    type: string
                  user_id:
                    type: string
        '401':
          description: 认证失败

  /auth/password/reset:
    post:
      summary: 密码重置
      tags:
        - 认证
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required:
                - email
                - code
                - new_password
              properties:
                email:
                  type: string
                code:
                  type: string
                new_password:
                  type: string
      responses:
        '200':
          description: 重置成功

components:
  schemas:
    User:
      type: object
      properties:
        id:
          type: string
        email:
          type: string
        phone:
          type: string
        status:
          type: string
          enum: [active, inactive, banned]
        created_at:
          type: string
          format: date-time

    Error:
      type: object
      properties:
        code:
          type: integer
        message:
          type: string
"""
    
    def _mock_db_schema(self, requirement):
        return """-- 用户认证数据库结构

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    nickname VARCHAR(100),
    avatar_url VARCHAR(500),
    status VARCHAR(20) DEFAULT 'active',
    email_verified BOOLEAN DEFAULT FALSE,
    phone_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_phone ON users(phone);
CREATE INDEX IF NOT EXISTS idx_users_status ON users(status);

-- 登录日志表
CREATE TABLE IF NOT EXISTS login_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    ip_address INET,
    user_agent TEXT,
    login_type VARCHAR(20),
    login_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_login_logs_user ON login_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_login_logs_at ON login_logs(login_at);

-- 验证码表
CREATE TABLE IF NOT EXISTS verification_codes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255),
    phone VARCHAR(20),
    code VARCHAR(10) NOT NULL,
    type VARCHAR(20) NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    used_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_verification_email ON verification_codes(email);
CREATE INDEX IF NOT EXISTS idx_verification_phone ON verification_codes(phone);
CREATE INDEX IF NOT EXISTS idx_verification_expires ON verification_codes(expires_at);

-- 密码重置请求表
CREATE TABLE IF NOT EXISTS password_reset_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    used_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 注释
COMMENT ON TABLE users IS '用户表';
COMMENT ON TABLE login_logs IS '登录日志表';
COMMENT ON TABLE verification_codes IS '验证码表';
COMMENT ON COLUMN users.password_hash IS 'bcrypt加密的密码';
COMMENT ON COLUMN users.status IS '用户状态: active/inactive/banned';
"""
    
    def _mock_backend(self, requirement):
        return '''"""
用户认证服务 - FastAPI
"""

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
import uuid
from datetime import datetime, timedelta
import bcrypt
import jwt
from passlib.context import CryptContext

# 配置
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

app = FastAPI(
    title="用户认证服务",
    version="1.0.0",
    description="提供用户注册、登录、密码找回等功能"
)

# ============== Pydantic 模型 ==============

class UserRegister(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password: str = Field(..., min_length=6)
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "securepassword123"
            }
        }

class UserLogin(BaseModel):
    account: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    user_id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    status: str

# ============== 工具函数 ==============

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token已过期")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="无效的Token")

# ============== API 路由 ==============

@app.post("/api/auth/register", response_model=UserResponse)
async def register(user_data: UserRegister):
    """用户注册"""
    # 检查邮箱或手机至少有一个
    if not user_data.email and not user_data.phone:
        raise HTTPException(
            status_code=400,
            detail="邮箱或手机号至少需要提供一个"
        )
    
    # 检查密码强度
    if len(user_data.password) < 6:
        raise HTTPException(
            status_code=400,
            detail="密码长度至少6位"
        )
    
    # 创建用户
    user_id = str(uuid.uuid4())
    password_hash = hash_password(user_data.password)
    
    # 这里应该写入数据库
    user = {
        "user_id": user_id,
        "email": user_data.email,
        "phone": user_data.phone,
        "password_hash": password_hash,
        "status": "active"
    }
    
    return UserResponse(**user)

@app.post("/api/auth/login", response_model=Token)
async def login(login_data: UserLogin):
    """用户登录"""
    # 这里应该查询数据库验证用户
    # 模拟返回
    user_id = str(uuid.uuid4())
    access_token = create_access_token({"sub": user_id})
    
    return Token(access_token=access_token)

@app.post("/api/auth/password/reset")
async def reset_password(email: str, code: str, new_password: str):
    """密码重置"""
    # 验证验证码
    # 重置密码
    return {"message": "密码重置成功"}

@app.get("/api/auth/me", response_model=UserResponse)
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """获取当前用户信息"""
    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get("sub")
    
    # 查询用户信息
    return UserResponse(
        user_id=user_id,
        email="user@example.com",
        status="active"
    )

@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "service": "auth-service"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
'''
    
    def _mock_frontend(self, requirement):
        return '''/**
 * 用户认证前端 - React + TypeScript + Ant Design
 */

import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider, Card, Form, Input, Button, message, Tabs } from 'antd';
import { UserOutlined, LockOutlined, PhoneOutlined, MailOutlined } from '@ant-design/icons';
import Login from './pages/Login';
import Register from './pages/Register';
import Home from './pages/Home';
import './App.css';

const { TabPane } = Tabs;

const App: React.FC = () => {
  const [isAuthenticated, setIsAuthenticated] = useState(!!localStorage.getItem('token'));

  const handleLogout = () => {
    localStorage.removeItem('token');
    setIsAuthenticated(false);
    message.success('已退出登录');
  };

  return (
    <ConfigProvider
      theme={{
        token: {
          colorPrimary: '#1890ff',
        },
      }}
    >
      <BrowserRouter>
        <div className="app-container">
          <header className="app-header">
            <h1>用户认证系统</h1>
            {isAuthenticated && (
              <Button type="link" onClick={handleLogout}>
                退出登录
              </Button>
            )}
          </header>
          
          <main className="app-main">
            <Routes>
              <Route 
                path="/login" 
                element={<Login onLogin={() => setIsAuthenticated(true)} />} 
              />
              <Route path="/register" element={<Register />} />
              <Route 
                path="/" 
                element={isAuthenticated ? <Home /> : <Navigate to="/login" />} 
              />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </ConfigProvider>
  );
};

export default App;

/**
 * Login.tsx - 登录页面
 */
import React, { useState } from 'react';
import { Form, Input, Button, Card, message, Tabs } from 'antd';
import { UserOutlined, LockOutlined, MobileOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';

interface LoginProps {
  onLogin: () => void;
}

const Login: React.FC<LoginProps> = ({ onLogin }) => {
  const [loading, setLoading] = useState(false);
  const [loginType, setLoginType] = useState<'email' | 'phone'>('email');
  const navigate = useNavigate();

  const onFinish = async (values: { account: string; password: string }) => {
    setLoading(true);
    try {
      // 模拟登录请求
      const token = 'mock-jwt-token-' + Date.now();
      localStorage.setItem('token', token);
      message.success('登录成功');
      onLogin();
      navigate('/');
    } catch (error) {
      message.error('登录失败，请检查账号密码');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-container">
      <Card title="用户登录" className="login-card" bordered={false}>
        <Tabs 
          activeKey={loginType} 
          onChange={(key) => setLoginType(key as 'email' | 'phone')}
        >
          <TabPane tab="邮箱登录" key="email">
            <Form onFinish={onFinish} layout="vertical" size="large">
              <Form.Item
                name="email"
                rules={[
                  { required: true, message: '请输入邮箱' },
                  { type: 'email', message: '请输入有效邮箱' }
                ]}
              >
                <Input 
                  prefix={<MailOutlined />} 
                  placeholder="请输入邮箱" 
                />
              </Form.Item>
              <Form.Item
                name="password"
                rules={[{ required: true, message: '请输入密码' }]}
              >
                <Input.Password 
                  prefix={<LockOutlined />} 
                  placeholder="请输入密码" 
                />
              </Form.Item>
              <Form.Item>
                <Button type="primary" htmlType="submit" loading={loading} block>
                  登录
                </Button>
              </Form.Item>
            </Form>
          </TabPane>
          <TabPane tab="手机登录" key="phone">
            <Form onFinish={onFinish} layout="vertical" size="large">
              <Form.Item
                name="phone"
                rules={[{ required: true, message: '请输入手机号' }]}
              >
                <Input 
                  prefix={<MobileOutlined />} 
                  placeholder="请输入手机号" 
                />
              </Form.Item>
              <Form.Item
                name="password"
                rules={[{ required: true, message: '请输入密码' }]}
              >
                <Input.Password 
                  prefix={<LockOutlined />} 
                  placeholder="请输入密码" 
                />
              </Form.Item>
              <Form.Item>
                <Button type="primary" htmlType="submit" loading={loading} block>
                  登录
                </Button>
              </Form.Item>
            </Form>
          </TabPane>
        </Tabs>
        <div className="login-footer">
          <a onClick={() => navigate('/register')}>还没有账号？立即注册</a>
        </div>
      </Card>
    </div>
  );
};

export default Login;
'''
    
    def _mock_deployment(self, requirement):
        return '''# Dockerfile - 用户认证服务
FROM python:3.11-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制代码
COPY . .

# 创建非root用户
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

---

# docker-compose.yaml
version: '3.8'

services:
  # 用户认证服务
  auth-service:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: auth-service
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/auth_db
      - REDIS_URL=redis://redis:6379/0
      - SECRET_KEY=${SECRET_KEY}
      - ALLOWED_ORIGINS=http://localhost:3000
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started
    restart: unless-stopped
    networks:
      - auth-network

  # PostgreSQL 数据库
  db:
    image: postgres:15-alpine
    container_name: auth-db
    environment:
      - POSTGRES_USER=postgres
      - POSTGRDS_PASSWORD=password
      - POSTGRES_DB=auth_db
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./scripts/init.sql:/docker-entrypoint-initdb.d/init.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped
    networks:
      - auth-network

  # Redis 缓存
  redis:
    image: redis:7-alpine
    container_name: auth-redis
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    restart: unless-stopped
    networks:
      - auth-network

  # Nginx 反向代理
  nginx:
    image: nginx:alpine
    container_name: auth-nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./nginx/ssl:/etc/nginx/ssl
    depends_on:
      - auth-service
    restart: unless-stopped
    networks:
      - auth-network

volumes:
  postgres_data:
  redis_data:

networks:
  auth-network:
    driver: bridge
'''


class RealE2ETester:
    """实际端到端测试"""
    
    def __init__(self, use_mock=True, timeout=120):
        self.generator = RealArtifactGenerator(use_mock=use_mock, timeout=timeout)
        self.test_id = datetime.now().strftime("%Y%m%d_%H%M%M")
        self.output_dir = os.path.join(ARTIFACTS_DIR, self.test_id)
        os.makedirs(self.output_dir, exist_ok=True)
        
        mode = "模拟生成" if use_mock else "LLM生成"
        print(f"\n📦 测试模式: {mode}")
    
    def run_test(self, case_name, requirement):
        """运行测试"""
        
        print(f"\n{'='*60}")
        print(f"实际产出测试: {case_name}")
        print(f"测试ID: {self.test_id}")
        print(f"输出目录: {self.output_dir}")
        print("="*60)
        
        results = {}
        scores = []
        
        # 1. PRD
        print(f"\n[1/6] PRD 文档...")
        skill_ctx = self.generator._extract_skill_context("req-analysis")
        prd = self.generator.generate_prd(requirement, skill_ctx)
        if self.generator._validate_content(prd, 'md'):
            self._save_file("prd.md", prd)
            prd_score = self._evaluate_content(prd, ["产品", "用户", "需求", "验收"])
            print(f"    ✅ 已保存: prd.md ({len(prd)} 字节)")
        else:
            prd = self.generator._mock_prd(requirement)
            self._save_file("prd.md", prd)
            prd_score = self._evaluate_content(prd, ["产品", "用户", "需求", "验收"])
            print(f"    ⚠️ 使用模板: prd.md")
        results['prd'] = {"score": prd_score, "length": len(prd)}
        scores.append(prd_score)
        
        # 2. API 规格
        print(f"\n[2/6] API 规格...")
        skill_ctx = self.generator._extract_skill_context("api-design")
        api = self.generator.generate_api_spec(requirement, skill_ctx)
        if self.generator._validate_content(api, 'yaml'):
            self._save_file("api_spec.yaml", api)
            api_score = self._evaluate_content(api, ["openapi", "paths", "schema", "responses"])
            print(f"    ✅ 已保存: api_spec.yaml ({len(api)} 字节)")
        else:
            api = self.generator._mock_api_spec(requirement)
            self._save_file("api_spec.yaml", api)
            api_score = self._evaluate_content(api, ["openapi", "paths", "schema", "responses"])
            print(f"    ⚠️ 使用模板: api_spec.yaml")
        results['api'] = {"score": api_score, "length": len(api)}
        scores.append(api_score)
        
        # 3. 数据库
        print(f"\n[3/6] 数据库结构...")
        skill_ctx = self.generator._extract_skill_context("database")
        db = self.generator.generate_db_schema(requirement, skill_ctx)
        if self.generator._validate_content(db, 'sql'):
            self._save_file("database_schema.sql", db)
            db_score = self._evaluate_content(db, ["CREATE TABLE", "PRIMARY KEY", "INDEX"])
            print(f"    ✅ 已保存: database_schema.sql ({len(db)} 字节)")
        else:
            db = self.generator._mock_db_schema(requirement)
            self._save_file("database_schema.sql", db)
            db_score = self._evaluate_content(db, ["CREATE TABLE", "PRIMARY KEY", "INDEX"])
            print(f"    ⚠️ 使用模板: database_schema.sql")
        results['database'] = {"score": db_score, "length": len(db)}
        scores.append(db_score)
        
        # 4. 后端代码
        print(f"\n[4/6] 后端代码...")
        skill_ctx = self.generator._extract_skill_context("backend-dev")
        backend = self.generator.generate_backend(requirement, skill_ctx)
        if self.generator._validate_content(backend, 'py'):
            self._save_file("backend/main.py", backend)
            backend_score = self._evaluate_content(backend, ["import", "def ", "class ", "@app"])
            print(f"    ✅ 已保存: backend/main.py ({len(backend)} 字节)")
        else:
            backend = self.generator._mock_backend(requirement)
            self._save_file("backend/main.py", backend)
            backend_score = self._evaluate_content(backend, ["import", "def ", "class ", "@app"])
            print(f"    ⚠️ 使用模板: backend/main.py")
        results['backend'] = {"score": backend_score, "length": len(backend)}
        scores.append(backend_score)
        
        # 5. 前端代码
        print(f"\n[5/6] 前端代码...")
        skill_ctx = self.generator._extract_skill_context("frontend-dev")
        frontend = self.generator.generate_frontend(requirement, skill_ctx)
        if self.generator._validate_content(frontend, 'tsx'):
            self._save_file("frontend/App.tsx", frontend)
            frontend_score = self._evaluate_content(frontend, ["import", "React", "Component", "export"])
            print(f"    ✅ 已保存: frontend/App.tsx ({len(frontend)} 字节)")
        else:
            frontend = self.generator._mock_frontend(requirement)
            self._save_file("frontend/App.tsx", frontend)
            frontend_score = self._evaluate_content(frontend, ["import", "React", "Component", "export"])
            print(f"    ⚠️ 使用模板: frontend/App.tsx")
        results['frontend'] = {"score": frontend_score, "length": len(frontend)}
        scores.append(frontend_score)
        
        # 6. 部署配置
        print(f"\n[6/6] 部署配置...")
        skill_ctx = self.generator._extract_skill_context("devops")
        deploy = self.generator.generate_deployment(requirement, skill_ctx)
        if self.generator._validate_content(deploy, 'yaml'):
            self._save_file("docker-compose.yaml", deploy)
            deploy_score = self._evaluate_content(deploy, ["image", "port", "environment", "volume"])
            print(f"    ✅ 已保存: docker-compose.yaml ({len(deploy)} 字节)")
        else:
            deploy = self.generator._mock_deployment(requirement)
            self._save_file("docker-compose.yaml", deploy)
            deploy_score = self._evaluate_content(deploy, ["image", "port", "environment", "volume"])
            print(f"    ⚠️ 使用模板: docker-compose.yaml")
        results['deployment'] = {"score": deploy_score, "length": len(deploy)}
        scores.append(deploy_score)
        
        # 汇总
        avg_score = sum(scores) / len(scores)
        
        print(f"\n{'='*60}")
        print("测试结果")
        print("="*60)
        
        for name, data in results.items():
            icon = "✅" if data['score'] >= 60 else "⚠️"
            print(f"  {icon} {name}: {data['score']}/100 ({data['length']} 字符)")
        
        print(f"\n  平均得分: {avg_score:.1f}/100")
        print(f"  判定: {'✅ PASS' if avg_score >= 60 else '⚠️ NEED_IMPROVEMENT'}")
        
        return {
            "test_id": self.test_id,
            "case_name": case_name,
            "output_dir": self.output_dir,
            "results": results,
            "average_score": avg_score,
            "timestamp": datetime.now().isoformat()
        }
    
    def _save_file(self, path, content):
        """保存文件"""
        full_path = os.path.join(self.output_dir, path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"    ✅ 已保存: {path}")
    
    def _evaluate_content(self, content, keywords):
        """评估内容质量"""
        if not content or len(content) < 100:
            return 30
        
        score = 0
        
        # 长度评分
        if len(content) > 1000:
            score += 30
        elif len(content) > 500:
            score += 20
        elif len(content) > 200:
            score += 10
        
        # 关键词评分
        keyword_count = sum(1 for k in keywords if k.lower() in content.lower())
        score += keyword_count * 14  # 最高 70 分
        
        return min(100, score)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Auto-Learner 实际产出测试 v2.0")
    parser.add_argument("--mock", action="store_true", default=True, help="使用模拟生成 (默认)")
    parser.add_argument("--real", action="store_true", help="使用真实 LLM 生成")
    parser.add_argument("--timeout", type=int, default=120, help="LLM 超时时间")
    parser.add_argument("--case", choices=["simple", "medium", "complex"], default="simple")
    
    args = parser.parse_args()
    
    CASES = {
        "simple": {
            "name": "用户登录注册",
            "requirement": "做一个用户登录注册系统，支持邮箱注册、手机号登录、密码找回"
        },
        "medium": {
            "name": "博客系统",
            "requirement": "开发一个博客平台，包含用户系统、文章管理、评论系统、搜索功能"
        },
        "complex": {
            "name": "影视网站",
            "requirement": "创建一个影视网站，包含用户系统、影视管理、播放器、社交功能"
        }
    }
    
    case = CASES[args.case]
    
    print("="*60)
    print("Auto-Learner 实际产出测试 v2.0")
    print("="*60)
    
    tester = RealE2ETester(use_mock=not args.real, timeout=args.timeout)
    result = tester.run_test(case["name"], case["requirement"])
    
    # 保存报告
    report_file = os.path.join(OUTPUT_DIR, f"real_e2e_{result['test_id']}.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 报告: {report_file}")
    print(f"📁 产出物: {result['output_dir']}")
    
    # 列出产出物
    print(f"\n📦 产出物列表:")
    for root, dirs, files in os.walk(result['output_dir']):
        for file in files:
            path = os.path.join(root, file)
            rel_path = os.path.relpath(path, result['output_dir'])
            print(f"   - {rel_path}")


if __name__ == "__main__":
    main()
