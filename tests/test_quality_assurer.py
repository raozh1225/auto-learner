#!/usr/bin/env python3
"""
质量保障模块测试
"""

import os
import sys
import unittest

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))


class TestSourceTracker(unittest.TestCase):
    """来源追踪器测试"""
    
    def test_get_domain_weight(self):
        """测试域名权重获取"""
        from quality_assurer import SourceTracker
        
        wikipedia_weight = SourceTracker.get_domain_weight("https://en.wikipedia.org/wiki/Test")
        self.assertGreater(wikipedia_weight, 0.9)
        
        github_weight = SourceTracker.get_domain_weight("https://github.com/user/repo")
        self.assertGreater(github_weight, 0.8)
        
        unknown_weight = SourceTracker.get_domain_weight("https://example.com")
        self.assertGreaterEqual(unknown_weight, 0.5)
    
    def test_create_source(self):
        """测试创建来源信息"""
        from quality_assurer import SourceTracker
        
        source = SourceTracker.create_source(
            url="https://example.com/article",
            title="Test Article",
            quality_score=0.8
        )
        
        self.assertEqual(source.url, "https://example.com/article")
        self.assertEqual(source.title, "Test Article")
        self.assertEqual(source.domain, "example.com")
        self.assertEqual(source.quality_score, 0.8)


class TestKnowledgeItem(unittest.TestCase):
    """知识条目测试"""
    
    def test_calculate_confidence(self):
        """测试置信度计算"""
        from quality_assurer import KnowledgeItem, SourceInfo
        
        sources = [
            SourceInfo(url="https://example.com", weight=0.8, quality_score=0.9),
            SourceInfo(url="https://wiki.com", weight=0.9, quality_score=0.8)
        ]
        
        item = KnowledgeItem(
            name="Test Concept",
            item_type="concept",
            sources=sources,
            use_count=5
        )
        
        confidence = item.calculate_confidence()
        self.assertGreater(confidence, 0.8)
        self.assertLessEqual(confidence, 1.0)
    
    def test_confidence_no_sources(self):
        """测试无来源时的置信度"""
        from quality_assurer import KnowledgeItem
        
        item = KnowledgeItem(
            name="Test",
            item_type="concept",
            sources=[]
        )
        
        confidence = item.calculate_confidence()
        self.assertEqual(confidence, 0.3)


class TestQualityAssurer(unittest.TestCase):
    """质量保障器测试"""
    
    def setUp(self):
        from quality_assurer import QualityAssurer
        self.assurer = QualityAssurer()
    
    def test_assess_quality_excellent(self):
        """测试优秀质量评估"""
        extracted = {
            "concepts": ["A", "B", "C", "D", "E"],
            "practices": ["X", "Y", "Z"]
        }
        
        passed, score, issues = self.assurer.assess_quality(extracted)
        
        self.assertTrue(passed)
        self.assertGreater(score, 0.5)
        self.assertEqual(len(issues), 0)
    
    def test_assess_quality_empty(self):
        """测试空数据质量评估"""
        extracted = {}
        
        passed, score, issues = self.assurer.assess_quality(extracted)
        
        self.assertFalse(passed)
        self.assertEqual(score, 0.0)
        self.assertIn("空提取", issues)
    
    def test_assess_quality_insufficient(self):
        """测试数据不足质量评估"""
        extracted = {
            "concepts": []
        }
        
        passed, score, issues = self.assurer.assess_quality(extracted)
        
        self.assertFalse(passed)
        self.assertLess(score, 0.5)
    
    def test_assess_quality_pollution(self):
        """测试污染检测"""
        from quality_assurer import QualityAssurer
        
        extracted = {
            "concepts": ["The user wants", "Extract key knowledge", "模板 1", "A", "B", "C"],
            "practices": ["实践A", "B", "C"]
        }
        
        passed, score, issues = self.assurer.assess_quality(extracted)
        
        pollution_issues = [i for i in issues if "污染" in i or "user" in i.lower()]
        self.assertGreater(len(pollution_issues), 0)
    
    def test_get_stats(self):
        """测试统计获取"""
        stats = self.assurer.get_stats()
        
        self.assertIn("total_attempts", stats)
        self.assertIn("success_rate", stats)
        self.assertIn("refine_rate", stats)
    
    def test_reset_stats(self):
        """测试统计重置"""
        self.assurer.stats["total_attempts"] = 10
        
        self.assurer.reset_stats()
        
        self.assertEqual(self.assurer.stats["total_attempts"], 0)


class TestRefiningStrategy(unittest.TestCase):
    """重炼策略测试"""
    
    def test_get_next_strategy(self):
        """测试获取下一个策略"""
        from quality_assurer import RefiningStrategy
        
        strategy_1 = RefiningStrategy.get_next_strategy(0)
        self.assertIsNotNone(strategy_1)
        self.assertEqual(strategy_1["name"], "expand_search")
        
        strategy_2 = RefiningStrategy.get_next_strategy(1)
        self.assertEqual(strategy_2["name"], "simplify_query")
    
    def test_get_next_strategy_exhausted(self):
        """测试策略耗尽"""
        from quality_assurer import RefiningStrategy
        
        strategy = RefiningStrategy.get_next_strategy(10)
        self.assertIsNone(strategy)


class TestQualityThresholds(unittest.TestCase):
    """质量阈值测试"""
    
    def test_threshold_levels(self):
        """测试阈值级别"""
        from quality_assurer import QualityAssurer
        
        thresholds = QualityAssurer.THRESHOLDS
        
        self.assertEqual(thresholds["excellent"], 0.8)
        self.assertEqual(thresholds["good"], 0.6)
        self.assertEqual(thresholds["acceptable"], 0.4)
        self.assertEqual(thresholds["poor"], 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
