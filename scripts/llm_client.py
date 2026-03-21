#!/usr/bin/env python3
"""
LLM 封装模块
提供统一的 LLM 调用接口，带重试机制和熔断保护
支持 JSON 结构化输出
连接池复用优化
"""

import json
import re
import time
import threading
import httpx
from typing import Optional, Dict, Any, List
from tenacity import retry, stop_after_attempt, wait_fixed

from config import LLM
from logger import logger
from circuit_breaker import CircuitBreaker, CircuitState

import atexit

_http_client: Optional[httpx.Client] = None
_http_client_timeout: int = 0
_llm_circuit_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=30)
_http_lock = threading.Lock()


def _cleanup_on_exit():
    """程序退出时清理资源"""
    global _http_client
    if _http_client is not None:
        try:
            _http_client.close()
        except Exception:
            pass


atexit.register(_cleanup_on_exit)


def get_http_client(timeout: int = 60) -> httpx.Client:
    """
    获取全局 HTTP 客户端（连接池复用）
    
    Args:
        timeout: 请求超时时间（秒）
    
    Returns:
        httpx.Client 实例
    """
    global _http_client, _http_client_timeout
    
    if _http_client is not None and _http_client_timeout != timeout:
        with _http_lock:
            if _http_client is not None:
                try:
                    _http_client.close()
                except Exception:
                    pass
                _http_client = None
    
    if _http_client is None:
        with _http_lock:
            if _http_client is None:
                limits = httpx.Limits(
                    max_connections=10,
                    max_keepalive_connections=5,
                    keepalive_expiry=30.0
                )
                _http_client = httpx.Client(
                    timeout=timeout,
                    limits=limits,
                    trust_env=False
                )
                _http_client_timeout = timeout
    
    return _http_client


def close_http_client():
    """关闭全局 HTTP 客户端"""
    global _http_client
    
    if _http_client is not None:
        _http_client.close()
        _http_client = None


