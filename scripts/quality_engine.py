#!/usr/bin/env python3
"""
Quality Engine - 统一的质量评估引擎
整合所有质量评估逻辑，避免重复实现
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

from config import QUALITY_THRESHOLDS


@dataclass
class QualityResult:
    """质量评估结果"""
    passed: bool
    score: float
    issues: List[str]
    cleaned: Optional[Dict[str, Any]] = None


class QualityEngine:
    """统一质量评估引擎"""
    
    def __init__(self):
        self.min_quality = QUALITY_THRESHOLDS.get("min_quality", 0.6)
        self.excellent_threshold = QUALITY_THRESHOLDS.get("excellent_threshold", 0.8)
        self.good_threshold = QUALITY_THRESHOLDS.get("good_threshold", 0.6)
        self.acceptable_threshold = QUALITY_THRESHOLDS.get("acceptable_threshold", 0.4)
        self.min_concepts = QUALITY_THRESHOLDS.get("min_concepts", 5)
        self.min_practices = QUALITY_THRESHOLDS.get("min_practices", 3)
    
    def evaluate(self, extracted: Dict[str, Any]) -> QualityResult:
        """评估提取质量
        
        Args:
            extracted: 提取的知识数据
        
        Returns:
            QualityResult包含通过状态、分数、问题列表
        """
        if not extracted:
            return QualityResult(
                passed=False,
                score=0.0,
                issues=["No data extracted"]
            )
        
        score = self.calculate_score(extracted)
        issues = self.validate(extracted, score)
        cleaned = self.clean(extracted)
        
        passed = score >= self.acceptable_threshold and len(issues) == 0
        
        return QualityResult(
            passed=passed,
            score=score,
            issues=issues,
            cleaned=cleaned
        )
    
    def calculate_score(self, extracted: Dict[str, Any]) -> float:
        """计算质量分数 (0-1)
        
        基于:
        - concepts数量和结构完整性
        - practices数量和结构完整性
        - 其他实体类型
        """
        score = 0.0
        
        concepts = extracted.get("concepts", [])
        practices = extracted.get("practices", [])
        
        # 1. 数量得分 (0-0.3)
        score += min(len(concepts) * 0.02, 0.15)
        score += min(len(practices) * 0.03, 0.15)
        
        # 2. 结构完整性得分 (0-0.3)
        structure_bonus = 0.0
        
        if len(concepts) >= 5:
            structured_count = sum(1 for c in concepts if isinstance(c, dict) and c.get('name'))
            if structured_count >= len(concepts) * 0.5:
                structure_bonus += 0.15
            
            has_levels = any(isinstance(c, dict) and c.get('level') for c in concepts if isinstance(c, dict))
            has_definitions = any(isinstance(c, dict) and c.get('definition') for c in concepts if isinstance(c, dict))
            has_examples = any(isinstance(c, dict) and c.get('examples') for c in concepts if isinstance(c, dict))
            
            if has_levels:
                structure_bonus += 0.05
            if has_definitions:
                structure_bonus += 0.05
            if has_examples:
                structure_bonus += 0.05
        
        if len(practices) >= 3:
            structured_count = sum(1 for p in practices if isinstance(p, dict) and (p.get('description') or p.get('steps')))
            if structured_count >= len(practices) * 0.5:
                structure_bonus += 0.1
            
            has_steps = any(isinstance(p, dict) and p.get('steps') for p in practices if isinstance(p, dict))
            has_tools = any(isinstance(p, dict) and p.get('tools') for p in practices if isinstance(p, dict))
            has_pitfalls = any(isinstance(p, dict) and p.get('pitfalls') for p in practices if isinstance(p, dict))
            
            if has_steps:
                structure_bonus += 0.03
            if has_tools:
                structure_bonus += 0.03
            if has_pitfalls:
                structure_bonus += 0.04
        
        score += min(structure_bonus, 0.3)
        
        # 3. 额外实体得分 (0-0.2)
        has_templates = bool(extracted.get("templates"))
        has_patterns = bool(extracted.get("patterns"))
        has_checklists = bool(extracted.get("checklists"))
        score += (has_templates * 0.05 + has_patterns * 0.05 + has_checklists * 0.1)
        
        # 4. 基础分 (0.05)
        if concepts or practices:
            score += 0.05
        
        return min(score, 1.0)
    
    def validate(self, extracted: Dict[str, Any], score: float) -> List[str]:
        """验证提取内容，返回问题列表"""
        issues = []
        
        concepts = extracted.get("concepts", [])
        practices = extracted.get("practices", [])
        
        # 数量检查
        if len(concepts) < self.min_concepts:
            issues.append(f"Concepts数量不足: {len(concepts)} < {self.min_concepts}")
        
        if len(practices) < self.min_practices:
            issues.append(f"Practices数量不足: {len(practices)} < {self.min_practices}")
        
        # 污染检查
        pollution_patterns = [
            "无", "暂无", "无内容", "None", "null", "[]",
            "模板 1", "模板 2", "The user wants", "Extract key"
        ]
        
        for concept in concepts:
            if isinstance(concept, str):
                for pattern in pollution_patterns:
                    if pattern.lower() in concept.lower():
                        issues.append(f"概念包含污染词: {concept[:20]}")
                        break
            elif isinstance(concept, dict):
                name = concept.get("name", "")
                for pattern in pollution_patterns:
                    if pattern.lower() in name.lower():
                        issues.append(f"概念名称包含污染词: {name[:20]}")
                        break
        
        for practice in practices:
            if isinstance(practice, str):
                for pattern in pollution_patterns:
                    if pattern.lower() in practice.lower():
                        issues.append(f"实践包含污染词: {practice[:20]}")
                        break
        
        return issues
    
    def clean(self, extracted: Dict[str, Any]) -> Dict[str, Any]:
        """清理提取内容"""
        cleaned = {}
        
        for key in ["concepts", "practices", "templates", "patterns", "checklists"]:
            items = extracted.get(key, [])
            if not isinstance(items, list):
                cleaned[key] = []
                continue
            
            valid_items = []
            for item in items:
                if isinstance(item, dict) and item.get("name"):
                    name = item["name"]
                    if len(name) >= 2 and name not in ["无", "暂无", "None"]:
                        valid_items.append(item)
                elif isinstance(item, str) and len(item) >= 2:
                    if item not in ["无", "暂无", "None", "null", "[]"]:
                        valid_items.append(item)
            
            cleaned[key] = valid_items
        
        return cleaned
    
    def is_acceptable(self, score: float) -> bool:
        """判断分数是否可接受"""
        return score >= self.acceptable_threshold
    
    def get_quality_level(self, score: float) -> str:
        """获取质量等级"""
        if score >= self.excellent_threshold:
            return "excellent"
        elif score >= self.good_threshold:
            return "good"
        elif score >= self.acceptable_threshold:
            return "acceptable"
        else:
            return "poor"


_global_engine: Optional[QualityEngine] = None


def get_quality_engine() -> QualityEngine:
    """获取全局质量引擎实例"""
    global _global_engine
    if _global_engine is None:
        _global_engine = QualityEngine()
    return _global_engine


def evaluate_extraction(extracted: Dict[str, Any]) -> QualityResult:
    """快速评估提取质量"""
    return get_quality_engine().evaluate(extracted)


def calculate_quality_score(extracted: Dict[str, Any]) -> float:
    """快速计算质量分数"""
    if extracted is None:
        return 0.0
    return get_quality_engine().calculate_score(extracted)
