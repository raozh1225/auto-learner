#!/usr/bin/env python3
"""
测试收集器 - 运行所有单元测试
"""

import os
import sys
import unittest

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_DIR = os.path.join(SKILL_DIR, "tests")

sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))


def discover_tests():
    """发现所有测试"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    test_files = [
        'test_core.py',
        'test_cache_manager.py',
        'test_topic_manager.py',
        'test_extraction_handler.py',
        'test_report_handler.py',
        'test_pipeline_stages.py',
        'test_llm_client.py',
        'test_quality_assurer.py',
    ]
    
    for test_file in test_files:
        test_path = os.path.join(TEST_DIR, test_file)
        if os.path.exists(test_path):
            suite.addTests(loader.discover(TEST_DIR, pattern=test_file))
    
    return suite


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("Auto-Learner 单元测试")
    print("=" * 60)
    
    suite = discover_tests()
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    print("测试摘要")
    print("=" * 60)
    print(f"测试数: {result.testsRun}")
    print(f"成功: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
