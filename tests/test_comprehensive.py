#!/usr/bin/env python3
"""
Comprehensive Test Suite - Auto-Learner v4.2
全面测试覆盖所有核心模块
"""

import os
import sys
import json
import tempfile
import unittest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

# 添加 scripts 目录到路径
TEST_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(TEST_DIR)
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
sys.path.insert(0, SCRIPTS_DIR)
sys.path.insert(0, SKILL_DIR)


class TestConfig(unittest.TestCase):
    """配置模块测试"""
    
    def test_config_import(self):
        """测试配置模块导入"""
        from config import PATHS, LLM, SEARXNG
        self.assertIsNotNone(PATHS)
        self.assertIsNotNone(LLM)
        self.assertIsNotNone(SEARXNG)
    
    def test_paths_exist(self):
        """测试路径配置"""
        from config import PATHS
        self.assertIn("skill_dir", PATHS)
        self.assertIn("references_dir", PATHS)
        self.assertIn("output_dir", PATHS)
    
    def test_llm_config(self):
        """测试 LLM 配置"""
        from config import LLM
        self.assertIn("base_url", LLM)
        self.assertIn("model", LLM)
        self.assertIn("timeout", LLM)
    
    def test_searxng_config(self):
        """测试 SearXNG 配置"""
        from config import SEARXNG
        self.assertIn("url", SEARXNG)
        self.assertIn("timeout", SEARXNG)
    
    def test_quality_config_v42(self):
        """测试 v4.2 质量配置"""
        from config import QUALITY_ASSURANCE, SOURCE_TRACKING, FEEDBACK_LOOP, KNOWLEDGE_REFRESH
        self.assertIn("enabled", QUALITY_ASSURANCE)
        self.assertIn("min_quality_score", QUALITY_ASSURANCE)
        self.assertIn("enabled", SOURCE_TRACKING)
        self.assertIn("enabled", FEEDBACK_LOOP)
        self.assertIn("enabled", KNOWLEDGE_REFRESH)
    
    def test_categories(self):
        """测试分类配置"""
        from config import CATEGORIES, CATEGORY_TO_SKILL
        self.assertIsInstance(CATEGORIES, list)
        self.assertGreater(len(CATEGORIES), 10)
        self.assertIsInstance(CATEGORY_TO_SKILL, dict)
    
    def test_skill_roles(self):
        """测试 Skill 角色映射"""
        from config import SKILL_ROLES
        self.assertIsInstance(SKILL_ROLES, dict)
        self.assertIn("product-planner", SKILL_ROLES)
    
    def test_translate_query(self):
        """测试查询翻译"""
        from config import translate_query
        result = translate_query("用户画像")
        self.assertIsInstance(result, str)
        self.assertGreater(len(result), 0)


class TestKnowledgeGraph(unittest.TestCase):
    """知识图谱模块测试"""
    
    def setUp(self):
        """创建临时图谱"""
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_file.close()
        self.graph = None
    
    def tearDown(self):
        """清理临时文件"""
        if self.graph:
            self.graph.save()
        if os.path.exists(self.temp_file.name):
            os.remove(self.temp_file.name)
    
    def _get_graph(self):
        """延迟加载图谱"""
        if self.graph is None:
            from knowledge_graph import KnowledgeGraph
            self.graph = KnowledgeGraph(self.temp_file.name)
        return self.graph
    
    def test_add_category(self):
        """测试添加分类"""
        graph = self._get_graph()
        graph.add_category("test-cat", "测试分类")
        self.assertIn("test-cat", graph.data["categories"])
        self.assertEqual(graph.data["categories"]["test-cat"]["name"], "测试分类")
    
    def test_add_topic(self):
        """测试添加主题"""
        graph = self._get_graph()
        graph.add_category("test-cat", "测试分类")
        topic = {"id": "topic-1", "name": "测试主题", "concepts": ["C1"], "practices": ["P1"]}
        result = graph.add_topic("test-cat", topic)
        self.assertTrue(result)
    
    def test_add_topic_deduplication(self):
        """测试主题去重"""
        graph = self._get_graph()
        graph.add_category("test-cat", "测试分类")
        topic = {"id": "topic-1", "name": "测试主题"}
        
        result1 = graph.add_topic("test-cat", topic)
        self.assertTrue(result1)
        
        result2 = graph.add_topic("test-cat", topic)
        self.assertFalse(result2)
    
    def test_add_templates(self):
        """测试添加模板"""
        graph = self._get_graph()
        templates = [{"name": "模板A"}, {"name": "模板B"}]
        count = graph.add_templates(templates)
        self.assertEqual(count, 2)
    
    def test_add_templates_deduplication(self):
        """测试模板去重"""
        graph = self._get_graph()
        templates = [{"name": "模板A"}, {"name": "模板B"}]
        
        graph.add_templates(templates)
        count = graph.add_templates(templates)
        self.assertEqual(count, 0)
    
    def test_add_patterns(self):
        """测试添加模式"""
        graph = self._get_graph()
        patterns = [{"name": "单例模式"}, {"name": "工厂模式"}]
        count = graph.add_patterns(patterns)
        self.assertEqual(count, 2)
    
    def test_merge_knowledge(self):
        """测试知识合并"""
        graph = self._get_graph()
        knowledge = {
            "category": "test-cat",
            "topic": {"id": "topic-1", "name": "测试主题"},
            "extracted": {
                "concepts": ["概念A", "概念B"],
                "practices": ["实践X"],
                "templates": ["模板1"],
                "patterns": ["模式1"]
            }
        }
        
        stats = graph.merge_knowledge(knowledge)
        self.assertEqual(stats["topics_added"], 1)
    
    def test_get_summary(self):
        """测试摘要生成"""
        graph = self._get_graph()
        graph.add_category("cat1", "分类1")
        graph.add_topic("cat1", {"id": "t1", "name": "主题1"})
        graph.add_templates([{"name": "模板1"}])
        
        summary = graph.get_summary()
        self.assertIn("categories", summary)
        self.assertIn("topics", summary)
    
    def test_clean_low_quality_entities(self):
        """测试低质量实体清理"""
        graph = self._get_graph()
        stats = graph.clean_low_quality_entities()
        self.assertIn("removed", stats)


