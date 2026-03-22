#!/usr/bin/env python3
"""
Topic Manager 模块测试
"""

import os
import sys
import json
import tempfile
import unittest

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))


class TestTopicManager(unittest.TestCase):
    """主题管理器测试"""
    
    def setUp(self):
        """创建临时主题文件"""
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_file.write(json.dumps({"topics": []}))
        self.temp_file.close()
        
        import topic_manager
        global topic_manager
        self.topic_mgr = topic_manager
        topic_manager.TOPICS_FILE = self.temp_file.name
    
    def tearDown(self):
        """清理临时文件"""
        if os.path.exists(self.temp_file.name):
            os.remove(self.temp_file.name)
    
    def test_load_topics_empty(self):
        """测试加载空主题"""
        result = self.topic_mgr.load_topics()
        self.assertIn("topics", result)
        self.assertEqual(result["topics"], [])
    
    def test_save_and_load_topics(self):
        """测试保存和加载主题"""
        data = {
            "topics": [
                {"id": "topic-1", "name": "测试主题", "learned_count": 0}
            ]
        }
        
        self.topic_mgr.save_topics(data)
        result = self.topic_mgr.load_topics()
        
        self.assertEqual(len(result["topics"]), 1)
        self.assertEqual(result["topics"][0]["id"], "topic-1")
    
    def test_normalize_topic_id(self):
        """测试主题ID标准化"""
        test_cases = [
            ("product_planning", "product-planning"),
            ("Product Planning", "product-planning"),
            ("product/planning", "product-planning"),
            ("product--planning", "product-planning"),
        ]
        
        for input_id, expected in test_cases:
            result = self.topic_mgr.normalize_topic_id(input_id)
            self.assertEqual(result, expected)
    
    def test_categorize_by_topic(self):
        """测试主题分类"""
        test_cases = [
            ("产品规划", "product-planning"),
            ("product planning roadmap", "product-planning"),
            ("需求分析", "req-analysis"),
            ("UI设计原型", "ui-design"),
            ("Figma UI设计", "ui-design"),
            ("自动化测试", "testing"),
        ]
        
        for topic, expected in test_cases:
            result = self.topic_mgr.categorize_by_topic(topic)
            self.assertEqual(result, expected)
    
    def test_categorize_with_target_skill(self):
        """测试带目标技能的主题分类"""
        result = self.topic_mgr.categorize_by_topic("通用主题", target_skill="product-planner")
        self.assertEqual(result, "product-planning")


class TestShouldSkipTopic(unittest.TestCase):
    """跳过主题逻辑测试"""
    
    def setUp(self):
        import topic_manager
        global topic_manager
        self.topic_mgr = topic_manager
    
    def test_force_mode(self):
        """测试强制模式"""
        skip, reason = self.topic_mgr.should_skip_topic(
            {"topic": "test", "learned_count": 5, "quality_score": 0.8},
            force=True
        )
        self.assertFalse(skip)
    
    def test_first_time_learning(self):
        """测试首次学习"""
        skip, reason = self.topic_mgr.should_skip_topic(
            {"topic": "test", "learned_count": 0}
        )
        self.assertFalse(skip)
        self.assertEqual(reason, "first_time")
    
    def test_mastered_topic(self):
        """测试已掌握主题"""
        skip, reason = self.topic_mgr.should_skip_topic(
            {"topic": "test", "learned_count": 5, "quality_score": 0.8},
            min_quality=0.6,
            max_learn_count=3
        )
        self.assertTrue(skip)
        self.assertIn("mastered", reason)
    
    def test_improve_quality(self):
        """测试需要改进质量"""
        skip, reason = self.topic_mgr.should_skip_topic(
            {"topic": "test", "learned_count": 2, "quality_score": 0.3},
            min_quality=0.6,
            max_learn_count=3
        )
        self.assertFalse(skip)
        self.assertIn("improve", reason)
    
    def test_continue_learning(self):
        """测试继续学习"""
        skip, reason = self.topic_mgr.should_skip_topic(
            {"topic": "test", "learned_count": 1, "quality_score": 0.7},
            min_quality=0.6,
            max_learn_count=3
        )
        self.assertFalse(skip)
        self.assertIn("continue", reason)
    
    def test_skip_with_date(self):
        """测试带日期的跳过逻辑"""
        from datetime import datetime, timedelta
        
        skip, reason = self.topic_mgr.should_skip_topic(
            {
                "topic": "test",
                "learned_count": 10,
                "quality_score": 0.9,
                "last_learned": (datetime.now() - timedelta(days=100)).isoformat()
            },
            min_quality=0.6,
            max_learn_count=5,
            refresh_days=30
        )
        self.assertTrue(skip)


if __name__ == "__main__":
    unittest.main(verbosity=2)
