#!/usr/bin/env python3
"""
Cache Manager 模块测试
"""

import os
import sys
import json
import tempfile
import unittest

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))


class TestCacheManager(unittest.TestCase):
    """缓存管理器测试"""
    
    def setUp(self):
        """创建临时缓存目录"""
        self.temp_dir = tempfile.mkdtemp()
        self.original_cache_dir = None
        
        import cache_manager
        global cache_manager
        self.cache_mgr = cache_manager
        
        cache_manager.CACHE_DIR = self.temp_dir
        cache_manager.CACHE_ENABLED = True
    
    def tearDown(self):
        """清理临时目录"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_get_cache_key(self):
        """测试缓存键生成"""
        key1 = self.cache_mgr.get_cache_key("测试主题")
        key2 = self.cache_mgr.get_cache_key("测试主题")
        key3 = self.cache_mgr.get_cache_key("测试主题", "20260321")
        
        self.assertEqual(key1, key2)
        self.assertNotEqual(key1, key3)
        self.assertEqual(len(key1), 32)
    
    def test_save_and_get_cache(self):
        """测试缓存保存和获取"""
        topic = "测试主题"
        extracted = {"concepts": ["概念A", "概念B"], "practices": ["实践X"]}
        
        self.cache_mgr.save_extraction_cache(topic, extracted)
        
        cached = self.cache_mgr.get_cached_extraction(topic)
        self.assertIsNotNone(cached)
        self.assertEqual(cached["concepts"], ["概念A", "概念B"])
    
    def test_get_cached_with_date(self):
        """测试带日期的缓存获取"""
        topic = "测试主题"
        date = "20260321"
        extracted = {"concepts": ["概念C"]}
        
        self.cache_mgr.save_extraction_cache(topic, extracted, date)
        
        cached = self.cache_mgr.get_cached_extraction(topic, date)
        self.assertIsNotNone(cached)
        self.assertEqual(cached["concepts"], ["概念C"])
    
    def test_cache_disabled(self):
        """测试缓存禁用"""
        self.cache_mgr.CACHE_ENABLED = False
        
        topic = "测试主题"
        extracted = {"concepts": ["概念A"]}
        self.cache_mgr.save_extraction_cache(topic, extracted)
        
        cached = self.cache_mgr.get_cached_extraction(topic)
        self.assertIsNone(cached)
    
    def test_cache_stats(self):
        """测试缓存统计"""
        topic1 = "主题1"
        topic2 = "主题2"
        
        self.cache_mgr.save_extraction_cache(topic1, {"concepts": ["A"]})
        self.cache_mgr.save_extraction_cache(topic2, {"practices": ["B"]})
        
        stats = self.cache_mgr.get_cache_stats()
        
        self.assertEqual(stats["count"], 2)
        self.assertGreater(stats["size_bytes"], 0)


class TestCacheSafeDelete(unittest.TestCase):
    """缓存安全删除测试"""
    
    def setUp(self):
        import cache_manager
        global cache_manager
        self.cache_mgr = cache_manager
    
    def test_safe_path(self):
        """测试安全路径"""
        self.assertTrue(self.cache_mgr._is_safe_to_delete("/tmp/cache"))
        self.assertTrue(self.cache_mgr._is_safe_to_delete("/var/cache"))
    
    def test_unsafe_path(self):
        """测试不安全路径"""
        self.assertFalse(self.cache_mgr._is_safe_to_delete("/home/user"))
        self.assertFalse(self.cache_mgr._is_safe_to_delete("/workspace/reference"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