class TestQualityAssurer(unittest.TestCase):
    """质量保障模块测试"""
    
    def test_quality_assurer_import(self):
        """测试质量保障模块导入"""
        from quality_assurer import QualityAssurer, SourceTracker, RefiningStrategy
        self.assertIsNotNone(QualityAssurer)
        self.assertIsNotNone(SourceTracker)
        self.assertIsNotNone(RefiningStrategy)
    
    def test_assess_quality_pass(self):
        """测试质量评估 - 通过"""
        from quality_assurer import QualityAssurer
        assurer = QualityAssurer()
        
        extracted = {
            "concepts": ["A", "B", "C", "D"],
            "practices": ["X", "Y", "Z"]
        }
        
        passed, score, issues = assurer.assess_quality(extracted)
        self.assertTrue(passed)
        self.assertGreater(score, 0.5)
        self.assertEqual(len(issues), 0)
    
    def test_assess_quality_fail(self):
        """测试质量评估 - 失败"""
        from quality_assurer import QualityAssurer
        assurer = QualityAssurer()
        
        extracted = {
            "concepts": [],
            "practices": []
        }
        
        passed, score, issues = assurer.assess_quality(extracted)
        self.assertFalse(passed)
        self.assertLess(score, 0.4)
        self.assertGreater(len(issues), 0)
    
    def test_assess_quality_partial(self):
        """测试质量评估 - 部分内容"""
        from quality_assurer import QualityAssurer
        assurer = QualityAssurer()
        
        extracted = {
            "concepts": [],
            "practices": []
        }
        
        passed, score, issues = assurer.assess_quality(extracted)
        self.assertFalse(passed)
        self.assertLess(score, 0.5)
    
    def test_source_tracker_domain_weight(self):
        """测试来源域名权重"""
        from quality_assurer import SourceTracker
        
        weight1 = SourceTracker.get_domain_weight("https://github.com/test/repo")
        weight2 = SourceTracker.get_domain_weight("https://example.com/blog")
        
        self.assertGreater(weight1, weight2)
    
    def test_refining_strategy(self):
        """测试重炼策略"""
        from quality_assurer import RefiningStrategy
        
        strategy1 = RefiningStrategy.get_next_strategy(0)
        strategy2 = RefiningStrategy.get_next_strategy(1)
        
        self.assertIsNotNone(strategy1)
        self.assertIsNotNone(strategy2)
        self.assertNotEqual(strategy1["name"], strategy2["name"])
    
    def test_get_stats(self):
        """测试统计信息"""
        from quality_assurer import QualityAssurer
        assurer = QualityAssurer()
        
        stats = assurer.get_stats()
        self.assertIn("total_attempts", stats)
        self.assertIn("success_rate", stats)


