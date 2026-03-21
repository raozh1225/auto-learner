#!/usr/bin/env python3
"""
knowledge_quality.py - 知识质量评估模块
"""

import json
import os
import sys
from typing import Dict, List, Optional
from datetime import datetime
from collections import Counter


class QualityLevel:
    """质量等级定义"""
    
    EXCELLENT = "excellent"      # >= 0.8
    GOOD = "good"                 # >= 0.6
    ACCEPTABLE = "acceptable"     # >= 0.4
    LOW = "low"                   # >= 0.2
    POOR = "poor"                 # < 0.2
    
    LEVELS = {
        EXCELLENT: {"min": 0.8, "max": 1.0, "label": "优秀"},
        GOOD: {"min": 0.6, "max": 0.8, "label": "良好"},
        ACCEPTABLE: {"min": 0.4, "max": 0.6, "label": "可接受"},
        LOW: {"min": 0.2, "max": 0.4, "label": "较低"},
        POOR: {"min": 0.0, "max": 0.2, "label": "差"}
    }
    
    @classmethod
    def get_level(cls, score: float) -> str:
        """根据分数获取等级"""
        for level, config in cls.LEVELS.items():
            if config["min"] <= score < config["max"]:
                return level
        return cls.POOR


class QualityMetrics:
    """质量指标计算"""
    
    @staticmethod
    def completeness_score(topic: dict) -> float:
        """
        计算完整性分数
        
        考虑因素:
        - 是否有描述
        - 概念数量
        - 实践数量
        - 模板数量
        """
        score = 0.0
        
        # 有描述 +0.2
        if topic.get("description"):
            score += 0.2
        
        # 概念数量 +0.3 (10个以上满分)
        concepts = topic.get("concepts", [])
        score += min(len(concepts) / 10, 1.0) * 0.3
        
        # 实践数量 +0.3 (5个以上满分)
        practices = topic.get("practices", [])
        score += min(len(practices) / 5, 1.0) * 0.3
        
        # 模板数量 +0.2 (3个以上满分)
        templates = topic.get("templates", [])
        score += min(len(templates) / 3, 1.0) * 0.2
        
        return min(score, 1.0)
    
    @staticmethod
    def quality_score(topic: dict, sources: List[dict] = None) -> float:
        """
        综合质量分数
        
        考虑因素:
        - 来源质量
        - 内容长度
        - 时效性
        - 完整性
        """
        score = 0.0
        
        # 来源质量 +40%
        if sources:
            avg_source_quality = sum(s.get("quality", 0.5) for s in sources) / len(sources)
            score += avg_source_quality * 0.4
        else:
            # 无来源信息，默认中等
            score += 0.4
        
        # 完整性 +30%
        completeness = QualityMetrics.completeness_score(topic)
        score += completeness * 0.3
        
        # 内容深度 +20% (平均长度)
        all_content = (
            [topic.get("description", "")] +
            topic.get("concepts", []) +
            topic.get("practices", [])
        )
        avg_length = sum(len(c) for c in all_content) / len(all_content) if all_content else 0
        length_score = min(avg_length / 50, 1.0)  # 50字符为满分
        score += length_score * 0.2
        
        # 时效性 +10%
        last_updated = topic.get("last_learned") or topic.get("_meta", {}).get("updated_at")
        if last_updated:
            try:
                if isinstance(last_updated, str):
                    last_updated = datetime.fromisoformat(last_updated)
                days_since = (datetime.now() - last_updated).days
                
                if days_since < 30:
                    score += 0.1
                elif days_since < 90:
                    score += 0.05
                elif days_since < 180:
                    score += 0.02
                # >180天不加分
            except Exception as e:
                logger.warning(f"Unexpected error in knowledge_quality.py:124: {e}")
        
        return min(score, 1.0)
    
    @staticmethod
    def freshness_score(topic: dict) -> float:
        """
        新鲜度分数
        
        用于判断是否需要刷新
        """
        last_updated = topic.get("last_learned")
        if not last_updated:
            return 1.0  # 从未更新，最新鲜
        
        try:
            if isinstance(last_updated, str):
                last_updated = datetime.fromisoformat(last_updated)
            days_since = (datetime.now() - last_updated).days
            
            # 30天内: 1.0
            # 30-90天: 0.8
            # 90-180天: 0.5
            # >180天: 0.2
            if days_since <= 30:
                return 1.0
            elif days_since <= 90:
                return 0.8
            elif days_since <= 180:
                return 0.5
            else:
                return 0.2
        except:
            return 0.5


