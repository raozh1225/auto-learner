#!/usr/bin/env python3
"""
Extraction Handler 模块测试
"""

import os
import sys
import json
import unittest

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))


class TestExtractionHandler(unittest.TestCase):
    """提取处理器测试"""
    
    def test_normalize_keys(self):
        """测试键名标准化"""
        from extraction_handler import _normalize_keys
        
        test_cases = [
            (
                {"core_concepts": ["A"], "best_practices": ["B"]},
                {"concepts": ["A"], "practices": ["B"]}
            ),
            (
                {"concepts": ["A"], "unknown_field": ["X"]},
                {"concepts": ["A"], "practices": [], "templates": [], "checklists": [], "patterns": [], "unknown_field": ["X"]}
            ),
        ]
        
        for input_data, expected in test_cases:
            result = _normalize_keys(input_data)
            for key in ["concepts", "practices", "templates", "checklists", "patterns"]:
                self.assertIn(key, result)
    
    def test_validate_extracted(self):
        """测试提取数据验证"""
        from extraction_handler import _validate_extracted
        
        self.assertTrue(_validate_extracted({"concepts": ["A"]}))
        self.assertTrue(_validate_extracted({"practices": ["A"]}))
        self.assertTrue(_validate_extracted({"templates": ["A"]}))
        self.assertFalse(_validate_extracted({}))
        self.assertFalse(_validate_extracted(None))
        self.assertFalse(_validate_extracted("not a dict"))
    
    def test_calculate_quality_score(self):
        """测试质量分数计算"""
        from extraction_handler import calculate_quality_score
        
        empty_score = calculate_quality_score({})
        self.assertEqual(empty_score, 0.0)
        
        # 结构化数据应该有更高的分数
        structured_score = calculate_quality_score({
            "concepts": [
                {"name": "OKR", "level": "strategic", "definition": "目标关键结果"},
                {"name": "Roadmap", "level": "tactical"},
                {"name": "用户故事", "level": "operational"},
                {"name": "PRD", "examples": ["文档模板"]},
                {"name": "KANO"},
            ],
            "practices": [
                {"name": "制定OKR", "description": "设定目标和关键结果", "steps": ["设定目标", "设定KR"]},
                {"name": "编写PRD", "steps": ["需求调研", "编写文档"], "tools": ["Figma"]},
                {"name": "用户访谈", "pitfalls": ["避免引导性提问"]},
            ],
            "templates": ["OKR模板"],
            "patterns": ["敏捷开发"],
            "checklists": ["需求检查清单"]
        })
        self.assertGreater(structured_score, 0.5, f"结构化数据分数应>0.5，实际: {structured_score}")
        
        # 简单字符串数组，分数较低但不为0
        simple_score = calculate_quality_score({
            "concepts": ["OKR", "Roadmap", "PRD"],
            "practices": ["设定目标", "编写文档"]
        })
        self.assertGreater(simple_score, 0.0, f"简单数据分数应>0，实际: {simple_score}")
        self.assertLess(simple_score, 0.5, f"简单数据分数应<0.5，实际: {simple_score}")
        
        low_score = calculate_quality_score({
            "concepts": ["A"]
        })
        self.assertLess(low_score, 0.3)
    
    def test_clean_search_query(self):
        """测试搜索查询清理"""
        from extraction_handler import clean_search_query
        
        test_cases = [
            ("product planning 2024", "product planning"),
            ("latest API design", "API design"),
            ("2025 best practices", "best practices"),
            ("current new technology", "technology"),
        ]
        
        for input_query, expected in test_cases:
            result = clean_search_query(input_query)
            self.assertNotIn("202", result)
            self.assertNotIn("latest", result.lower())
            self.assertNotIn("newest", result.lower())


class TestQualityScore(unittest.TestCase):
    """质量分数测试"""
    
    def test_score_bounds(self):
        """测试分数边界"""
        from extraction_handler import calculate_quality_score
        
        score = calculate_quality_score({
            "concepts": ["A"] * 20,
            "practices": ["B"] * 20,
            "templates": ["C"],
            "patterns": ["D"],
            "checklists": ["E"]
        })
        
        self.assertLessEqual(score, 1.0)
        self.assertGreaterEqual(score, 0.0)
    
    def test_empty_input(self):
        """测试空输入"""
        from extraction_handler import calculate_quality_score
        
        self.assertEqual(calculate_quality_score(None), 0.0)
        self.assertEqual(calculate_quality_score({}), 0.0)


class TestExtractionResult(unittest.TestCase):
    """提取结果测试"""
    
    def test_create_extraction_result_success(self):
        """测试创建成功结果"""
        from extraction_handler import create_extraction_result
        
        result = create_extraction_result(
            success=True,
            extracted={"concepts": ["A"], "practices": ["B"]},
            quality_score=0.8,
            sources_count=5,
            topic="测试主题"
        )
        
        self.assertTrue(result["success"])
        self.assertEqual(result["quality_score"], 0.8)
        self.assertEqual(result["sources_count"], 5)
        self.assertEqual(result["topic"], "测试主题")
        self.assertEqual(result["status"], "success")
        self.assertFalse(result["from_cache"])
    
    def test_create_extraction_result_failure(self):
        """测试创建失败结果"""
        from extraction_handler import create_extraction_result
        
        result = create_extraction_result(
            success=False,
            error="No results",
            quality_score=0.0,
            topic="测试主题"
        )
        
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "No results")
        self.assertEqual(result["status"], "error")
    
    def test_create_extraction_result_skipped(self):
        """测试创建跳过结果"""
        from extraction_handler import create_extraction_result
        
        result = create_extraction_result(
            success=False,
            error="skip reason",
            topic="测试主题"
        )
        
        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "skipped")
    
    def test_create_extraction_result_defaults(self):
        """测试默认值"""
        from extraction_handler import create_extraction_result
        
        result = create_extraction_result(success=True)
        
        self.assertEqual(result["quality_score"], 0.0)
        self.assertEqual(result["sources_count"], 0)
        self.assertEqual(result["error"], "")
        self.assertFalse(result["from_cache"])