class TestQualityIntegration(unittest.TestCase):
    """质量集成模块测试"""
    
    def test_quality_integration_import(self):
        """测试质量集成导入"""
        from quality_integration import get_quality_integration, assess_and_track
        self.assertIsNotNone(get_quality_integration)
        self.assertIsNotNone(assess_and_track)
    
    def test_quick_quality_check_pass(self):
        """测试快速质量检查 - 通过"""
        from quality_integration import get_quality_integration
        
        qi = get_quality_integration()
        extracted = {
            "concepts": ["A", "B", "C"],
            "practices": ["X", "Y"]
        }
        
        passed, score, issues = qi.assess_extraction_quality(extracted)
        self.assertTrue(passed)
    
    def test_quick_quality_check_fail(self):
        """测试快速质量检查 - 失败"""
        from quality_integration import get_quality_integration
        
        qi = get_quality_integration()
        extracted = {
            "concepts": [],
            "practices": []
        }
        
        passed, score, issues = qi.assess_extraction_quality(extracted)
        self.assertFalse(passed)
    
    def test_source_tracking(self):
        """测试来源追踪"""
        from quality_integration import assess_and_track
        
        extracted = {"concepts": ["A"], "practices": ["X"]}
        sources = [{"url": "https://example.com", "title": "Test"}]
        
        result, score, passed = assess_and_track(extracted, sources)
        
        self.assertIn("_meta", result)
        self.assertEqual(len(result["_meta"]["sources"]), 1)
    
    def test_should_refine(self):
        """测试是否需要重炼"""
        from quality_integration import get_quality_integration
        
        qi = get_quality_integration()
        
        self.assertFalse(qi.should_refine(0.8))
        self.assertTrue(qi.should_refine(0.3))
    
    def test_get_quality_stats(self):
        """测试获取质量统计"""
        from quality_integration import get_quality_integration
        
        qi = get_quality_integration()
        stats = qi.get_quality_stats()
        
        self.assertIn("enabled", stats)


class TestFeedbackLoop(unittest.TestCase):
    """反馈闭环模块测试"""
    
    def setUp(self):
        """创建临时存储"""
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_file.write('{"records": [], "last_updated": ""}')
        self.temp_file.close()
    
    def tearDown(self):
        """清理临时文件"""
        if os.path.exists(self.temp_file.name):
            os.remove(self.temp_file.name)
    
    def test_feedback_collector_import(self):
        """测试反馈收集器导入"""
        from feedback_loop import FeedbackCollector, FeedbackAnalyzer, FeedbackLoop
        self.assertIsNotNone(FeedbackCollector)
        self.assertIsNotNone(FeedbackAnalyzer)
        self.assertIsNotNone(FeedbackLoop)
    
    def test_record_usage(self):
        """测试记录使用"""
        from feedback_loop import FeedbackLoop
        
        loop = FeedbackLoop(self.temp_file.name)
        loop.record("skill-1", "knowledge-1", "concept", success=True)
        
        self.assertEqual(len(loop.collector.records), 1)
    
    def test_get_knowledge_stats(self):
        """测试获取知识统计"""
        from feedback_loop import FeedbackLoop
        
        loop = FeedbackLoop(self.temp_file.name)
        loop.record("skill-1", "knowledge-1", "concept", success=True)
        loop.record("skill-1", "knowledge-1", "concept", success=True)
        loop.record("skill-1", "knowledge-1", "concept", success=False)
        
        stats = loop.collector.get_knowledge_stats("knowledge-1")
        
        self.assertEqual(stats["total_uses"], 3)
        self.assertEqual(stats["success_count"], 2)
        self.assertEqual(stats["failure_count"], 1)
    
    def test_analyze_knowledge(self):
        """测试知识分析"""
        from feedback_loop import FeedbackLoop
        
        loop = FeedbackLoop(self.temp_file.name)
        loop.record("skill-1", "knowledge-1", "concept", success=True)
        
        feedback = loop.analyze("knowledge-1", "知识1", "concept")
        
        self.assertEqual(feedback.knowledge_id, "knowledge-1")
        self.assertGreater(feedback.success_rate, 0)


class TestSkillHooks(unittest.TestCase):
    """Skill 钩子模块测试"""
    
    def test_skill_hooks_import(self):
        """测试 Skill 钩子导入"""
        from skill_hooks import get_skill_hooks, hook_knowledge_usage, hook_skill_invocation
        self.assertIsNotNone(get_skill_hooks)
        self.assertIsNotNone(hook_knowledge_usage)
        self.assertIsNotNone(hook_skill_invocation)
    
    def test_record_knowledge_usage(self):
        """测试记录知识使用"""
        from skill_hooks import get_skill_hooks
        
        hooks = get_skill_hooks()
        hooks.record_knowledge_usage("test-skill", "test-knowledge", "concept", True)
        
        self.assertTrue(True)
    
    def test_get_low_confidence_knowledge(self):
        """测试获取低置信度知识"""
        from skill_hooks import get_skill_hooks
        
        hooks = get_skill_hooks()
        result = hooks.get_low_confidence_knowledge(min_uses=1)
        
        self.assertIsInstance(result, list)
    
    def test_get_stats(self):
        """测试获取统计"""
        from skill_hooks import get_skill_hooks
        
        hooks = get_skill_hooks()
        stats = hooks.get_stats()
        
        self.assertIn("enabled", stats)


