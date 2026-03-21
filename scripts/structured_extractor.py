#!/usr/bin/env python3
"""
结构化知识提取器
输出格式：[方法论名称] - 步骤1|步骤2|步骤3|示例
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.llm_client import LLMClient
from scripts.logger import logger


STRUCTURED_EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "concepts": {
            "type": "array",
            "items": {"type": "string"},
            "description": "核心概念术语，2-4词"
        },
        "practices": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "method": {"type": "string", "description": "方法论名称"},
                    "action": {"type": "string", "description": "核心动作"},
                    "steps": {"type": "array", "items": {"type": "string"}, "description": "执行步骤"},
                    "example": {"type": "string", "description": "实战案例/输出物"}
                },
                "required": ["method", "action"]
            },
            "description": "结构化实践：[方法论]动作|步骤1|步骤2|示例"
        },
        "checklists": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item": {"type": "string", "description": "检查项"},
                    "verify": {"type": "string", "description": "验证方法"},
                    "severity": {"type": "string", "enum": ["critical", "high", "medium"]}
                }
            },
            "description": "可验证检查项"
        }
    }
}


DOMAIN_PRACTICE_TEMPLATES = {
    "req-analysis": {
        "methods": [
            ("用户访谈", ["1.准备访谈提纲", "2.选择访谈对象", "3.进行访谈", "4.记录与整理", "5.需求确认"]),
            ("用户故事编写", ["1.识别用户角色", "2.描述用户目标", "3.定义业务价值", "4.拆分验收标准"]),
            ("需求评审", ["1.准备评审材料", "2.邀请评审人", "3.逐条讨论", "4.记录问题", "5.跟踪闭环"]),
            ("PRD编写", ["1.概述产品目标", "2.描述用户画像", "3.定义功能需求", "4.设计业务流程", "5.制定验收标准"]),
            ("KANO分析", ["1.设计正反向问卷", "2.收集用户反馈", "3.分类需求类型", "4.计算Better/Worse系数", "5.确定优先级"]),
            ("BPMN流程设计", ["1.识别流程边界", "2.绘制泳道", "3.定义活动节点", "4.标注网关分支", "5.添加事件消息"]),
        ],
        "examples": {
            "用户故事": "As a [电商运营], I want [批量导入商品SKU], So that [减少80%手动录入时间]",
            "验收标准": "Given [用户已登录], When [点击下单按钮], Then [生成订单并跳转支付页]",
            "业务规则": "规则: 密码连续错误3次锁定15分钟 | 类型: 安全约束 | 优先级: P0"
        }
    },
    "product-planning": {
        "methods": [
            ("SWOT分析", ["1.收集内外部信息", "2.分析优势", "3.分析劣势", "4.识别机会", "5.识别威胁", "6.制定策略"]),
            ("Roadmap制定", ["1.明确产品愿景", "2.收集需求池", "3.评估优先级", "4.规划里程碑", "5.评审确认"]),
            ("OKR制定", ["1.设定Objective", "2.拆解Key Results", "3.对齐公司目标", "4.周期性复盘"]),
            ("竞品分析", ["1.确定竞品范围", "2.收集公开信息", "3.体验核心功能", "4.对比功能矩阵", "5.输出分析报告"]),
            ("用户研究", ["1.定义研究目标", "2.选择研究方法", "3.招募用户", "4.执行调研", "5.分析洞察"]),
        ],
        "examples": {
            "OKR": "O: 提升用户留存率至85% | KR1: DAU/MAU > 40% | KR2: 次日留存 > 60% | KR3: 流失用户召回率 > 25%",
            "Roadmap": "Q1: 核心功能MVP上线 | Q2: 高级功能迭代 | Q3: 开放API生态 | Q4: 企业版发布"
        }
    }
}


def extract_structured_knowledge(content: str, topic: str, category: str = "") -> dict:
    """提取结构化知识 - 简化为返回文本供后续处理"""
    
    client = LLMClient()
    
    method_section = ""
    if category in DOMAIN_PRACTICE_TEMPLATES:
        templates = DOMAIN_PRACTICE_TEMPLATES[category]
        method_section = f"\n参考方法论模板：\n"
        for method, steps in templates["methods"]:
            steps_str = " → ".join(steps)
            method_section += f"- {method}: {steps_str}\n"
    
    prompt = f"""从以下关于"{topic}"的搜索结果中，提取实战级知识。

【输出要求】
返回JSON格式，必须包含以下字段：
- concepts: 核心概念列表（3-10个，每个2-4词）
- practices: 最佳实践列表（3-8个），必须是完整的可执行句子，每个至少15个字符
- checklists: 检查项列表（2-5个），每个检查项格式：「动作+验证条件」

{(method_section)}

【质量标准】
- practices必须是完整的句子，包含主语、动词、宾语
- 每个practice至少15个字符，禁止缩写
- checklists必须包含可验证的验证条件

