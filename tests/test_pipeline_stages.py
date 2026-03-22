#!/usr/bin/env python3
"""
Pipeline Stages 模块测试
"""

import os
import sys
import unittest

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))


class TestPipelineStages(unittest.TestCase):
    """流水线阶段测试"""
    
    def test_clean_search_query(self):
        """测试搜索查询清理"""
        from extraction_handler import clean_search_query
        
        test_cases = [
            ("product planning 2024", "product planning"),
            ("latest API design", "API design"),
            ("test 2020", "test"),
        ]
        
        for input_query, expected in test_cases:
            result = clean_search_query(input_query)
            self.assertEqual(result, expected)
    
    def test_generate_summary_function(self):
        """测试摘要生成函数"""
        from pipeline_stages import generate_summary
        from knowledge_graph import KnowledgeGraph
        
        graph = KnowledgeGraph()
        graph.add_category("test-cat", "测试分类")
        graph.add_topic("test-cat", {"id": "t1", "name": "主题1"})
        
        summary = generate_summary(graph)
        
        self.assertIsInstance(summary, str)
        self.assertIn("知识图谱摘要", summary)
        self.assertIn("测试分类", summary)


class TestPipelineStage(unittest.TestCase):
    """流水线阶段类测试"""
    
    def test_stage_base_class(self):
        """测试阶段基类"""
        from pipeline_stages import PipelineStage
        
        stage = PipelineStage("测试阶段")
        self.assertEqual(stage.name, "测试阶段")
    
    def test_stage_validate(self):
        """测试阶段验证"""
        from pipeline_stages import PipelineStage
        
        stage = PipelineStage("测试阶段")
        self.assertTrue(stage.validate({}))
    
    def test_stage_execute_raises(self):
        """测试阶段执行必须实现"""
        from pipeline_stages import PipelineStage
        
        stage = PipelineStage("测试阶段")
        
        with self.assertRaises(NotImplementedError):
            stage.execute({})


class TestPipeline(unittest.TestCase):
    """流水线测试"""
    
    def test_pipeline_init(self):
        """测试流水线初始化"""
        from pipeline_stages import Pipeline, PipelineStage
        
        class TestStage(PipelineStage):
            def execute(self, context):
                context["executed"] = True
                return context
        
        stages = [TestStage("阶段1"), TestStage("阶段2")]
        pipeline = Pipeline(stages)
        
        self.assertEqual(len(pipeline.stages), 2)
    
    def test_pipeline_run(self):
        """测试流水线运行"""
        from pipeline_stages import Pipeline, PipelineStage
        
        executed = []
        
        class Stage1(PipelineStage):
            def execute(self, context):
                executed.append("stage1")
                context["stage1"] = True
                return context
        
        class Stage2(PipelineStage):
            def execute(self, context):
                executed.append("stage2")
                context["stage2"] = True
                return context
        
        pipeline = Pipeline([Stage1("S1"), Stage2("S2")])
        result = pipeline.run({})
        
        self.assertTrue(result["stage1"])
        self.assertTrue(result["stage2"])
        self.assertEqual(executed, ["stage1", "stage2"])
    
    def test_pipeline_validation_failure(self):
        """测试流水线验证失败"""
        from pipeline_stages import Pipeline, PipelineStage
        
        class FailingStage(PipelineStage):
            def validate(self, context):
                return False
            
            def execute(self, context):
                context["should_not_run"] = True
                return context
        
        pipeline = Pipeline([FailingStage("Failing")])
        result = pipeline.run({"value": True})
        
        self.assertNotIn("should_not_run", result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
