#!/usr/bin/env python3
"""
API Server - REST API 接口模块 v4.2

提供知识图谱的 REST API 接口:
  - 知识查询 API
  - 主题管理 API
  - 技能生成 API
  - 状态监控 API

依赖:
  - flask (可选，未安装时提供纯函数接口)

使用方法:
    python api_server.py  # 启动 API 服务
    或
    from api_server import query_knowledge, search_topics

作者: Auto-Learner v4.2
"""

import os
import sys
import json
import time
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict
from collections import defaultdict

APIMetrics = {
    "total_requests": 0,
    "success_requests": 0,
    "error_requests": 0,
    "endpoint_calls": defaultdict(int),
    "endpoint_latency": defaultdict(list),
    "errors_by_code": defaultdict(int),
    "start_time": time.time()
}


@dataclass
class APIResponse:
    """API 响应"""
    success: bool
    data: Any = None
    error: str = ""
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict:
        return asdict(self)


class KnowledgeAPI:
    """知识图谱 API"""
    
    def __init__(self, graph_path: Optional[str] = None):
        self.graph_path = graph_path
        self._graph_cache = None
        self._cache_time = None
        self._last_mtime = 0
    
    def _load_graph(self) -> Dict:
        """加载知识图谱（带缓存和失效检测）"""
        import time
        from config import PATHS
        
        graph_path = self.graph_path or PATHS.get("graph_file", "references/knowledge_graph.json")
        
        try:
            current_mtime = os.path.getmtime(graph_path)
        except OSError:
            current_mtime = 0
        
        if self._graph_cache and self._cache_time:
            if current_mtime == self._last_mtime and time.time() - self._cache_time < 60:
                return self._graph_cache
        
        with open(graph_path, 'r', encoding='utf-8') as f:
            self._graph_cache = json.load(f)
            self._cache_time = time.time()
            self._last_mtime = current_mtime
            return self._graph_cache
    
    def invalidate_cache(self) -> None:
        """手动失效缓存"""
        self._graph_cache = None
        self._cache_time = None
        self._last_mtime = 0
    
    def query_knowledge(self, topic: str, category: Optional[str] = None) -> APIResponse:
        """
        查询知识
        
        Args:
            topic: 主题名称
            category: 可选的分类过滤
        
        Returns:
            APIResponse: 包含知识的响应
        """
        try:
            graph = self._load_graph()
            
            results = []
            categories = graph.get("categories", {})
            
            for cat_id, cat_data in categories.items():
                if category and cat_id != category:
                    continue
                
                for t in cat_data.get("topics", []):
                    if topic.lower() in t.get("name", "").lower():
                        results.append({
                            "category": cat_id,
                            "category_name": cat_data.get("name", ""),
                            "topic_id": t.get("id", ""),
                            "topic_name": t.get("name", ""),
                            "concepts": t.get("concepts", []),
                            "practices": t.get("practices", []),
                            "templates": t.get("templates", []),
                            "patterns": t.get("patterns", [])
                        })
            
            return APIResponse(success=True, data=results)
        
        except Exception as e:
            return APIResponse(success=False, error=str(e))
    
    def search_topics(self, query: str, category: Optional[str] = None, 
                     limit: int = 10) -> APIResponse:
        """
        搜索主题
        
        Args:
            query: 搜索关键词
            category: 可选的分类过滤
            limit: 返回数量限制
        
        Returns:
            APIResponse: 包含匹配主题的响应
        """
        try:
            graph = self._load_graph()
            query_lower = query.lower()
            
            results = []
            categories = graph.get("categories", {})
            
            for cat_id, cat_data in categories.items():
                if category and cat_id != category:
                    continue
                
                for t in cat_data.get("topics", []):
                    name = t.get("name", "").lower()
                    concepts = [c.lower() for c in t.get("concepts", [])]
                    
                    if query_lower in name or any(query_lower in c for c in concepts):
                        results.append({
                            "category": cat_id,
                            "topic_id": t.get("id", ""),
                            "topic_name": t.get("name", ""),
                            "matched_on": "name" if query_lower in name else "concept"
                        })
                        
                        if len(results) >= limit:
                            break
                
                if len(results) >= limit:
                    break
            
            return APIResponse(success=True, data=results)
        
        except Exception as e:
            return APIResponse(success=False, error=str(e))
    
    def get_categories(self) -> APIResponse:
        """获取所有分类"""
        try:
            graph = self._load_graph()
            
            categories = []
            for cat_id, cat_data in graph.get("categories", {}).items():
                topic_count = len(cat_data.get("topics", []))
                categories.append({
                    "id": cat_id,
                    "name": cat_data.get("name", ""),
                    "topic_count": topic_count
                })
            
            return APIResponse(success=True, data=categories)
        
        except Exception as e:
            return APIResponse(success=False, error=str(e))
    
    def get_summary(self) -> APIResponse:
        """获取知识图谱摘要"""
        try:
            graph = self._load_graph()
            
            total_topics = 0
            total_concepts = 0
            total_practices = 0
            
            for cat_data in graph.get("categories", {}).values():
                topics = cat_data.get("topics", [])
                total_topics += len(topics)
                for t in topics:
                    total_concepts += len(t.get("concepts", []))
                    total_practices += len(t.get("practices", []))
            
            return APIResponse(success=True, data={
                "categories": len(graph.get("categories", {})),
                "topics": total_topics,
                "concepts": total_concepts,
                "practices": total_practices,
                "updated_at": graph.get("last_updated", "")
            })
        
        except Exception as e:
            return APIResponse(success=False, error=str(e))
    
    def record_feedback(self, knowledge_id: str, success: bool, 
                       rating: Optional[int] = None) -> APIResponse:
        """
        记录知识使用反馈
        
        Args:
            knowledge_id: 知识 ID
            success: 使用是否成功
            rating: 可选的评分 (1-5)
        
        Returns:
            APIResponse: 记录结果
        """
        try:
            from skill_hooks import get_skill_hooks
            
            hooks = get_skill_hooks()
            hooks.record_knowledge_usage(
                skill_id="api",
                knowledge_id=knowledge_id,
                knowledge_type="concept",
                success=success,
                user_rating=rating
            )
            
            return APIResponse(success=True, data={"recorded": True})
        
        except Exception as e:
            return APIResponse(success=False, error=str(e))
    
    def get_statistics(self) -> APIResponse:
        """获取统计信息"""
        try:
            from quality_integration import get_quality_integration
            from skill_hooks import get_skill_hooks
            
            qi = get_quality_integration()
            hooks = get_skill_hooks()
            
            return APIResponse(success=True, data={
                "quality": qi.get_quality_stats(),
                "feedback": hooks.get_stats()
            })
        
        except Exception as e:
            return APIResponse(success=False, error=str(e))