class KnowledgeValidator:
    """知识验证器 - 验证提取的知识质量"""
    
    LOW_QUALITY_PATTERNS = [
        r'^模板\s*\d+$',
        r'^模式\s*\d+$',
        r'^清单\s*\d+$',
        r'^Template\s*\d+$',
        r'^Pattern\s*\d+$',
        r'.*Implied.*',
        r'.*inferred.*',
        r'^Implicit.*',
        r'^\[.*\]$',
        r'^无$',
        r'^暂无$',
        r'^无内容$',
        r'^none$',
        r'^null$',
        r'^\s*$',
        r'^A$',
        r'^B$',
        r'^X$',
        r'^Y$',
        r'^\[',
        r'^\]',
        r'^null$',
        r'^\s*$',
        r'^A$',
        r'^B$',
        r'^X$',
        r'^Y$',
        r'^\[',
        r'^\]',
    ]
    
    LLM_ARTIFACT_PATTERNS = [
        r'The user wants',
        r'The user wants me to',
        r'Extract key knowledge',
        r'analysis request',
        r'analyze request',
        r'JSON output',
        r'please extract',
        r'Based on the',
        r'here is',
        r'Here are',
        r'concepts:',
        r'practices:',
        r'templates:',
        r'\d+\.\s*(concepts|practices|templates)',
        r'^The .* concepts:',
        r'^The .* practices:',
        r'\*\*.*\*\*:\s*$',
        r'^\d+\)\s*$',
        r'用户要求从搜索结果中',
        r'持续思考：用户要求',
    ]
    
    DOMAIN_CONSTRAINTS = {
        "req-analysis": "只提取需求分析相关知识：PRD编写、用户故事、KANO模型、需求获取、用户画像、验收标准、BPMN。禁止：CI/CD、持续集成、容器、部署、代码实现。",
        "api-design": "只提取API设计相关知识：RESTful、GraphQL、OpenAPI、版本控制、认证授权、限流、错误处理。禁止：微服务、DDD、容器、数据库设计。",
        "product-planning": "只提取产品规划相关知识：Roadmap、OKR、MVP、BRD、产品愿景、战略目标。禁止：代码实现、测试方法、API设计。",
        "ui-design": "只提取UI/UX设计相关知识：原型设计、Figma、用户研究、交互设计、设计系统、可用性测试。禁止：后端实现、数据库设计。",
        "frontend-dev": "只提取前端开发相关知识：React、Vue、TypeScript、HTML/CSS、状态管理、性能优化。禁止：数据库设计、后端API。",
        "backend-dev": "只提取后端开发相关知识：FastAPI、Node.js、认证授权、业务逻辑、API开发。禁止：前端框架、CSS样式。",
        "database": "只提取数据库相关知识：PostgreSQL、MySQL、规范化、反规范化、索引、查询优化。禁止：前端开发、UI设计。",
        "devops": "只提取DevOps相关知识：CI/CD、Docker、Kubernetes、GitOps、自动化部署。禁止：需求分析、UI设计。",
        "testing": "只提取测试相关知识：单元测试、集成测试、E2E测试、测试用例、测试策略。禁止：产品规划、UI设计。",
        "security": "只提取安全测试相关知识：OWASP、渗透测试、漏洞扫描、安全加固。禁止：产品规划、UI设计。",
        "tech-architecture": "只提取技术架构相关知识：微服务、DDD、架构模式、技术选型。禁止：详细API设计、具体代码实现。",
        "system-design": "只提取系统设计相关知识：系统架构、模块划分、技术选型。禁止：详细API设计、UI细节。",
        "monitoring": "只提取监控运维相关知识：Prometheus、Grafana、日志、告警、可观测性。禁止：需求分析、UI设计。",
        "release": "只提取发布相关知识：灰度发布、A/B测试、特性开关、持续部署。禁止：需求分析、UI设计。",
        "b2b-saas": "只提取B2B SaaS相关知识：多租户、RBAC、SSO、SLA、企业集成。禁止：前端框架、UI细节。",
    }
    
    FORBIDDEN_PATTERNS = [
        r'CI/CD', r'持续集成', r'持续部署', r'容器', r'Docker', r'Kubernetes',
        r'微服务', r'DDD', r'事件驱动',
    ]
    
    INCOMPLETE_ENDINGS = ['而非', '以确保', '等等', '通用']
    INCOMPLETE_PATTERNS = [r'而非\S*$', r'以确保\S*$', r'等等\S*$', r'通用\S*$']
    
    SUSPICIOUS_KEYWORDS = [
        "placeholder", "example", "样例", "示例",
        "待补充", "待填写", "TODO", "TBD",
        "pip freeze", "requirements.txt",
        "Arge anglais", "Larousse", "Traduction",
    ]
    
    ACTION_VERBS = [
        "使用", "采用", "通过", "进行", "创建", "定义", "实现", 
        "确保", "遵循", "应用", "收集", "分析", "设计", "规划",
        "建立", "制定", "评估", "识别", "描述", "记录", "跟踪",
        "验证", "确认", "优化", "改进", "整合", "协调", "管理",
        "use", "apply", "implement", "create", "define", "ensure",
        "follow", "adopt", "conduct", "establish", "design", "plan",
        "evaluate", "identify", "describe", "record", "track",
        "verify", "confirm", "optimize", "improve", "integrate"
    ]
    
    MIN_CONCEPT_LENGTH = 2
    MAX_CONCEPT_LENGTH = 50
    MIN_PRACTICE_LENGTH = 12
    
    @classmethod
    def validate(cls, extracted: dict) -> dict:
        """验证提取的知识
        
        Returns:
            {
                "valid": bool,
                "score": float (0-1),
                "issues": list of issues found,
                "cleaned": dict with cleaned data
            }
        """
        if not extracted:
            return {"valid": False, "score": 0.0, "issues": ["Empty extraction"], "cleaned": {}}
        
        issues = []
        score = 1.0
        cleaned = {}
        
        concepts = extracted.get("concepts", [])
        valid_concepts, concept_issues = cls._validate_concepts(concepts)
        cleaned["concepts"] = valid_concepts
        issues.extend(concept_issues)
        score -= min(len(concept_issues) * 0.15, 0.5)
        
        practices = extracted.get("practices", [])
        valid_practices, practice_issues = cls._validate_practices(practices)
        cleaned["practices"] = valid_practices
        issues.extend(practice_issues)
        score -= min(len(practice_issues) * 0.15, 0.5)
        
        for field in ["templates", "checklists", "patterns"]:
            items = extracted.get(field, [])
            valid_items, field_issues = cls._validate_items(items, field)
            cleaned[field] = valid_items
            issues.extend(field_issues)
            score -= min(len(field_issues) * 0.05, 0.2)
        
        if not valid_concepts and not valid_practices:
            score = 0.0
            issues.append("No valid concepts or practices")
        
        total_items = (len(valid_concepts) + len(valid_practices) + 
                      len(cleaned.get("templates", [])) + len(cleaned.get("checklists", [])))
        if total_items < 3:
            issues.append(f"Too few items: {total_items}")
            score -= 0.3
        
        return {
            "valid": score >= 0.4,
            "score": max(0.0, min(1.0, score)),
            "issues": issues,
            "cleaned": cleaned
        }
    
    @classmethod
    def _validate_concepts(cls, concepts: list) -> tuple:
        """验证概念列表"""
        if not concepts:
            return [], ["No concepts provided"]
        
        valid = []
        issues = []
        
        for c in concepts:
            if not c or not isinstance(c, str):
                continue
            
            c = c.strip()
            if not c:
                continue
            
            is_low_quality = False
            
            for pattern in cls.LLM_ARTIFACT_PATTERNS:
                if re.search(pattern, c, re.IGNORECASE):
                    issues.append(f"LLM artifact: {c[:50]}")
                    is_low_quality = True
                    break
            
            if not is_low_quality:
                for pattern in cls.LOW_QUALITY_PATTERNS:
                    if re.search(pattern, c, re.IGNORECASE):
                        issues.append(f"Low quality pattern: {c[:30]}")
                        is_low_quality = True
                        break
            
            if not is_low_quality:
                for kw in cls.SUSPICIOUS_KEYWORDS:
                    if kw.lower() in c.lower():
                        issues.append(f"Suspicious keyword: {c[:30]}")
                        is_low_quality = True
                        break
            
            if not is_low_quality:
                if len(c) < cls.MIN_CONCEPT_LENGTH or len(c) > cls.MAX_CONCEPT_LENGTH:
                    issues.append(f"Invalid length: {c}")
                    is_low_quality = True
            
            if not is_low_quality:
                if c.startswith('[') or c.startswith('{') or c.startswith('('):
                    issues.append(f"Starts with bracket: {c[:30]}")
                    is_low_quality = True
                if c.endswith(']') or c.endswith('}') or c.endswith(')'):
                    issues.append(f"Ends with bracket: {c[:30]}")
                    is_low_quality = True
                if ':' in c and not any(k in c for k in ['：', 'BPMN', 'OKR', 'API', 'REST', 'MVP', 'PRD', 'BRD', 'DDD', 'SQL']):
                    if not re.search(r'^\S+:\s*\S', c):
                        issues.append(f"Contains colon but not format: {c[:30]}")
                        is_low_quality = True
            
            if not is_low_quality:
                valid.append(c)
        
        return valid, issues
    
    @classmethod
    def _validate_practices(cls, practices: list) -> tuple:
        """验证实践列表"""
        if not practices:
            return [], ["No practices provided"]
        
        valid = []
        issues = []
        
        for p in practices:
            if not p or not isinstance(p, str):
                continue
            
            p = p.strip()
            if not p:
                continue
            
            is_low_quality = False
            
            for pattern in cls.LLM_ARTIFACT_PATTERNS:
                if re.search(pattern, p, re.IGNORECASE):
                    issues.append(f"LLM artifact: {p[:50]}")
                    is_low_quality = True
                    break
            
            if not is_low_quality:
                for pattern in cls.LOW_QUALITY_PATTERNS:
                    if re.search(pattern, p, re.IGNORECASE):
                        issues.append(f"Low quality pattern: {p[:30]}")
                        is_low_quality = True
                        break
            
            if not is_low_quality:
                for pattern in cls.INCOMPLETE_PATTERNS:
                    if re.search(pattern, p):
                        issues.append(f"Incomplete practice: {p[:40]}")
                        is_low_quality = True
                        break
            
            if not is_low_quality:
                for ending in cls.INCOMPLETE_ENDINGS:
                    if p.endswith(ending):
                        issues.append(f"Invalid ending '{ending}': {p[:40]}")
                        is_low_quality = True
                        break
            
            if not is_low_quality and len(p) < cls.MIN_PRACTICE_LENGTH:
                issues.append(f"Too short practice: {p}")
                is_low_quality = True
            
            if not is_low_quality:
                is_action = any(p.startswith(v) or p.lower().startswith(v.lower()) 
                              for v in cls.ACTION_VERBS)
                is_concept_like = len(p) < 15 and not any(c in p for c in "做了应该要")
                if is_concept_like and not is_action:
                    issues.append(f"Practice looks like concept: {p}")
            
            if not is_low_quality:
                if p.startswith('[') or p.startswith('{') or p.startswith('.'):
                    issues.append(f"Invalid start: {p[:30]}")
                    is_low_quality = True
            
            if not is_low_quality:
                valid.append(p)
        
        return valid, issues
    
    @classmethod
    def _validate_items(cls, items: list, field_type: str) -> tuple:
        """验证其他实体列表"""
        if not items:
            return [], []
        
        valid = []
        issues = []
        
        for item in items:
            if not item or not isinstance(item, str):
                continue
            
            item = item.strip()
            if not item:
                continue
            
            # 检查低质量模式
            is_low_quality = False
            for pattern in cls.LOW_QUALITY_PATTERNS:
                if re.search(pattern, item, re.IGNORECASE):
                    issues.append(f"Low quality {field_type}: {item[:30]}")
                    is_low_quality = True
                    break
            
            # 检查是否过短
            if len(item) < 3:
                issues.append(f"Too short {field_type}: {item}")
                is_low_quality = True
            
            if not is_low_quality:
                valid.append(item)
        
        return valid, issues


