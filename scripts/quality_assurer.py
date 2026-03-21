#!/usr/bin/env python3
"""
Quality Assurer - 质量保障核心模块 v4.0
包含：回炉重炼 + 来源追踪 + 多策略提取

功能：
1. 提取质量不达标时自动换策略重炼
2. 追踪每个知识的来源 URL
3. 计算来源权威性权重
"""

import json
import os
import re
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

from config import PATHS, LLM
from logger import logger


@dataclass
class SourceInfo:
    """来源信息"""
    url: str
    title: str = ""
    domain: str = ""
    weight: float = 1.0
    quality_score: float = 0.5

    def __post_init__(self):
        if not self.domain:
            from urllib.parse import urlparse
            try:
                parsed = urlparse(self.url)
                self.domain = parsed.netloc
            except:
                self.domain = ""


@dataclass
class KnowledgeItem:
    """知识条目（含来源追踪）"""
    name: str
    item_type: str  # concept, practice, template, checklist
    sources: List[SourceInfo] = field(default_factory=list)
    confidence: float = 0.5
    verified: bool = False
    extracted_at: str = ""
    last_used: str = ""
    use_count: int = 0
    quality_score: float = 0.5

    def calculate_confidence(self) -> float:
        """基于来源权重计算置信度"""
        if not self.sources:
            return 0.3
        
        weighted_sum = sum(s.weight * s.quality_score for s in self.sources)
        avg_confidence = weighted_sum / len(self.sources)
        
        # 使用次数加成
        use_bonus = min(self.use_count * 0.02, 0.2)
        
        return min(avg_confidence + use_bonus, 1.0)


class SourceTracker:
    """来源追踪器"""
    
    # 来源权威性权重配置
    SOURCE_WEIGHTS = {
        # 高权威 (0.9-1.0)
        "wikipedia.org": 0.95,
        "wikimedia.org": 0.9,
        "w3.org": 0.95,
        "ietf.org": 0.95,
        "iso.org": 0.95,
        "ieee.org": 0.95,
        "acm.org": 0.95,
        "nist.gov": 0.95,
        "owasp.org": 0.95,
        "github.com": 0.85,  # 代码参考
        
        # 中权威 (0.6-0.8)
        "medium.com": 0.65,
        "dev.to": 0.65,
        "stackoverflow.com": 0.7,
        "zhihu.com": 0.6,
        "juejin.cn": 0.6,
        "aliyun.com": 0.65,
        "tencent.com": 0.7,
        "baidu.com": 0.5,
        "36kr.com": 0.55,
        
        # 企业官方文档 (0.85-0.95)
        "aws.amazon.com": 0.9,
        "azure.microsoft.com": 0.9,
        "cloud.google.com": 0.9,
        "docs.microsoft.com": 0.9,
        "spring.io": 0.9,
        "reactjs.org": 0.9,
        "vuejs.org": 0.9,
        "typescriptlang.org": 0.9,
        
        # 低权威 (0.3-0.5)
        "blog": 0.4,
        "個人部落格": 0.35,
        "csdn.net": 0.45,
        "cnblogs.com": 0.45,
        "vip.com": 0.35,
        
        # 默认
        "default": 0.5
    }
    
    @classmethod
    def get_domain_weight(cls, url: str) -> float:
        """获取域名权重"""
        if not url:
            return 0.5
        
        url_lower = url.lower()
        
        # 精确匹配
        for domain, weight in cls.SOURCE_WEIGHTS.items():
            if domain in url_lower:
                return weight
        
        # 模糊匹配
        if "github.com" in url_lower:
            return 0.85
        if ".io" in url_lower:
            return 0.7
        if ".com" in url_lower or ".cn" in url_lower:
            return 0.55
        
        return 0.5
    
    @classmethod
    def create_source(cls, url: str, title: str = "", quality_score: float = 0.5) -> SourceInfo:
        """创建来源信息"""
        return SourceInfo(
            url=url,
            title=title,
            domain=url.split("/")[2] if "/" in url else url,
            weight=cls.get_domain_weight(url),
            quality_score=quality_score
        )


class RefiningStrategy:
    """重炼策略"""
    
    # 策略定义：每次重炼尝试不同方法
    STRATEGIES = [
        {
            "name": "expand_search",
            "description": "扩大搜索范围",
            "content_modifier": lambda c: c * 2,  # 内容翻倍
            "expected_boost": 0.2
        },
        {
            "name": "simplify_query",
            "description": "简化提取要求",
            "modifier": lambda p: p.replace("限制5-10个", "限制3-8个"),
            "expected_boost": 0.15
        },
        {
            "name": "focus_concepts",
            "description": "聚焦核心概念",
            "focus": "concepts",
            "expected_boost": 0.1
        },
        {
            "name": "focus_practices", 
            "description": "聚焦最佳实践",
            "focus": "practices",
            "expected_boost": 0.1
        },
        {
            "name": "merge_extract",
            "description": "合并提取各字段",
            "merge": True,
            "expected_boost": 0.1
        }
    ]
    
    @classmethod
    def get_next_strategy(cls, attempt: int) -> Optional[Dict]:
        """获取下一个重炼策略"""
        if attempt >= len(cls.STRATEGIES):
            return None
        return cls.STRATEGIES[attempt]


