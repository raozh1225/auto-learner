#!/usr/bin/env python3
"""
Report Handler 模块测试
"""

import os
import sys
import json
import tempfile
import unittest

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))


class TestReportHandler(unittest.TestCase):
    """报告处理器测试"""
    
    def setUp(self):
        """创建临时目录"""
        self.temp_dir = tempfile.mkdtemp()
        
        self.daily_dir = os.path.join(self.temp_dir, "daily_20260321")
        os.makedirs(self.daily_dir)
    
    def tearDown(self):
        """清理临时目录"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_clean_empty_reports_no_delete(self):
        """测试清理空报告（不删除）"""
        import report_handler
        
        empty_report = os.path.join(self.daily_dir, "empty.json")
        with open(empty_report, 'w') as f:
            json.dump({"topic": "test", "results": []}, f)
        
        count = report_handler.clean_empty_reports(self.temp_dir, auto_delete=False)
        self.assertEqual(count, 1)
        self.assertTrue(os.path.exists(empty_report))
    
    def test_clean_empty_reports_with_delete(self):
        """测试清理空报告（删除）"""
        import report_handler
        
        empty_report = os.path.join(self.daily_dir, "empty.json")
        with open(empty_report, 'w') as f:
            json.dump({"topic": "test", "results": []}, f)
        
        count = report_handler.clean_empty_reports(self.temp_dir, auto_delete=True)
        self.assertEqual(count, 1)
        self.assertFalse(os.path.exists(empty_report))
    
    def test_clean_reports_with_min_results(self):
        """测试清理低结果报告"""
        import report_handler
        
        low_report = os.path.join(self.daily_dir, "low.json")
        with open(low_report, 'w') as f:
            json.dump({"topic": "test", "results": [{"a": 1}, {"b": 2}]}, f)
        
        count = report_handler.clean_empty_reports(self.temp_dir, auto_delete=True, min_results=5)
        self.assertEqual(count, 1)
    
    def test_deduplicate_reports(self):
        """测试报告去重"""
        import report_handler
        
        reports = [
            {"file": "f1.json", "topic": "主题A", "results": [1, 2, 3]},
            {"file": "f2.json", "topic": "主题A", "results": [1, 2, 3, 4, 5]},
            {"file": "f3.json", "topic": "主题B", "results": [1, 2]},
        ]
        
        result = report_handler.deduplicate_reports(reports)
        
        self.assertEqual(len(result), 2)
        topics = [r["topic"] for r in result]
        self.assertIn("主题A", topics)
        self.assertIn("主题B", topics)
        
        topic_a = [r for r in result if r["topic"] == "主题A"][0]
        self.assertEqual(topic_a["file"], "f2.json")
    
    def test_get_report_summary(self):
        """测试获取报告摘要"""
        import report_handler
        
        report_file = os.path.join(self.daily_dir, "test.json")
        with open(report_file, 'w') as f:
            json.dump({
                "topic": "测试主题",
                "results": [{"url": "a.com"}, {"url": "b.com"}, {"url": "c.com"}, 
                           {"url": "d.com"}, {"url": "e.com"}, {"url": "f.com"},
                           {"url": "g.com"}, {"url": "h.com"}, {"url": "i.com"}, {"url": "j.com"}],
                "keywords": ["kw1"],
                "searched_at": "2026-03-21"
            }, f)
        
        summary = report_handler.get_report_summary(report_file)
        
        self.assertEqual(summary["topic"], "测试主题")
        self.assertEqual(summary["results_count"], 10)
        self.assertEqual(summary["keywords"], ["kw1"])
    
    def test_get_report_summary_invalid(self):
        """测试获取无效报告摘要"""
        import report_handler
        
        summary = report_handler.get_report_summary("/nonexistent/file.json")
        
        self.assertFalse(summary["valid"])
        self.assertIn("error", summary)


class TestPrepareReportsData(unittest.TestCase):
    """准备报告数据测试"""
    
    def setUp(self):
        """创建临时目录"""
        self.temp_dir = tempfile.mkdtemp()
        self.daily_dir = os.path.join(self.temp_dir, "daily_20260321")
        os.makedirs(self.daily_dir)
    
    def tearDown(self):
        """清理临时目录"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_prepare_reports_with_valid_results(self):
        """测试准备有效报告"""
        import report_handler
        
        report_file = os.path.join(self.daily_dir, "valid.json")
        with open(report_file, 'w') as f:
            json.dump({
                "topic": "测试主题",
                "results": [{"url": "a.com"}] * 15,
                "keywords": ["kw"]
            }, f)
        
        reports, topics = report_handler.prepare_reports_data(
            output_dir=self.temp_dir,
            min_results=10
        )
        
        self.assertEqual(len(reports), 1)
        self.assertEqual(reports[0]["topic"], "测试主题")
    
    def test_prepare_reports_with_invalid_results(self):
        """测试准备无效报告"""
        import report_handler
        
        report_file = os.path.join(self.daily_dir, "invalid.json")
        with open(report_file, 'w') as f:
            json.dump({
                "topic": "测试主题",
                "results": [{"url": "a.com"}],
                "keywords": ["kw"]
            }, f)
        
        reports, topics = report_handler.prepare_reports_data(
            output_dir=self.temp_dir,
            min_results=10
        )
        
        self.assertEqual(len(reports), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
