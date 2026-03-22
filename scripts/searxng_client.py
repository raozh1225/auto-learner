#!/usr/bin/env python3
"""
SearXNG 客户端模块 v1.0

封装 SearXNG 搜索 API，提供统一的搜索接口

使用示例:
    from searxng_client import SearXNGClient, search_topics
    
    # 方式1: 使用便捷函数
    results = search_topics("Python 编程", max_results=10)
    
    # 方式2: 使用客户端类
    client = SearXNGClient()
    results = client.search("机器学习", engines=["arxiv", "google"])
"""

import json
import time
import hashlib
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from urllib.parse import urlencode

import httpx

from config import SEARXNG, PATHS, load_json, save_json
from logger import logger


@dataclass
class SearchResult:
    """搜索结果"""
    title: str
    url: str
    content: str = ""
    engine: str = ""
    published_date: Optional[str] = None
    score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "content": self.content,
            "engine": self.engine,
            "published_date": self.published_date,
            "score": self.score
        }


@dataclass
class SearchResponse:
    """搜索响应"""
    query: str
    number_of_results: int = 0
    results: List[SearchResult] = field(default_factory=list)
    answers: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    infoboxes: List[Dict] = field(default_factory=list)
    
    @classmethod
    def from_json(cls, data: Dict[str, Any]) -> 'SearchResponse':
        results = []
        for item in data.get("results", []):
            results.append(SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                content=item.get("content", ""),
                engine=item.get("engine", ""),
                published_date=item.get("publishedDate"),
                score=item.get("score", 0.0)
            ))
        
        return cls(
            query=data.get("query", ""),
            number_of_results=data.get("number_of_results", 0),
            results=results,
            answers=data.get("answers", []),
            suggestions=data.get("suggestions", []),
            infoboxes=data.get("infoboxes", [])
        )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "number_of_results": self.number_of_results,
            "results": [r.to_dict() for r in self.results],
            "answers": self.answers,
            "suggestions": self.suggestions,
            "infoboxes": self.infoboxes
        }


class SearXNGClient:
    """SearXNG 搜索客户端"""
    
    _instance = None
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: int = 30,
        max_results: int = 20,
        cache_enabled: bool = True,
        cache_dir: Optional[str] = None
    ):
        if self._initialized:
            return
        
        self._initialized = True
        self.base_url = base_url or SEARXNG.get("url", "http://10.10.79.12:28811")
        self.timeout = timeout or SEARXNG.get("timeout", 30)
        self.max_results = max_results or SEARXNG.get("max_results", 20)
        self.cache_enabled = cache_enabled
        self.cache_dir = cache_dir or PATHS.get("cache_dir", "./output/_cache")
        
        self._client: Optional[httpx.Client] = None
    
    @property
    def client(self) -> httpx.Client:
        """获取 HTTP 客户端（懒加载）"""
        if self._client is None:
            self._client = httpx.Client(
                timeout=self.timeout,
                limits=httpx.Limits(max_connections=50, max_keepalive_connections=20),
                follow_redirects=True
            )
        return self._client
    
    def _get_cache_key(self, query: str, **kwargs) -> str:
        """生成缓存键"""
        cache_data = f"{query}|{json.dumps(kwargs, sort_keys=True)}"
        return hashlib.md5(cache_data.encode()).hexdigest()
    
    def _get_cache_path(self, cache_key: str) -> str:
        """获取缓存文件路径"""
        import os
        os.makedirs(self.cache_dir, exist_ok=True)
        return f"{self.cache_dir}/searxng_{cache_key}.json"
    
    def _load_from_cache(self, cache_key: str) -> Optional[Dict]:
        """从缓存加载"""
        if not self.cache_enabled:
            return None
        
        import os
        cache_path = self._get_cache_path(cache_key)
        
        if not os.path.exists(cache_path):
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            cached_time = data.get("cached_at", "")
            if cached_time:
                from datetime import datetime
                cached_dt = datetime.fromisoformat(cached_time)
                if (datetime.now() - cached_dt).total_seconds() < 3600:
                    logger.debug(f"[SearXNG Cache Hit] {cache_key[:8]}")
                    return data.get("response")
        except Exception as e:
            logger.warning(f"[SearXNG Cache Error] {e}")
        
        return None
    
    def _save_to_cache(self, cache_key: str, response: Dict) -> None:
        """保存到缓存"""
        if not self.cache_enabled:
            return
        
        import os
        from datetime import datetime
        
        cache_path = self._get_cache_path(cache_key)
        
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "cached_at": datetime.now().isoformat(),
                    "response": response
                }, f, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"[SearXNG Cache Save Error] {e}")
    
    def search(
        self,
        query: str,
        engines: Optional[List[str]] = None,
        categories: Optional[str] = None,
        language: str = "zh-CN",
        pageno: int = 1,
        time_range: Optional[str] = None,
        safesearch: int = 0,
        max_results: Optional[int] = None,
        use_cache: bool = True
    ) -> SearchResponse:
        """
        执行搜索
        
        Args:
            query: 搜索关键词
            engines: 搜索引擎列表，如 ["google", "duckduckgo"]
            categories: 搜索类别，如 "general,news"
            language: 语言代码，默认 "zh-CN"
            pageno: 页码，从 1 开始
            time_range: 时间范围，可选 "day", "month", "year"
            safesearch: 安全搜索级别，0=关闭, 1=中等, 2=严格
            max_results: 最大结果数，默认使用客户端设置
            use_cache: 是否使用缓存
        
        Returns:
            SearchResponse: 搜索响应对象
        """
        if not query or not query.strip():
            return SearchResponse(query=query)
        
        query = query.strip()
        max_results = max_results or self.max_results
        
        cache_key = self._get_cache_key(
            query, engines=engines, language=language, 
            pageno=pageno, time_range=time_range, safesearch=safesearch
        )
        
        if use_cache:
            cached = self._load_from_cache(cache_key)
            if cached:
                return SearchResponse.from_json(cached)
        
        params = {
            "q": query,
            "format": "json",
            "pageno": pageno,
            "safesearch": safesearch
        }
        
        if engines:
            params["engines"] = ",".join(engines)
        
        if categories:
            params["categories"] = categories
        
        if language:
            params["language"] = language
        
        if time_range:
            params["time_range"] = time_range
        
        url = f"{self.base_url.rstrip('/')}/search"
        
        logger.debug(f"[SearXNG] Searching: {query}")
        
        try:
            response = self.client.get(url, params=params)
            
            if response.status_code == 403:
                logger.error(f"[SearXNG] 403 Forbidden - JSON format may not be enabled")
                return SearchResponse(query=query)
            
            if response.status_code == 429:
                logger.warning(f"[SearXNG] Rate limited, backing off...")
                time.sleep(5)
                return SearchResponse(query=query)
            
            response.raise_for_status()
            data = response.json()
            
            search_response = SearchResponse.from_json(data)
            
            if len(search_response.results) > max_results:
                search_response.results = search_response.results[:max_results]
            
            if use_cache:
                self._save_to_cache(cache_key, search_response.to_dict())
            
            logger.info(
                f"[SearXNG] Found {search_response.number_of_results} results, "
                f"returned {len(search_response.results)} for '{query}'"
            )
            
            return search_response
            
        except httpx.HTTPError as e:
            logger.error(f"[SearXNG] HTTP Error: {e}")
            return SearchResponse(query=query)
        except json.JSONDecodeError as e:
            logger.error(f"[SearXNG] JSON Decode Error: {e}")
            return SearchResponse(query=query)
        except Exception as e:
            logger.error(f"[SearXNG] Unexpected Error: {e}")
            return SearchResponse(query=query)
    
    def search_multi(
        self,
        queries: List[str],
        max_results_per_query: int = 10,
        delay: float = 0.5
    ) -> Dict[str, SearchResponse]:
        """
        批量搜索多个查询
        
        Args:
            queries: 查询列表
            max_results_per_query: 每个查询的最大结果数
            delay: 查询间隔（秒），避免频率限制
        
        Returns:
            Dict[str, SearchResponse]: 查询到响应的映射
        """
        results = {}
        
        for i, query in enumerate(queries):
            try:
                results[query] = self.search(
                    query, 
                    max_results=max_results_per_query
                )
                
                if i < len(queries) - 1 and delay > 0:
                    time.sleep(delay)
                    
            except Exception as e:
                logger.error(f"[SearXNG] Search failed for '{query}': {e}")
                results[query] = SearchResponse(query=query)
        
        return results
    
    def close(self) -> None:
        """关闭客户端，释放资源"""
        if self._client:
            self._client.close()
            self._client = None
    
    def __enter__(self) -> 'SearXNGClient':
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False