def create_api_server() -> Any:
    """
    创建 Flask API 服务器（如果 Flask 可用）
    
    Returns:
        Flask app 或 None
    """
    try:
        from flask import Flask, jsonify, request, abort, g
        from functools import wraps
        
        app = Flask(__name__)
        api = KnowledgeAPI()
        
        API_KEY = os.environ.get('API_KEY', '')
        AUTH_ENABLED = bool(API_KEY)
        
        def validate_query_param(value: str, param_name: str = '', max_length: int = 200, required: bool = False) -> str:
            if not value or not value.strip():
                if required:
                    abort(400)
                return ""
            value = value.strip()
            if len(value) > max_length:
                abort(400)
            if re.search(r'[<>"\';\\&|$`]', value):
                abort(400)
            return value

        def validate_limit_param(value, default: int = 10, max_val: int = 100) -> int:
            try:
                limit = int(value) if value else default
                return max(1, min(limit, max_val))
            except (ValueError, TypeError):
                return default

        def require_api_key(f):
            """API Key 认证装饰器"""
            @wraps(f)
            def decorated(*args, **kwargs):
                if not AUTH_ENABLED:
                    return f(*args, **kwargs)
                provided_key = request.headers.get('X-API-Key', '')
                if not provided_key or provided_key != API_KEY:
                    abort(401)
                return f(*args, **kwargs)
            return decorated
        
        @app.before_request
        def before_request():
            g.request_start_time = time.time()
        
        @app.after_request
        def after_request(response):
            if hasattr(g, 'request_start_time'):
                duration = time.time() - g.request_start_time
                endpoint = request.endpoint or 'unknown'
                APIMetrics["total_requests"] += 1
                APIMetrics["endpoint_calls"][endpoint] += 1
                APIMetrics["endpoint_latency"][endpoint].append(duration)
                
                if 200 <= response.status_code < 400:
                    APIMetrics["success_requests"] += 1
                else:
                    APIMetrics["error_requests"] += 1
                    APIMetrics["errors_by_code"][response.status_code] += 1
            return response
        
        @app.route('/api/health')
        def health():
            return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()})
        
        @app.route('/api/summary')
        @require_api_key
        def summary():
            return jsonify(api.get_summary().to_dict())
        
        @app.route('/api/categories')
        @require_api_key
        def categories():
            return jsonify(api.get_categories().to_dict())
        
        @app.route('/api/query')
        @require_api_key
        def query():
            topic = validate_query_param(request.args.get('topic', ''), 'topic', max_length=100, required=True)
            category = validate_query_param(request.args.get('category', ''), 'category', max_length=50)
            result = api.query_knowledge(topic, category)
            return jsonify(result.to_dict())

        @app.route('/api/search')
        @require_api_key
        def search():
            q = validate_query_param(request.args.get('q', ''), 'q', max_length=100, required=True)
            category = validate_query_param(request.args.get('category', ''), 'category', max_length=50)
            limit = validate_limit_param(request.args.get('limit'), default=10, max_val=100)
            result = api.search_topics(q, category, limit)
            return jsonify(result.to_dict())

        @app.route('/api/feedback', methods=['POST'])
        @require_api_key
        def feedback():
            data = request.json or {}
            knowledge_id = validate_query_param(data.get('knowledge_id', ''), 'knowledge_id', max_length=100, required=True)
            result = api.record_feedback(
                knowledge_id=knowledge_id,
                success=bool(data.get('success', True)),
                rating=data.get('rating')
            )
            return jsonify(result.to_dict())
        
        @app.route('/api/stats')
        @require_api_key
        def stats():
            return jsonify(api.get_statistics().to_dict())
        
        @app.route('/api/metrics')
        @require_api_key
        def metrics():
            uptime = time.time() - APIMetrics["start_time"]
            latencies = {}
            for ep, vals in APIMetrics["endpoint_latency"].items():
                if vals:
                    latencies[ep] = {
                        "avg": round(sum(vals) / len(vals) * 1000, 2),
                        "p95": round(sorted(vals)[int(len(vals) * 0.95)] * 1000, 2) if len(vals) > 1 else 0,
                        "count": len(vals)
                    }
            return jsonify({
                "uptime_seconds": round(uptime, 1),
                "total_requests": APIMetrics["total_requests"],
                "success_requests": APIMetrics["success_requests"],
                "error_requests": APIMetrics["error_requests"],
                "success_rate": round(APIMetrics["success_requests"] / max(1, APIMetrics["total_requests"]) * 100, 1),
                "endpoint_calls": dict(APIMetrics["endpoint_calls"]),
                "latency_ms": latencies
            })
        
        return app
    
    except ImportError:
        return None