class QualityAssurer:
    """质量保障器"""
    
    # 质量阈值配置
    THRESHOLDS = {
        "excellent": 0.8,    # 优秀
        "good": 0.6,         # 良好
        "acceptable": 0.4,   # 可接受
        "poor": 0.0          # 不及格
    }
    
    # 重炼配置
    MAX_RETRIES = 3
    RETRY_DELAY = 5  # 秒
    
    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self.source_tracker = SourceTracker()
        self.strategy = RefiningStrategy()
        
        # 统计
        self.stats = {
            "total_attempts": 0,
            "first_success": 0,
            "refined_success": 0,
            "final_failed": 0,
            "avg_quality": 0.0
        }
    
    def assess_quality(self, extracted: Dict) -> Tuple[bool, float, List[str]]:
        """
        评估提取质量
        
        Returns:
            (是否达标, 质量分数, 问题列表)
        """
        if not extracted:
            return False, 0.0, ["空提取"]
        
        issues = []
        score = 1.0
        
        # 检查 concepts
        concepts = extracted.get("concepts", [])
        if not concepts:
            issues.append("无核心概念")
            score -= 0.3
        elif len(concepts) < 3:
            issues.append(f"概念过少: {len(concepts)}")
            score -= 0.1
        
        # 检查 practices
        practices = extracted.get("practices", [])
        if not practices:
            issues.append("无最佳实践")
            score -= 0.2
        elif len(practices) < 2:
            issues.append(f"实践过少: {len(practices)}")
            score -= 0.1
        
        # 检查总数量
        total = len(concepts) + len(practices)
        if total < 5:
            issues.append(f"总条目过少: {total}")
            score -= 0.2
        
        # 检查是否有明显污染
        pollution_patterns = [
            r"^模板\s*\d+$",
            r"^模式\s*\d+$",
            r"^无$",
            r"The user wants",
            r"Extract key knowledge"
        ]
        
        for concept in concepts:
            for pattern in pollution_patterns:
                if re.search(pattern, concept, re.IGNORECASE):
                    issues.append(f"概念污染: {concept[:30]}")
                    score -= 0.05
                    break
        
        # 质量等级
        passed = score >= self.THRESHOLDS["acceptable"]
        
        return passed, max(0.0, score), issues
    
    def refine_extraction(self, content: str, topic: str, attempt: int, 
                         previous_result: Dict = None) -> Dict:
        """
        使用重炼策略改进提取
        
        Args:
            content: 搜索内容
            topic: 主题
            attempt: 当前尝试次数
            previous_result: 上次提取结果（用于针对性改进）
        
        Returns:
            改进后的提取结果
        """
        strategy = self.strategy.get_next_strategy(attempt)
        
        if not strategy:
            logger.warning(f"重炼策略耗尽，attempt={attempt}")
            return previous_result or {"concepts": [], "practices": []}
        
        logger.info(f"应用重炼策略: {strategy['name']} - {strategy['description']}")
        
        # 根据策略修改提取逻辑
        modified_content = content
        modified_prompt = None
        
        if strategy.get("content_modifier"):
            modified_content = strategy["content_modifier"](content)
        
        if strategy.get("modifier"):
            modified_prompt = strategy["modifier"]
        
        if strategy.get("focus"):
            # 针对特定字段加强提取
            focus_field = strategy["focus"]
            modified_prompt = f"重点提取{focus_field}，确保每个{focus_field}都有实际内容"
        
        # 调用 LLM（这里需要注入实际的 LLM 客户端）
        if self.llm_client:
            result = self.llm_client.extract_knowledge(
                modified_content, 
                topic, 
                category="",
                custom_prompt=modified_prompt
            )
            return result.get("extracted", {})
        
        return previous_result or {"concepts": [], "practices": []}
    
    def extract_with_refining(self, content: str, topic: str, 
                              sources: List[Dict] = None,
                              max_retries: int = None) -> Dict:
        """
        带重炼机制的提取
        
        Args:
            content: 搜索内容
            topic: 主题
            sources: 搜索结果来源（用于来源追踪）
            max_retries: 最大重试次数
        
        Returns:
            提取结果（带来源追踪）
        """
        max_retries = max_retries or self.MAX_RETRIES
        sources = sources or []
        
        # 第一次提取
        self.stats["total_attempts"] += 1
        
        if self.llm_client:
            first_result = self.llm_client.extract_knowledge(content, topic, "")
        else:
            first_result = self._mock_extract(content, topic)
        
        extracted = first_result.get("extracted", {}) if isinstance(first_result, dict) else {}
        quality_score = first_result.get("quality_score", 0.5) if isinstance(first_result, dict) else 0.5
        
        # 评估质量
        passed, assessed_score, issues = self.assess_quality(extracted)
        
        if passed:
            self.stats["first_success"] += 1
            logger.info(f"首次提取成功 (score={assessed_score:.2f})")
        else:
            logger.warning(f"首次提取质量不达标: {', '.join(issues)}")
            
            # 重炼循环
            for attempt in range(1, max_retries):
                logger.info(f"开始第 {attempt + 1} 次重炼...")
                
                # 等待
                time.sleep(self.RETRY_DELAY * attempt)
                
                # 应用重炼策略
                refined = self.refine_extraction(content, topic, attempt, extracted)
                
                # 评估改进效果
                passed, new_score, new_issues = self.assess_quality(refined)
                
                if passed:
                    self.stats["refined_success"] += 1
                    extracted = refined
                    quality_score = new_score
                    logger.info(f"第 {attempt + 1} 次重炼成功 (score={new_score:.2f})")
                    break
                else:
                    logger.warning(f"第 {attempt + 1} 次重炼仍不达标")
                    extracted = refined  # 保留最新结果继续尝试
            
            if not passed:
                self.stats["final_failed"] += 1
                logger.error(f"重炼 {max_retries} 次后仍不达标，标记待处理")
        
        # 添加来源追踪
        result = self._add_source_tracking(extracted, sources, quality_score)
        
        # 更新统计
        self._update_stats(quality_score)
        
        return result
    
    def _mock_extract(self, content: str, topic: str) -> Dict:
        """模拟提取（用于测试）"""
        import random
        concepts = ["概念A", "概念B", "概念C"] if random.random() > 0.3 else []
        practices = ["实践X", "实践Y"] if random.random() > 0.4 else []
        return {
            "extracted": {
                "concepts": concepts,
                "practices": practices,
                "templates": [],
                "checklists": []
            },
            "quality_score": len(concepts) / 10
        }
    
    def _add_source_tracking(self, extracted: Dict, sources: List[Dict], 
                            quality_score: float) -> Dict:
        """为提取结果添加来源追踪"""
        result = {
            **extracted,
            "_meta": {
                "extracted_at": datetime.now().isoformat(),
                "quality_score": quality_score,
                "sources": [
                    self.source_tracker.create_source(
                        url=s.get("url", ""),
                        title=s.get("title", ""),
                        quality_score=quality_score
                    ) for s in sources[:5]  # 最多记录5个来源
                ],
                "confidence": quality_score
            }
        }
        
        # 为每个概念和实践添加来源引用
        for item_type in ["concepts", "practices", "templates", "checklists"]:
            if item_type in result and result[item_type]:
                for i, item in enumerate(result[item_type]):
                    if isinstance(item, str):
                        result[item_type][i] = {
                            "name": item,
                            "sources": sources[:3] if sources else [],
                            "confidence": quality_score,
                            "verified": quality_score >= 0.6
                        }
                    elif isinstance(item, dict):
                        item["sources"] = sources[:3] if sources else []
                        item["confidence"] = quality_score
                        item["verified"] = quality_score >= 0.6
        
        return result
    
    def _update_stats(self, quality_score: float):
        """更新统计信息"""
        n = self.stats["total_attempts"]
        current_avg = self.stats["avg_quality"]
        self.stats["avg_quality"] = (current_avg * (n - 1) + quality_score) / n
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        return {
            **self.stats,
            "success_rate": (self.stats["first_success"] + self.stats["refined_success"]) / 
                           max(1, self.stats["total_attempts"]) * 100,
            "refine_rate": self.stats["refined_success"] / 
                          max(1, self.stats["first_success"] + self.stats["refined_success"]) * 100
        }
    
    def reset_stats(self):
        """重置统计"""
        self.stats = {
            "total_attempts": 0,
            "first_success": 0,
            "refined_success": 0,
            "final_failed": 0,
            "avg_quality": 0.0
        }


def create_quality_assurer(llm_client=None) -> QualityAssurer:
    """创建质量保障器实例"""
    return QualityAssurer(llm_client)


if __name__ == "__main__":
    # 测试
    assurer = create_quality_assurer()
    
    # 测试质量评估
    test_cases = [
        {"concepts": ["A", "B", "C"], "practices": ["X", "Y"]},
        {"concepts": ["A"], "practices": []},
        {"concepts": [], "practices": []},
    ]
    
    for i, case in enumerate(test_cases):
        passed, score, issues = assurer.assess_quality(case)
        print(f"测试 {i + 1}: passed={passed}, score={score:.2f}, issues={issues}")
    
    print("\n统计:", assurer.get_stats())
