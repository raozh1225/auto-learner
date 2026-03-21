#!/usr/bin/env python3
"""
Integration Tests - 集成测试 v4.2
"""

import os
import sys
import json
import tempfile
import unittest
from unittest.mock import Mock, patch, MagicMock

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(TEST_DIR)
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
sys.path.insert(0, SCRIPTS_DIR)
sys.path.insert(0, SKILL_DIR)


class TestIntegration(unittest.TestCase):
    """集成测试"""
    
    def test_quality_integration_with_assurer(self):
        """测试质量集成与质量保障模块的集成"""
        from quality_integration import get_quality_integration
        
        qi = get_quality_integration()
        
        extracted = {
            "concepts": ["A", "B", "C"],
            "practices": ["X", "Y", "Z"]
        }
        
        passed, score, issues = qi.assess_extraction_quality(extracted)
        
        self.assertTrue(passed)
        self.assertGreater(score, 0.5)
    
    def test_knowledge_graph_merge_with_dedup(self):
        """测试知识图谱合并时的去重"""
        from knowledge_graph import KnowledgeGraph
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            f.write('{"categories": {}, "entities": {"templates": [], "patterns": [], "checklists": {}, "glossary": []}}')
            temp_file = f.name
        
        try:
            graph = KnowledgeGraph(temp_file)
            graph.add_category("test", "测试")
            graph.add_topic("test", {"id": "t1", "name": "Test", "concepts": ["A"], "practices": ["X"]})
            graph.add_topic("test", {"id": "t2", "name": "Test", "concepts": ["A", "B"], "practices": ["X", "Y"]})
            
            concept_count = sum(
                len(t.get("concepts", [])) 
                for cat in graph.data["categories"].values() 
                for t in cat.get("topics", [])
            )
            
            self.assertLessEqual(concept_count, 3)
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
    
    def test_search_manager_validation(self):
        """测试搜索管理器的输入验证"""
        from search_manager import SearchManager
        
        sm = SearchManager()
        
        valid, msg = sm._validate_query("API设计")
        self.assertTrue(valid)
        
        valid, msg = sm._validate_query("; rm -rf")
        self.assertFalse(valid)
        
        valid, msg = sm._validate_query("A")
        self.assertFalse(valid)
        
        valid, msg = sm._validate_query("A" * 300)
        self.assertFalse(valid)
    
    def test_skill_hooks_integration(self):
        """测试 Skill 钩子与反馈闭环的集成"""
        from skill_hooks import get_skill_hooks
        
        hooks = get_skill_hooks()
        hooks.record_knowledge_usage("test-skill", "test-knowledge", "concept", True)
        
        stats = hooks.get_stats()
        self.assertTrue(stats.get("enabled"))
    
    def test_constants_module(self):
        """测试常量模块"""
        from constants import QualityPatterns, LengthConstraints, ThresholdValues
        
        self.assertGreater(len(QualityPatterns.LOW_QUALITY_PATTERNS), 0)
        self.assertGreater(len(QualityPatterns.LLM_ARTIFACT_PATTERNS), 0)
        
        self.assertEqual(LengthConstraints.MIN_CONCEPT_LENGTH, 2)
        self.assertEqual(LengthConstraints.MIN_PRACTICE_LENGTH, 10)
        
        self.assertEqual(ThresholdValues.MIN_QUALITY_SCORE, 0.4)
    
    def test_error_handler_decorator(self):
        """测试错误处理装饰器"""
        from error_handler import error_handler
        
        @error_handler(default_return="fallback", log_traceback=False)
        def success_func():
            return "success"
        
        @error_handler(default_return="fallback", log_traceback=False)
        def fail_func():
            raise ValueError("test error")
        
        self.assertEqual(success_func(), "success")
        self.assertEqual(fail_func(), "fallback")
    
    def test_lru_cache_eviction(self):
        """测试 LRU 缓存驱逐"""
        from lru_cache import LRUCache
        
        cache = LRUCache(max_size=2)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.set("c", 3)
        
        self.assertIsNone(cache.get("a"))
        self.assertEqual(cache.get("c"), 3)
    
    def test_data_cleaner_detection(self):
        """测试数据清理器检测"""
        from data_cleaner import DataCleaner
        
        cleaner = DataCleaner()
        
        self.assertTrue(cleaner.is_polluted("无"))
        self.assertTrue(cleaner.is_polluted("模板 1"))
        self.assertTrue(cleaner.is_polluted("The user wants"))
        
        self.assertTrue(cleaner.is_too_short("A", 10))
        self.assertTrue(cleaner.is_too_short("AB", 10))


class TestAPIFunctions(unittest.TestCase):
    """API 函数测试"""
    
    def test_api_response(self):
        """测试 API 响应"""
        from api_server import APIResponse
        
        resp = APIResponse(success=True, data={"key": "value"})
        
        self.assertTrue(resp.success)
        self.assertEqual(resp.data["key"], "value")
        self.assertIsNotNone(resp.timestamp)
    
    def test_metrics_collector(self):
        """测试指标收集器"""
        from metrics_collector import MetricsCollector
        
        m = MetricsCollector()
        m.increment("test.counter", 5)
        m.gauge("test.gauge", 42.5)
        m.histogram("test.histogram", 0.8)
        
        self.assertEqual(m.get_counter("test.counter"), 5)
        self.assertEqual(m.get_gauge("test.gauge"), 42.5)


def run_integration_tests():
    """运行集成测试"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestAPIFunctions))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    print("INTEGRATION TEST SUMMARY")
    print("=" * 60)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print("=" * 60)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_integration_tests()
    sys.exit(0 if success else 1)