class KnowledgeQualityAnalyzer:
    """知识质量分析器"""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.metrics = QualityMetrics()
        self.level = QualityLevel()
    
    def analyze_topic(self, topic: dict, sources: List[dict] = None) -> dict:
        """
        分析单个主题的质量
        
        Returns:
            {
                "topic_id": str,
                "quality_score": float,
                "quality_level": str,
                "metrics": {...},
                "suggestions": [...]
            }
        """
        quality_score = self.metrics.quality_score(topic, sources)
        quality_level = self.level.get_level(quality_score)
        completeness = self.metrics.completeness_score(topic)
        freshness = self.metrics.freshness_score(topic)
        
        suggestions = []
        
        # 生成改进建议
        if completeness < 0.5:
            suggestions.append("内容不够完整，建议增加更多实践案例")
        
        if len(topic.get("concepts", [])) < 5:
            suggestions.append("概念数量较少，建议扩展相关概念")
        
        if len(topic.get("practices", [])) < 3:
            suggestions.append("实践数量不足，建议添加更多最佳实践")
        
        if freshness < 0.5:
            suggestions.append(f"内容可能已过时，建议重新学习更新")
        
        return {
            "topic_id": topic.get("id", ""),
            "topic_name": topic.get("name", ""),
            "quality_score": quality_score,
            "quality_level": quality_level,
            "quality_label": QualityLevel.LEVELS[quality_level]["label"],
            "metrics": {
                "completeness": completeness,
                "freshness": freshness
            },
            "counts": {
                "concepts": len(topic.get("concepts", [])),
                "practices": len(topic.get("practices", [])),
                "templates": len(topic.get("templates", []))
            },
            "suggestions": suggestions
        }
    
    def analyze_graph(self, graph: dict) -> dict:
        """
        分析整个知识图谱的质量
        
        Returns:
            {
                "summary": {...},
                "by_level": {...},
                "low_quality_topics": [...],
                "stale_topics": [...]
            }
        """
        all_topics = []
        
        for category_id, category in graph.get("categories", {}).items():
            for topic in category.get("topics", []):
                analysis = self.analyze_topic(topic)
                analysis["category"] = category_id
                all_topics.append(analysis)
        
        # 统计汇总
        total = len(all_topics)
        by_level = Counter(t["quality_level"] for t in all_topics)
        
        avg_score = sum(t["quality_score"] for t in all_topics) / total if total > 0 else 0
        
        # 低质量主题
        low_quality = [
            t for t in all_topics 
            if t["quality_level"] in [QualityLevel.LOW, QualityLevel.POOR]
        ]
        
        # 需要刷新的主题
        stale = [
            t for t in all_topics
            if t["metrics"]["freshness"] < 0.5
        ]
        
        return {
            "summary": {
                "total_topics": total,
                "average_quality_score": avg_score,
                "quality_distribution": dict(by_level)
            },
            "by_level": {
                level: {
                    "count": by_level[level],
                    "percentage": by_level[level] / total * 100 if total > 0 else 0,
                    "label": QualityLevel.LEVELS[level]["label"]
                }
                for level in QualityLevel.LEVELS
            },
            "low_quality_topics": sorted(
                low_quality,
                key=lambda t: t["quality_score"]
            ),
            "stale_topics": sorted(
                stale,
                key=lambda t: t["metrics"]["freshness"]
            ),
            "analyzed_at": datetime.now().isoformat()
        }


def run_quality_analysis() -> dict:
    """运行质量分析"""
    SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")
    OUTPUT_DIR = os.path.join(SKILL_DIR, "output", "quality_reports")
    
    # 加载
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    # 分析
    analyzer = KnowledgeQualityAnalyzer()
    result = analyzer.analyze_graph(graph)
    
    # 保存报告
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    report_file = os.path.join(
        OUTPUT_DIR,
        f"quality_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )
    
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    # 打印摘要
    summary = result["summary"]
    print(f"\n质量分析完成:")
    print(f"  总主题数: {summary['total_topics']}")
    print(f"  平均质量: {summary['average_quality_score']:.2f}")
    print()
    print("  质量分布:")
    for level, info in result["by_level"].items():
        if info["count"] > 0:
            print(f"    {info['label']}: {info['count']} ({info['percentage']:.1f}%)")
    
    print()
    print(f"  低质量主题: {len(result['low_quality_topics'])}")
    print(f"  需要刷新: {len(result['stale_topics'])}")
    print()
    print(f"报告已保存: {report_file}")
    
    return result


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="知识质量分析")
    parser.add_argument("--output", type=str, help="输出文件路径")
    
    args = parser.parse_args()
    
    result = run_quality_analysis()
    
    # 输出低质量主题列表
    if result["low_quality_topics"]:
        print("\n低质量主题列表 (建议重新学习):")
        for topic in result["low_quality_topics"][:10]:
            print(f"  [{topic['quality_label']}] {topic['topic_id']}: {topic['topic_name']}")
            for suggestion in topic["suggestions"]:
                print(f"    - {suggestion}")