def search_topics(
    topic: str,
    max_results: int = 10,
    language: str = "zh-CN"
) -> List[Dict[str, Any]]:
    """
    便捷函数: 搜索主题相关结果
    
    Args:
        topic: 主题名称
        max_results: 最大结果数
        language: 语言
    
    Returns:
        List[Dict]: 搜索结果列表
    """
    client = SearXNGClient()
    try:
        response = client.search(topic, max_results=max_results, language=language)
        return [r.to_dict() for r in response.results]
    finally:
        client.close()


def search_enhance_query(
    base_query: str,
    additional_terms: List[str],
    max_results: int = 5
) -> List[Dict[str, Any]]:
    """
    增强查询搜索
    
    Args:
        base_query: 基础查询
        additional_terms: 附加术语
        max_results: 最大结果数
    
    Returns:
        List[Dict]: 搜索结果
    """
    enhanced_queries = [base_query]
    
    for term in additional_terms[:3]:
        enhanced_queries.append(f"{base_query} {term}")
    
    client = SearXNGClient()
    try:
        all_results = []
        seen_urls = set()
        
        for query in enhanced_queries:
            response = client.search(query, max_results=max_results)
            
            for result in response.results:
                if result.url not in seen_urls:
                    seen_urls.add(result.url)
                    all_results.append(result.to_dict())
        
        return all_results
    finally:
        client.close()


if __name__ == "__main__":
    print("=" * 60)
    print("SearXNG Client Test")
    print("=" * 60)
    
    client = SearXNGClient()
    
    print("\n[1] 测试基础搜索...")
    response = client.search("Python 编程", max_results=5)
    print(f"查询: {response.query}")
    print(f"结果数: {len(response.results)}")
    
    for i, result in enumerate(response.results[:3], 1):
        print(f"\n  [{i}] {result.title}")
        print(f"      {result.url}")
        print(f"      来源: {result.engine}")
    
    print("\n[2] 测试批量搜索...")
    multi_results = client.search_multi(
        ["人工智能", "机器学习", "深度学习"],
        max_results_per_query=3,
        delay=0.1
    )
    
    for query, resp in multi_results.items():
        print(f"  '{query}': {len(resp.results)} 结果")
    
    client.close()
    
    print("\n[3] 测试便捷函数...")
    simple_results = search_topics("数据分析", max_results=5)
    print(f"便捷函数返回 {len(simple_results)} 条结果")
    
    print("\n" + "=" * 60)
    print("SearXNG Client loaded successfully")
    print("=" * 60)
