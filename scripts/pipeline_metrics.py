#!/usr/bin/env python3
"""
Pipeline Metrics - Pipeline 性能监控模块
集成到自动学习流程的性能指标收集
"""

import time
import threading
from typing import Dict, Optional, Any
from datetime import datetime
from contextlib import contextmanager

from metrics_collector import get_metrics_collector, MetricsCollector


class PipelineMetrics:
    """Pipeline 性能监控器"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._initialized = True
        self.metrics = get_metrics_collector()
        self._start_times: Dict[str, float] = {}
        self._step_times: Dict[str, list] = {}
    
    def record_search(self, topic: str, results_count: int, duration: float):
        """记录搜索性能"""
        self.metrics.increment("pipeline.search.total")
        self.metrics.histogram("pipeline.search.duration", duration)
        self.metrics.histogram("pipeline.search.results", results_count)
    
    def record_extraction(self, topic: str, success: bool, duration: float, quality_score: float = 0):
        """记录提取性能"""
        self.metrics.increment("pipeline.extraction.total")
        
        if success:
            self.metrics.increment("pipeline.extraction.success")
            self.metrics.histogram("pipeline.extraction.quality", quality_score)
        else:
            self.metrics.increment("pipeline.extraction.failure")
        
        self.metrics.histogram("pipeline.extraction.duration", duration)
    
    def record_llm_call(self, success: bool, duration: float, tokens: int = 0):
        """记录 LLM 调用性能"""
        self.metrics.increment("pipeline.llm.total")
        
        if success:
            self.metrics.increment("pipeline.llm.success")
        else:
            self.metrics.increment("pipeline.llm.failure")
        
        self.metrics.histogram("pipeline.llm.duration", duration)
        if tokens > 0:
            self.metrics.histogram("pipeline.llm.tokens", tokens)
    
    def record_cache_hit(self, hit: bool):
        """记录缓存命中"""
        if hit:
            self.metrics.increment("pipeline.cache.hit")
        else:
            self.metrics.increment("pipeline.cache.miss")
    
    def record_graph_operation(self, operation: str, duration: float, success: bool):
        """记录图谱操作"""
        self.metrics.increment(f"pipeline.graph.{operation}")
        self.metrics.histogram(f"pipeline.graph.{operation}.duration", duration)
        
        if success:
            self.metrics.increment(f"pipeline.graph.{operation}.success")
        else:
            self.metrics.increment(f"pipeline.graph.{operation}.failure")
    
    def record_skill_generation(self, category: str, duration: float, success: bool):
        """记录 Skill 生成"""
        self.metrics.increment("pipeline.skill.total")
        
        if success:
            self.metrics.increment("pipeline.skill.success")
        else:
            self.metrics.increment("pipeline.skill.failure")
        
        self.metrics.histogram("pipeline.skill.duration", duration)
    
    def start_step(self, step_name: str):
        """开始一个步骤计时"""
        self._start_times[step_name] = time.time()
    
    def end_step(self, step_name: str, item_count: int = 0):
        """结束一个步骤计时"""
        if step_name in self._start_times:
            duration = time.time() - self._start_times[step_name]
            
            if step_name not in self._step_times:
                self._step_times[step_name] = []
            self._step_times[step_name].append(duration)
            
            self.metrics.histogram(f"pipeline.step.{step_name}.duration", duration)
            if item_count > 0:
                self.metrics.gauge(f"pipeline.step.{step_name}.items", item_count)
            
            del self._start_times[step_name]
            return duration
        return 0
    
    @contextmanager
    def measure_step(self, step_name: str, item_count: int = 0):
        """上下文管理器用于测量步骤"""
        self.start_step(step_name)
        try:
            yield
        finally:
            self.end_step(step_name, item_count)
    
    def get_step_summary(self) -> Dict[str, Any]:
        """获取步骤性能摘要"""
        summary = {}
        
        for step_name, times in self._step_times.items():
            if times:
                summary[step_name] = {
                    "count": len(times),
                    "total": sum(times),
                    "avg": sum(times) / len(times),
                    "min": min(times),
                    "max": max(times)
                }
        
        return summary
    
    def get_pipeline_stats(self) -> Dict[str, Any]:
        """获取 Pipeline 统计信息"""
        all_metrics = self.metrics.get_all_metrics()
        
        stats = {
            "timestamp": datetime.now().isoformat(),
            "search": {
                "total": all_metrics["counters"].get("pipeline.search.total", 0),
                "avg_duration": self._get_avg_histogram("pipeline.search.duration"),
                "avg_results": self._get_avg_histogram("pipeline.search.results")
            },
            "extraction": {
                "total": all_metrics["counters"].get("pipeline.extraction.total", 0),
                "success": all_metrics["counters"].get("pipeline.extraction.success", 0),
                "avg_duration": self._get_avg_histogram("pipeline.extraction.duration"),
                "avg_quality": self._get_avg_histogram("pipeline.extraction.quality")
            },
            "llm": {
                "total": all_metrics["counters"].get("pipeline.llm.total", 0),
                "success": all_metrics["counters"].get("pipeline.llm.success", 0),
                "avg_duration": self._get_avg_histogram("pipeline.llm.duration")
            },
            "cache": {
                "hits": all_metrics["counters"].get("pipeline.cache.hit", 0),
                "misses": all_metrics["counters"].get("pipeline.cache.miss", 0),
                "hit_rate": self._calculate_hit_rate()
            },
            "steps": self.get_step_summary()
        }
        
        return stats
    
    def _get_avg_histogram(self, name: str) -> float:
        """获取直方图平均值"""
        histogram = self.metrics.get_histogram_stats(name)
        if histogram and histogram.get("count", 0) > 0:
            return histogram["mean"]
        return 0.0
    
    def _calculate_hit_rate(self) -> float:
        """计算缓存命中率"""
        hits = self.metrics.get_counter("pipeline.cache.hit")
        misses = self.metrics.get_counter("pipeline.cache.miss")
        total = hits + misses
        
        if total > 0:
            return hits / total
        return 0.0
    
    def print_summary(self):
        """打印性能摘要"""
        stats = self.get_pipeline_stats()
        
        print("\n" + "=" * 60)
        print("Pipeline 性能统计")
        print("=" * 60)
        
        print(f"\n📊 搜索:")
        print(f"   总次数: {stats['search']['total']}")
        print(f"   平均耗时: {stats['search']['avg_duration']:.2f}s")
        print(f"   平均结果数: {stats['search']['avg_results']:.1f}")
        
        print(f"\n📝 提取:")
        total = stats['extraction']['total']
        success = stats['extraction']['success']
        success_rate = (success / total * 100) if total > 0 else 0
        print(f"   总次数: {total}")
        print(f"   成功: {success} ({success_rate:.1f}%)")
        print(f"   平均耗时: {stats['extraction']['avg_duration']:.2f}s")
        print(f"   平均质量: {stats['extraction']['avg_quality']:.2f}")
        
        print(f"\n🤖 LLM:")
        llm_total = stats['llm']['total']
        llm_success = stats['llm']['success']
        llm_rate = (llm_success / llm_total * 100) if llm_total > 0 else 0
        print(f"   总调用: {llm_total}")
        print(f"   成功率: {llm_rate:.1f}%")
        print(f"   平均耗时: {stats['llm']['avg_duration']:.2f}s")
        
        print(f"\n💾 缓存:")
        print(f"   命中: {stats['cache']['hits']}")
        print(f"   未命中: {stats['cache']['misses']}")
        print(f"   命中率: {stats['cache']['hit_rate']:.1%}")
        
        if stats['steps']:
            print(f"\n⏱️ 步骤耗时:")
            for step, data in stats['steps'].items():
                print(f"   {step}: {data['avg']:.2f}s (共{data['count']}次)")
        
        print("\n" + "=" * 60)


pipeline_metrics = PipelineMetrics()


def get_pipeline_metrics() -> PipelineMetrics:
    """获取 Pipeline 性能监控器"""
    return pipeline_metrics


if __name__ == "__main__":
    pm = PipelineMetrics()
    
    pm.record_search("产品规划", 15, 2.5)
    pm.record_search("需求分析", 20, 3.1)
    
    pm.record_extraction("产品规划", True, 5.2, 0.85)
    pm.record_extraction("需求分析", True, 4.8, 0.78)
    pm.record_extraction("测试主题", False, 3.0, 0)
    
    pm.record_llm_call(True, 1.5, 500)
    pm.record_llm_call(True, 1.8, 600)
    
    pm.record_cache_hit(True)
    pm.record_cache_hit(True)
    pm.record_cache_hit(False)
    
    pm.print_summary()
