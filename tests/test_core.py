#!/usr/bin/env python3
"""
单元测试
"""

import os
import sys
import json
import tempfile
import unittest

# 添加 scripts 目录到路径
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))

from config import PATHS, LLM, SEARXNG
from knowledge_graph import KnowledgeGraph


class TestConfig(unittest.TestCase):
    """配置模块测试"""
    
    def test_paths_exist(self):
        """测试路径配置"""
        self.assertTrue(os.path.exists(PATHS["skill_dir"]))
        self.assertTrue(os.path.exists(PATHS["references_dir"]))
    
    def test_llm_config(self):
        """测试 LLM 配置"""
        self.assertIn("base_url", LLM)
        self.assertIn("model", LLM)
        self.assertIn("timeout", LLM)
    
    def test_searxng_config(self):
        """测试 SearXNG 配置"""
        self.assertIn("url", SEARXNG)


class TestKnowledgeGraph(unittest.TestCase):
    """知识图谱模块测试"""
    
    def setUp(self):
        """创建临时图谱"""
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_file.close()
        self.graph = KnowledgeGraph(self.temp_file.name)
    
    def tearDown(self):
        """清理临时文件"""
        if os.path.exists(self.temp_file.name):
            os.remove(self.temp_file.name)
    
    def test_add_category(self):
        """测试添加分类"""
        self.graph.add_category("test-cat", "测试分类")
        self.assertIn("test-cat", self.graph.data["categories"])
        self.assertEqual(self.graph.data["categories"]["test-cat"]["name"], "测试分类")
    
    def test_add_topic_deduplication(self):
        """测试主题去重"""
        topic = {"id": "topic-1", "name": "测试主题"}
        
        # 第一次添加
        result1 = self.graph.add_topic("test-cat", topic)
        self.assertTrue(result1)
        
        # 第二次添加（应该去重）
        result2 = self.graph.add_topic("test-cat", topic)
        self.assertFalse(result2)
    
    def test_add_templates_deduplication(self):
        """测试模板去重"""
        templates = [{"name": "模板A"}, {"name": "模板B"}]
        
        count1 = self.graph.add_templates(templates)
        self.assertEqual(count1, 2)
        
        # 再次添加相同模板
        count2 = self.graph.add_templates(templates)
        self.assertEqual(count2, 0)
    
    def test_merge_knowledge(self):
        """测试知识合并"""
        knowledge = {
            "category": "test-cat",
            "topic": {"id": "topic-1", "name": "测试主题"},
            "extracted": {
                "templates": ["模板1", "模板2"],
                "patterns": ["模式1"],
                "checklists": ["清单1"],  # 字符串格式，会被转换
                "glossary": [{"term": "术语1", "definition": "定义1"}]
            }
        }
        
        stats = self.graph.merge_knowledge(knowledge)
        
        self.assertEqual(stats["topics_added"], 1)
        self.assertEqual(stats["templates_added"], 2)
        self.assertEqual(stats["patterns_added"], 1)
        self.assertEqual(stats["checklists_added"], 1)
        self.assertEqual(stats["glossary_added"], 1)
    
    def test_get_summary(self):
        """测试摘要生成"""
        self.graph.add_category("cat1", "分类1")
        self.graph.add_topic("cat1", {"id": "t1", "name": "主题1"})
        self.graph.add_templates([{"name": "模板1"}])
        
        summary = self.graph.get_summary()
        
        self.assertEqual(summary["categories"], 1)
        self.assertEqual(summary["topics"], 1)
        self.assertEqual(summary["templates"], 1)


class TestSearchManager(unittest.TestCase):
    """搜索模块测试"""
    
    def test_search_manager_init(self):
        """测试搜索管理器初始化"""
        from search_manager import SearchManager
        manager = SearchManager()
        self.assertIsNotNone(manager.searxng_url)


class TestLLMClient(unittest.TestCase):
    """LLM 客户端测试"""
    
    def test_llm_client_init(self):
        """测试 LLM 客户端初始化"""
        from llm_client import LLMClient
        client = LLMClient()
        self.assertEqual(client.base_url, LLM["base_url"])
        self.assertEqual(client.model, LLM["model"])


def run_tests():
    """运行所有测试"""
    unittest.main(verbosity=2)


if __name__ == "__main__":
    run_tests()