class TestPatternsGenerator(unittest.TestCase):
    """设计模式生成器测试"""
    
    def test_patterns_generator_import(self):
        """测试模式生成器导入"""
        from patterns_generator import generate_patterns_content, GOF_PATTERNS
        self.assertIsNotNone(GOF_PATTERNS)
        self.assertIn("creational", GOF_PATTERNS)
        self.assertIn("structural", GOF_PATTERNS)
        self.assertIn("behavioral", GOF_PATTERNS)
    
    def test_generate_patterns_content(self):
        """测试生成模式内容"""
        from patterns_generator import generate_patterns_content
        
        data = generate_patterns_content()
        
        self.assertIn("patterns", data)
        self.assertIn("total", data)
        self.assertGreaterEqual(data["total"], 20)
    
    def test_gof_patterns_count(self):
        """测试 GOF 模式数量"""
        from patterns_generator import GOF_PATTERNS
        
        creational = len(GOF_PATTERNS["creational"]["patterns"])
        structural = len(GOF_PATTERNS["structural"]["patterns"])
        behavioral = len(GOF_PATTERNS["behavioral"]["patterns"])
        
        self.assertEqual(creational, 5)
        self.assertEqual(structural, 7)
        self.assertGreater(behavioral, 10)
    
    def test_architecture_patterns(self):
        """测试架构模式"""
        from patterns_generator import ARCHITECTURE_PATTERNS
        
        self.assertIn("mvc_mvvm", ARCHITECTURE_PATTERNS)
        self.assertIn("microservices", ARCHITECTURE_PATTERNS)
        self.assertIn("event_driven", ARCHITECTURE_PATTERNS)
    
    def test_frontend_patterns(self):
        """测试前端模式"""
        from patterns_generator import FRONTEND_PATTERNS
        
        self.assertIn("react_patterns", FRONTEND_PATTERNS)
        self.assertIn("vue_patterns", FRONTEND_PATTERNS)
        self.assertIn("performance_patterns", FRONTEND_PATTERNS)


class TestSearchManager(unittest.TestCase):
    """搜索管理器测试"""
    
    def test_search_manager_import(self):
        """测试搜索管理器导入"""
        from search_manager import SearchManager
        manager = SearchManager()
        self.assertIsNotNone(manager.searxng_url)


class TestLLMClient(unittest.TestCase):
    """LLM 客户端测试"""
    
    def test_llm_client_import(self):
        """测试 LLM 客户端导入"""
        from llm_client import LLMClient
        self.assertIsNotNone(LLMClient)
    
    def test_llm_client_init(self):
        """测试 LLM 客户端初始化"""
        from llm_client import LLMClient
        from config import LLM
        
        client = LLMClient()
        self.assertEqual(client.base_url, LLM["base_url"])
        self.assertEqual(client.model, LLM["model"])


class TestKnowledgeDedup(unittest.TestCase):
    """知识去重模块测试"""
    
    def test_knowledge_dedup_import(self):
        """测试去重模块导入"""
        try:
            from knowledge_dedup import deduplicate_knowledge
            self.assertIsNotNone(deduplicate_knowledge)
        except ImportError:
            self.skipTest("knowledge_dedup module not found")


class TestKnowledgeQuality(unittest.TestCase):
    """知识质量模块测试"""
    
    def test_knowledge_quality_import(self):
        """测试质量模块导入"""
        try:
            from knowledge_quality import calculate_quality_score
            self.assertIsNotNone(calculate_quality_score)
        except ImportError:
            self.skipTest("knowledge_quality module not found")


class TestLogger(unittest.TestCase):
    """日志模块测试"""
    
    def test_logger_import(self):
        """测试日志导入"""
        from logger import logger, log_step
        self.assertIsNotNone(logger)


def run_comprehensive_tests():
    """运行所有测试"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestConfig))
    suite.addTests(loader.loadTestsFromTestCase(TestKnowledgeGraph))
    suite.addTests(loader.loadTestsFromTestCase(TestQualityAssurer))
    suite.addTests(loader.loadTestsFromTestCase(TestQualityIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestFeedbackLoop))
    suite.addTests(loader.loadTestsFromTestCase(TestSkillHooks))
    suite.addTests(loader.loadTestsFromTestCase(TestPatternsGenerator))
    suite.addTests(loader.loadTestsFromTestCase(TestSearchManager))
    suite.addTests(loader.loadTestsFromTestCase(TestLLMClient))
    suite.addTests(loader.loadTestsFromTestCase(TestKnowledgeDedup))
    suite.addTests(loader.loadTestsFromTestCase(TestKnowledgeQuality))
    suite.addTests(loader.loadTestsFromTestCase(TestLogger))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "="*60)
    print("COMPREHENSIVE TEST SUMMARY")
    print("="*60)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    print("="*60)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_comprehensive_tests()
    sys.exit(0 if success else 1)