class TestNormalizeExtracted(unittest.TestCase):
    """标准化提取测试"""
    
    def test_normalize_extracted_for_graph(self):
        """测试图谱标准化"""
        from extraction_handler import normalize_extracted_for_graph
        
        extracted = {
            "concepts": [
                {"name": "OKR", "level": "strategic"},
                "简单概念"
            ],
            "practices": [
                {"name": "制定计划", "steps": ["第一步"]},
                "简单实践"
            ],
            "templates": [{"name": "模板1"}],
            "checklists": [{"item": "检查项1"}],
            "patterns": [{"name": "模式1"}]
        }
        
        result = normalize_extracted_for_graph(extracted)
        
        self.assertIn("concepts", result)
        self.assertIn("practices", result)
        self.assertIn("_structured_concepts", result)
        self.assertIn("_structured_practices", result)
        self.assertIsInstance(result["concepts"], list)
        self.assertIsInstance(result["practices"], list)
    
    def test_normalize_empty_extracted(self):
        """测试空数据标准化"""
        from extraction_handler import normalize_extracted_for_graph
        
        result = normalize_extracted_for_graph({})
        
        self.assertEqual(result["concepts"], [])
        self.assertEqual(result["practices"], [])
        self.assertEqual(result["templates"], [])
    
    def test_normalize_preserves_names(self):
        """测试保留名称"""
        from extraction_handler import normalize_extracted_for_graph
        
        extracted = {
            "concepts": [{"name": "测试概念"}],
            "practices": [{"name": "测试实践"}]
        }
        
        result = normalize_extracted_for_graph(extracted)
        
        self.assertIn("测试概念", result["concepts"])
        self.assertIn("测试实践", result["practices"])


class TestGraphWriteBuffer(unittest.TestCase):
    """写入缓冲测试"""
    
    def test_buffer_init(self):
        """测试缓冲初始化"""
        from extraction_handler import GraphWriteBuffer
        from unittest.mock import MagicMock
        
        mock_graph = MagicMock()
        buffer = GraphWriteBuffer(mock_graph, batch_size=5)
        
        self.assertEqual(buffer.batch_size, 5)
        self.assertEqual(buffer.pending, 0)
    
    def test_buffer_add(self):
        """测试添加知识"""
        from extraction_handler import GraphWriteBuffer
        from unittest.mock import MagicMock
        
        mock_graph = MagicMock()
        buffer = GraphWriteBuffer(mock_graph, batch_size=10)
        
        buffer.add({"concepts": ["A"]})
        self.assertEqual(buffer.pending, 1)
        
        buffer.add({"concepts": ["B"]})
        self.assertEqual(buffer.pending, 2)
    
    def test_buffer_flush(self):
        """测试刷新缓冲"""
        from extraction_handler import GraphWriteBuffer
        from unittest.mock import MagicMock
        
        mock_graph = MagicMock()
        buffer = GraphWriteBuffer(mock_graph, batch_size=10)
        
        buffer.add({"concepts": ["A"]})
        buffer.add({"concepts": ["B"]})
        
        count = buffer.flush()
        
        self.assertEqual(count, 2)
        self.assertEqual(buffer.pending, 0)
        self.assertEqual(mock_graph.merge_knowledge.call_count, 2)


class TestQualityEngine(unittest.TestCase):
    """质量引擎测试"""
    
    def test_quality_engine_evaluate(self):
        """测试质量评估"""
        from quality_engine import QualityEngine
        
        engine = QualityEngine()
        
        result = engine.evaluate({
            "concepts": [{"name": "A"}, {"name": "B"}, {"name": "C"}, {"name": "D"}, {"name": "E"}],
            "practices": [{"name": "X"}, {"name": "Y"}, {"name": "Z"}]
        })
        
        self.assertIsInstance(result.passed, bool)
        self.assertIsInstance(result.score, float)
        self.assertIsInstance(result.issues, list)
    
    def test_quality_engine_pollution_detection(self):
        """测试污染检测"""
        from quality_engine import QualityEngine
        
        engine = QualityEngine()
        
        result = engine.evaluate({
            "concepts": [{"name": "无"}, {"name": "暂无"}],
            "practices": []
        })
        
        self.assertTrue(len(result.issues) > 0)
    
    def test_quality_engine_get_level(self):
        """测试质量等级"""
        from quality_engine import get_quality_engine
        
        engine = get_quality_engine()
        
        self.assertEqual(engine.get_quality_level(0.9), "excellent")
        self.assertEqual(engine.get_quality_level(0.7), "good")
        self.assertEqual(engine.get_quality_level(0.5), "acceptable")
        self.assertEqual(engine.get_quality_level(0.3), "poor")


if __name__ == "__main__":
    unittest.main(verbosity=2)