query_knowledge = KnowledgeAPI().query_knowledge
search_topics = KnowledgeAPI().search_topics
get_summary = KnowledgeAPI().get_summary
get_categories = KnowledgeAPI().get_categories
record_feedback = KnowledgeAPI().record_feedback


def main():
    """主函数"""
    print("=" * 60)
    print("Auto-Learner API Server v4.2")
    print("=" * 60)
    
    app = create_api_server()
    
    if app:
        print("Starting Flask API server...")
        app.run(host='0.0.0.0', port=5000, debug=False)
    else:
        print("Flask not installed. Using CLI mode.")
        
        api = KnowledgeAPI()
        
        print("\nAvailable commands:")
        print("  1. Query knowledge")
        print("  2. Search topics")
        print("  3. Get summary")
        print("  4. Get categories")
        print("  5. Get statistics")
        
        choice = input("\nEnter choice: ").strip()
        
        if choice == "1":
            topic = input("Topic name: ").strip()
            result = api.query_knowledge(topic)
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        elif choice == "2":
            query = input("Search query: ").strip()
            result = api.search_topics(query)
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        elif choice == "3":
            result = api.get_summary()
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        elif choice == "4":
            result = api.get_categories()
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        elif choice == "5":
            result = api.get_statistics()
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    
    print("=" * 60)


if __name__ == "__main__":
    main()
