#!/usr/bin/env python3
"""
Metrics Collector - 可观测性指标收集模块 v4.2

提供系统运行指标的收集和监控:
  - 性能指标 (Latency, Throughput)
  - 质量指标 (Extraction Quality, Success Rate)
  - 业务指标 (Topics Learned, Knowledge Growth)
  - 自定义指标

使用方法:
    from metrics_collector import MetricsCollector, metrics
    
    metrics.increment("api.calls")
    metrics.gauge("queue.size", 10)
    metrics.histogram("request.duration", 0.5)
    metrics.record("knowledge.extracted", 5)

作者: Auto-Learner v4.2
"""

import os
import time
import json
import threading
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from collections import defaultdict
from contextlib import contextmanager


@dataclass
class MetricPoint:
    """指标数据点"""
    name: str
    value: float
    timestamp: str
    tags: Dict[str, str] = field(default_factory=dict)


class MetricsCollector:
    """指标收集器"""
    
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
        self._metrics: Dict[str, List[MetricPoint]] = defaultdict(list)
        self._counters: Dict[str, int] = defaultdict(int)
        self._gauges: Dict[str, float] = defaultdict(float)
        self._histograms: Dict[str, List[float]] = defaultdict(list)
        self._lock = threading.Lock()
        
        self._max_points_per_metric = 1000
        self._flush_interval = 60
        self._last_flush = time.time()
    
    def increment(self, name: str, value: int = 1, tags: Optional[Dict] = None):
        """递增计数器"""
        with self._lock:
            self._counters[name] += value
            self._metrics[name].append(MetricPoint(
                name=name,
                value=self._counters[name],
                timestamp=datetime.now().isoformat(),
                tags=tags or {}
            ))
            self._cleanup(name)
    
    def gauge(self, name: str, value: float, tags: Optional[Dict] = None):
        """设置仪表值"""
        with self._lock:
            self._gauges[name] = value
            self._metrics[name].append(MetricPoint(
                name=name,
                value=value,
                timestamp=datetime.now().isoformat(),
                tags=tags or {}
            ))
            self._cleanup(name)
    
    def histogram(self, name: str, value: float, tags: Optional[Dict] = None):
        """记录直方图值"""
        with self._lock:
            self._histograms[name].append(value)
            self._metrics[name].append(MetricPoint(
                name=name,
                value=value,
                timestamp=datetime.now().isoformat(),
                tags=tags or {}
            ))
            self._cleanup(name)
    
    def timing(self, name: str, duration: float, tags: Optional[Dict] = None):
        """记录时间"""
        self.histogram(f"{name}.duration", duration, tags)
        self.gauge(f"{name}.last", duration, tags)
    
    def record(self, name: str, value: float, tags: Optional[Dict] = None):
        """记录值"""
        with self._lock:
            self._metrics[name].append(MetricPoint(
                name=name,
                value=value,
                timestamp=datetime.now().isoformat(),
                tags=tags or {}
            ))
            self._cleanup(name)
    
    def get_counter(self, name: str) -> int:
        """获取计数器值"""
        with self._lock:
            return self._counters.get(name, 0)
    
    def get_gauge(self, name: str) -> float:
        """获取仪表值"""
        with self._lock:
            return self._gauges.get(name, 0.0)
    
    def get_histogram_stats(self, name: str) -> Dict[str, float]:
        """获取直方图统计"""
        with self._lock:
            values = self._histograms.get(name, [])
            if not values:
                return {}
            
            sorted_values = sorted(values)
            n = len(sorted_values)
            
            return {
                "count": n,
                "sum": sum(values),
                "mean": sum(values) / n,
                "min": min(values),
                "max": max(values),
                "p50": sorted_values[n // 2],
                "p95": sorted_values[int(n * 0.95)] if n > 1 else sorted_values[0],
                "p99": sorted_values[int(n * 0.99)] if n > 1 else sorted_values[0],
            }
    
    def get_all_metrics(self) -> Dict[str, Any]:
        """获取所有指标"""
        with self._lock:
            return {
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "histograms": {
                    name: self.get_histogram_stats(name) 
                    for name in self._histograms.keys()
                },
                "timestamp": datetime.now().isoformat()
            }
    
    def export_to_file(self, filepath: str):
        """导出指标到文件"""
        data = self.get_all_metrics()
        
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def reset(self):
        """重置所有指标"""
        with self._lock:
            self._counters.clear()
            self._gauges.clear()
            self._histograms.clear()
            self._metrics.clear()
    
    def _cleanup(self, name: str):
        """清理旧数据点"""
        if len(self._metrics[name]) > self._max_points_per_metric:
            self._metrics[name] = self._metrics[name][-self._max_points_per_metric:]
    
    @contextmanager
    def timer(self, name: str, tags: Optional[Dict] = None):
        """计时上下文管理器"""
        start = time.time()
        try:
            yield
        finally:
            duration = time.time() - start
            self.timing(name, duration, tags)


class MetricsMiddleware:
    """中间件 - 自动记录函数执行指标"""
    
    def __init__(self, metrics: MetricsCollector):
        self.metrics = metrics
    
    def wrap(self, func, name: Optional[str] = None):
        """包装函数"""
        func_name = name or func.__name__
        
        def wrapper(*args, **kwargs):
            with self.metrics.timer(f"function.{func_name}"):
                return func(*args, **kwargs)
        
        return wrapper


class BusinessMetrics:
    """业务指标收集器"""
    
    def __init__(self, metrics: MetricsCollector):
        self.metrics = metrics
    
    def record_extraction(self, topic: str, concepts: int, practices: int, 
                          quality_score: float, from_cache: bool = False):
        """记录知识提取"""
        tags = {"topic": topic, "from_cache": str(from_cache)}
        
        self.metrics.increment("knowledge.extraction.total")
        self.metrics.record("knowledge.extraction.concepts", concepts, tags)
        self.metrics.record("knowledge.extraction.practices", practices, tags)
        self.metrics.gauge("knowledge.extraction.quality", quality_score, tags)
    
    def record_search(self, topic: str, results_count: int, duration: float):
        """记录搜索"""
        tags = {"topic": topic}
        
        self.metrics.increment("search.total")
        self.metrics.record("search.results", results_count, tags)
        self.metrics.timing("search.duration", duration, tags)
    
    def record_llm_call(self, operation: str, success: bool, duration: float):
        """记录 LLM 调用"""
        tags = {"operation": operation, "success": str(success)}
        
        self.metrics.increment("llm.calls.total")
        if not success:
            self.metrics.increment("llm.calls.errors")
        self.metrics.timing("llm.calls.duration", duration, tags)
    
    def record_topic_learning(self, topic: str, category: str, 
                              is_new: bool = False, quality_score: float = 0):
        """记录主题学习"""
        tags = {"topic": topic, "category": category, "is_new": str(is_new)}
        
        self.metrics.increment("learning.topics.total")
        if is_new:
            self.metrics.increment("learning.topics.new")
        self.metrics.gauge("learning.quality.current", quality_score, tags)
    
    def record_feedback(self, knowledge_id: str, success: bool, rating: int):
        """记录反馈"""
        tags = {"knowledge_id": knowledge_id, "success": str(success)}
        
        self.metrics.increment("feedback.total")
        if success:
            self.metrics.increment("feedback.success")
        else:
            self.metrics.increment("feedback.failure")
        self.metrics.record("feedback.rating", rating, tags)


metrics = MetricsCollector()
business_metrics = BusinessMetrics(metrics)


def get_metrics_collector() -> MetricsCollector:
    """获取指标收集器单例"""
    return metrics


def get_business_metrics() -> BusinessMetrics:
    """获取业务指标收集器"""
    return business_metrics


if __name__ == "__main__":
    print("=" * 60)
    print("Metrics Collector Test")
    print("=" * 60)
    
    m = MetricsCollector()
    
    m.increment("test.counter", 1)
    m.increment("test.counter", 1)
    m.gauge("test.gauge", 42.5)
    m.histogram("test.histogram", 0.5)
    m.histogram("test.histogram", 0.8)
    m.histogram("test.histogram", 0.2)
    
    with m.timer("test.operation"):
        time.sleep(0.1)
    
    print("\nCounters:", m.get_all_metrics()["counters"])
    print("Gauges:", m.get_all_metrics()["gauges"])
    print("Histogram stats:", m.get_histogram_stats("test.histogram"))
    
    m.export_to_file("metrics_export.json")
    print("\n[OK] Metrics exported to metrics_export.json")
    
    print("=" * 60)
    print("Metrics Collector loaded successfully")
    print("=" * 60)