# 知识提取的 JSON Schema
KNOWLEDGE_EXTRACTION_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "knowledge_extraction",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "concepts": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "核心概念列表"
                },
                "practices": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "最佳实践列表"
                },
                "templates": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "可复用模板列表"
                },
                "checklists": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "检查清单列表"
                },
                "patterns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "设计模式列表"
                }
            },
            "required": ["concepts", "practices"],
            "additionalProperties": True
        }
    }
}


class LLMClient:
    """LLM 客户端封装"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or LLM
        self.base_url = self.config["base_url"]
        self.api_key = self.config["api_key"]
        self.model = self.config["model"]
        self.timeout = self.config.get("timeout", 300)
        self.max_tokens = self.config.get("max_tokens", 800)
        self.temperature = self.config.get("temperature", 0.1)
        self.max_retries = self.config.get("max_retries", 3)
        self.retry_delay = self.config.get("retry_delay", 5)
    
    def chat(
        self,
        prompt: str,
        system_prompt: str = "",
        max_tokens: int = None,
        temperature: float = None,
        response_format: Dict = None
    ) -> Dict[str, Any]:
        """发送聊天请求，带熔断保护、可配置重试机制和指数退避"""
        import time
        
        if not _llm_circuit_breaker.is_allowed():
            raise ConnectionError("LLM 服务熔断中，请稍后重试")
        
        last_error = None
        for attempt in range(self.max_retries):
            try:
                result = self._do_chat(prompt, system_prompt, max_tokens, temperature, response_format)
                _llm_circuit_breaker.record_success()
                return result
            except PermissionError:
                _llm_circuit_breaker.record_failure()
                raise
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    delay = self.retry_delay * (2 ** attempt)
                    logger.debug(f"LLM 请求失败 (第 {attempt + 1}/{self.max_retries} 次): {e}, {delay}秒后重试")
                    time.sleep(delay)
        
        _llm_circuit_breaker.record_failure()
        logger.error(f"LLM 请求失败，已重试 {self.max_retries} 次: {last_error}")
        raise last_error
    
    def _is_reasoning_content(self, text: str) -> bool:
        """检测是否为reasoning_content"""
        if not text or len(text) < 50:
            return False
        
        reasoning_indicators = [
            'Thinking Process:',
            '**Analyze the',
            '**Determine the',
            '**Draft Options',
            '**Select the Best',
            '**Final Check',
            'Let me',
            'I need to',
            'Wait,',
            'Actually,',
            '(Self-Correction',
            '*Revised Plan',
            '*Final check',
            'User Persona',
            'Competitor Analysis',
            'Business Model Canvas',
            'These are mentioned',
            'not necessarily need to be',
            'Best Practices:',
            'implied)',
            'Output: Must',
        ]
        
        text_start = text[:500]
        for indicator in reasoning_indicators:
            if indicator in text_start:
                return True
        
        return False
    
    def _extract_answer_from_reasoning(self, reasoning: str) -> str:
        """从 reasoning_content 中提取实际答案"""
        import re
        
        if not reasoning or len(reasoning) < 30:
            return ""
        
        if self._is_reasoning_content(reasoning):
            return ""
        
        code_blocks = re.findall(r'```[\w]*\n([\s\S]*?)```', reasoning)
        if code_blocks:
            for block in code_blocks:
                if len(block.strip()) > 50:
                    return block.strip()
        
        patterns = [
            r'\*\*Final Answer:\*\*\s*([\s\S]*?)(?:\n\n\*\*|\Z)',
            r'\*\*Final Output:\*\*\s*([\s\S]*?)(?:\n\n\*\*|\Z)',
            r'\*\*Output:\*\*\s*([\s\S]*?)(?:\n\n\*\*|\Z)',
            r'\*\*Selection:\*\*\s*"([\s\S]*?)"',
            r'Selection:\s*"([\s\S]*?)"',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, reasoning, re.DOTALL)
            if match:
                answer = match.group(1).strip()
                if len(answer) > 20 and not self._is_reasoning_content(answer):
                    return answer
        
        quotes = re.findall(r'"([^"]{20,})"', reasoning)
        if quotes:
            for quote in quotes:
                if not self._is_reasoning_content(quote):
                    return quote.strip()
        
        return ""
    
    def _extract_from_reasoning(self, reasoning: str) -> str:
        """从reasoning中提取内容（增强版）"""
        import re
        
        if not reasoning or len(reasoning) < 50:
            return ""
        
        if self._is_reasoning_content(reasoning):
            return ""
        
        code_blocks = re.findall(r'```[\w]*\n([\s\S]*?)```', reasoning)
        if code_blocks:
            for block in code_blocks:
                if len(block.strip()) > 100:
                    return block.strip()
        
        content_indicators = [
            (r'^#\s+.*$', 'md'),
            (r'CREATE TABLE', 'sql'),
            (r'openapi:', 'yaml'),
            (r'^import\s+', 'py'),
            (r'^export\s+', 'js'),
            (r'version:', 'yaml'),
            (r'^\|.*\|.*\|', 'table'),
            (r'^-\s+\*\*', 'list'),
            (r'^\d+\.\s+\*\*', 'numbered'),
        ]
        
        for indicator, content_type in content_indicators:
            match = re.search(indicator, reasoning, re.MULTILINE)
            if match:
                start_pos = match.start()
                content = reasoning[start_pos:].strip()
                if len(content) > 100:
                    return content
        
        return ""
    
    def _extract_json_from_reasoning(self, reasoning: str) -> str:
        """从reasoning_content中提取JSON"""
        import re
        
        if not reasoning:
            return ""
        
        json_blocks = re.findall(r'```json\n([\s\S]*?)```', reasoning)
        if json_blocks:
            for block in json_blocks:
                try:
                    json.loads(block.strip())
                    return block.strip()
                except:
                    continue
        
        json_blocks2 = re.findall(r'```\n(\{[\s\S]*?\})\n```', reasoning)
        if json_blocks2:
            for block in json_blocks2:
                try:
                    json.loads(block.strip())
                    return block.strip()
                except:
                    continue
        
        brace_count = 0
        start_idx = -1
        json_candidates = []
        
        for i, char in enumerate(reasoning):
            if char == '{':
                if brace_count == 0:
                    start_idx = i
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0 and start_idx != -1:
                    candidate = reasoning[start_idx:i+1]
                    json_candidates.append(candidate)
                    start_idx = -1
        
        for candidate in json_candidates:
            try:
                json.loads(candidate)
                return candidate
            except:
                continue
        
        return ""
    
    def _do_chat(
        self,
        prompt: str,
        system_prompt: str,
        max_tokens: int,
        temperature: float,
        response_format: Dict
    ) -> Dict[str, Any]:
        """执行单次聊天请求"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens
        }
        
        if response_format:
            payload["response_format"] = response_format
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        client = get_http_client(self.timeout)
        response = client.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=payload
        )
        
        if response.status_code == 200:
            result = response.json()
            message = result["choices"][0]["message"]
            content = message.get("content", "")
            reasoning = message.get("reasoning_content", "")

            if response_format:
                if not content and reasoning:
                    content = self._extract_json_from_reasoning(reasoning)
                elif not content:
                    content = ""
            else:
                if not content and reasoning:
                    content = self._extract_from_reasoning(reasoning)
                elif not content and not reasoning:
                    content = ""

            return {
                "success": True,
                "content": content,
                "model": self.model,
                "usage": result.get("usage", {})
            }
        elif response.status_code in (401, 403):
            raise PermissionError(f"API auth error: {response.status_code}")
        elif response.status_code == 429:
            raise ConnectionError(f"API rate limit: {response.status_code}")
        else:
            raise ConnectionError(f"API error: {response.status_code}")
    
    def extract_knowledge(self, content: str, topic: str, category: str = "") -> Optional[Dict]:
        """使用 JSON Schema 提取知识
        
        Args:
            content: 搜索结果内容
            topic: 主题名称
            category: 类别名称，用于领域约束
        """
        
        constraint = KnowledgeValidator.DOMAIN_CONSTRAINTS.get(category, "")
        constraint_section = f"\n\n【领域约束】\n{constraint}\n" if constraint else ""
        
        prompt = f"""从以下关于"{topic}"的搜索结果中提取关键知识。{constraint_section}

请严格按照以下JSON格式输出：
{{
  "concepts": ["概念1", "概念2", ...],
  "practices": ["实践1", "实践2", ...],
  "templates": ["模板1", "模板2", ...],
  "checklists": ["检查项1", "检查项2", ...]
}}

提取要求：
1. concepts（核心概念）：只提取专业术语，每个2-4个词，限制5-10个
2. practices（最佳实践）：必须是完整的可执行句子，每个15-30字符，限制3-8个
3. templates：必须是具体可用的模板名称
4. checklists：必须是具体的检查项

重要：
- 只返回有实质性内容的项，不要返回"无"、"暂无"、"无内容"等
- 所有内容必须用中文或规范的英文术语
- 不要重复内容
- 禁止返回：不完整的句子、LLM指令、占位符

搜索结果内容：
{content}"""
        
        try:
            result = self.chat(
                prompt=prompt,
                temperature=0.1,
                max_tokens=600,
                response_format=KNOWLEDGE_EXTRACTION_SCHEMA
            )
            
            if result["success"]:
                content = result["content"]
                # JSON Schema 模式下，内容直接是 JSON 字符串
                try:
                    extracted = json.loads(content)
                    # 验证提取的知识
                    validation = KnowledgeValidator.validate(extracted)
                    if validation["issues"]:
                        for issue in validation["issues"]:
                            logger.warning(f"Validation: {issue}")
                    if validation["score"] < 0.3:
                        logger.warning(f"Low quality extraction (score={validation['score']:.2f}), retrying...")
                        # 返回失败，触发重试
                        return {"success": False, "error": f"Low quality score: {validation['score']}"}
                    return {"success": True, "extracted": validation["cleaned"], "quality_score": validation["score"]}
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse JSON: {content[:200]}")
                    return {"success": False, "error": "JSON parse error"}
            
            return {"success": False, "error": "LLM call failed"}
            
        except Exception as e:
            logger.error(f"Knowledge extraction failed: {e}")
            return {"success": False, "error": str(e)}
    
    def extract_json(
        self,
        prompt: str,
        required_keys: List[str] = None,
        use_schema: bool = True
    ) -> Optional[Dict]:
        """提取 JSON 响应
        
        Args:
            prompt: 用户提示
            required_keys: 需要验证的键列表
            use_schema: 是否使用 JSON Schema 模式
        """
        
        try:
            response_format = KNOWLEDGE_EXTRACTION_SCHEMA if use_schema else None
            
            result = self.chat(
                prompt=prompt,
                temperature=0.1,
                max_tokens=self.max_tokens,
                response_format=response_format
            )
            
            if result["success"]:
                content = result["content"]
                
                # 尝试解析 JSON
                try:
                    extracted = json.loads(content)
                    
                    # 验证必需键
                    if required_keys:
                        if not all(k in extracted for k in required_keys):
                            logger.warning(f"Missing required keys. Got: {list(extracted.keys())}")
                            return None
                    
                    return extracted
                except json.JSONDecodeError:
                    logger.error(f"JSON parse error: {content[:200]}")
                    return None
            
            return None
            
        except Exception as e:
            logger.error(f"JSON extraction failed: {e}")
            return None
    
    def batch_extract(self, items: List[Dict], prompt_template: str, key_field: str = "topic") -> List[Dict]:
        """批量提取"""
        results = []
        
        for item in items:
            prompt = prompt_template.format(**item)
            extracted = self.extract_json(prompt, use_schema=False)  # 批量时不用 schema
            
            if extracted:
                results.append({
                    **item,
                    "extracted": extracted,
                    "extract_success": True
                })
            else:
                results.append({
                    **item,
                    "extracted": None,
                    "extract_success": False
                })
            
            # 避免请求过快
            time.sleep(0.5)
        
        return results


# 全局客户端实例
_default_client = None

def get_llm_client() -> LLMClient:
    """获取全局 LLM 客户端"""
    global _default_client
    if _default_client is None:
        _default_client = LLMClient()
    return _default_client


def close_llm_client():
    """关闭全局 LLM 客户端"""
    global _default_client
    if _default_client is not None:
        _default_client = None