【JSON格式】
{{
  "concepts": ["概念1", "概念2"],
  "practices": ["完整的实践描述1", "完整的实践描述2"],
  "checklists": ["检查项1", "检查项2"]
}}

搜索结果：
{content}"""

    try:
        result = client.chat(
            prompt=prompt,
            temperature=0.1,
            max_tokens=1500,
            response_format=None
        )
        
        if result["success"]:
            text = result["content"]
            # 尝试多种方式解析 JSON
            extracted = _parse_json_robust(text)
            if extracted:
                return {"success": True, "extracted": extracted, "quality_score": 0.8}
            else:
                return {"success": False, "error": "JSON parse failed"}
        else:
            return {"success": False, "error": "LLM call failed"}
            
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        return {"success": False, "error": str(e)}


def _parse_json_robust(text: str) -> dict:
    """健壮的 JSON 解析，处理截断情况"""
    import re
    
    # 移除 markdown 代码块标记
    text = re.sub(r'^```json\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^```\s*$', '', text, flags=re.MULTILINE)
    
    # 尝试直接解析
    try:
        return json.loads(text.strip())
    except Exception as e:
        logger.warning(f"Unexpected error in structured_extractor.py:159: {e}")
    
    # 尝试提取 JSON 对象
    try:
        # 找到第一个 { 和最后一个 }
        start = text.find('{')
        end = text.rfind('}')
        if start != -1 and end != -1 and end > start:
            json_str = text[start:end+1]
            return json.loads(json_str)
    except Exception as e:
        logger.warning(f"Unexpected error in structured_extractor.py:170: {e}")
    
    # 尝试逐行解析关键字段
    try:
        result = {"concepts": [], "practices": [], "checklists": []}
        
        # 提取 concepts
        concepts_match = re.search(r'"concepts"\s*:\s*\[(.*?)\]', text, re.DOTALL)
        if concepts_match:
            concepts_str = concepts_match.group(1)
            concepts = re.findall(r'"([^"]+)"', concepts_str)
            result["concepts"] = [c for c in concepts if len(c) >= 2][:10]
        
        # 提取 practices
        practices_match = re.search(r'"practices"\s*:\s*\[(.*?)\]', text, re.DOTALL)
        if practices_match:
            practices_str = practices_match.group(1)
            practices = re.findall(r'"([^"]{10,})"', practices_str)
            result["practices"] = practices[:8]
        
        # 提取 checklists
        checklists_match = re.search(r'"checklists"\s*:\s*\[(.*?)\]', text, re.DOTALL)
        if checklists_match:
            checklists_str = checklists_match.group(1)
            checklists = re.findall(r'"([^"]{5,})"', checklists_str)
            result["checklists"] = checklists[:5]
        
        if result["concepts"] or result["practices"]:
            return result
    except Exception as e:
        logger.warning(f"Unexpected error in structured_extractor.py:200: {e}")
    
    return None


def format_for_skill(extracted: dict) -> dict:
    """格式化提取结果为Skill友好格式"""
    
    formatted = {
        "concepts": extracted.get("concepts", []),
        "methods": [],
        "practices": [],
        "checklists": []
    }
    
    for p in extracted.get("practices", []):
        if isinstance(p, dict):
            method = p.get("method", "")
            action = p.get("action", "")
            steps = p.get("steps", [])
            example = p.get("example", "")
            
            method_text = f"【{method}】{action}"
            if steps:
                method_text += " | " + " → ".join(steps)
            if example:
                method_text += f"\n  📌 案例: {example}"
            
            formatted["methods"].append(method)
            formatted["practices"].append(method_text)
        elif isinstance(p, str):
            formatted["practices"].append(p)
    
    for c in extracted.get("checklists", []):
        if isinstance(c, dict):
            item = c.get("item", "")
            verify = c.get("verify", "")
            severity = c.get("severity", "medium")
            severity_icon = {"critical": "🔴", "high": "🟡", "medium": "🟢"}.get(severity, "⚪")
            formatted["checklists"].append(f"{severity_icon} {item}\n   验证: {verify}")
        elif isinstance(c, str):
            formatted["checklists"].append(c)
    
    return formatted


if __name__ == "__main__":
    test_content = """
    用户故事是最常用的需求描述方式。
    好的用户故事应该遵循INVEST原则：Independent(独立)、Negotiable(可协商)、Valuable(有价值)、Estimable(可估算)、Small(小)、Testable(可测试)。
    用户故事的格式通常是：As a [角色], I want [功能], So that [价值]。
    验收标准应该用Given-When-Then格式编写。
    """
    
    result = extract_structured_knowledge(test_content, "用户故事编写", "req-analysis")
    print(json.dumps(result, ensure_ascii=False, indent=2))