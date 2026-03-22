#!/usr/bin/env python3
"""
SearXNG 客户端测试
"""

import os
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))

import unittest
from unittest.mock import Mock, patch, MagicMock

from searxng_client import SearchResult, SearchResponse, SearXNGClient


class TestSearchResult(unittest.TestCase):
    """SearchResult 数据类测试"""
    
    def test_create_search_result(self):
        """测试创建搜索结果"""
        result = SearchResult(
            title="Test Title",
            url="https://example.com",
            content="Test content",
            engine="google",
            published_date="2024-01-01",
            score=0.95
        )
        
        self.assertEqual(result.title, "Test Title")
        self.assertEqual(result.url, "https://example.com")
        self.assertEqual(result.engine, "google")
    
    def test_to_dict(self):
        """测试转换为字典"""
        result = SearchResult(
            title="Test",
            url="https://test.com",
            content="Content"
        )
        
        d = result.to_dict()
        
        self.assertIsInstance(d, dict)
        self.assertEqual(d["title"], "Test")
        self.assertEqual(d["url"], "https://test.com")


class TestSearchResponse(unittest.TestCase):
    """SearchResponse 数据类测试"""
    
    def test_from_json(self):
        """测试从 JSON 创建"""
        data = {
            "query": "test query",
            "number_of_results": 2,
            "results": [
                {
                    "title": "Result 1",
                    "url": "https://example1.com",
                    "content": "Content 1",
                    "engine": "google",
                    "publishedDate": "2024-01-01",
                    "score": 0.9
                },
                {
                    "title": "Result 2",
                    "url": "https://example2.com",
                    "content": "Content 2",
                    "engine": "duckduckgo"
                }
            ],
            "answers": ["answer1"],
            "suggestions": ["suggestion1"]
        }
        
        response = SearchResponse.from_json(data)
        
        self.assertEqual(response.query, "test query")
        self.assertEqual(response.number_of_results, 2)
        self.assertEqual(len(response.results), 2)
        self.assertEqual(response.results[0].title, "Result 1")
        self.assertEqual(response.results[1].engine, "duckduckgo")
    
    def test_empty_response(self):
        """测试空响应"""
        response = SearchResponse(query="")
        
        self.assertEqual(response.query, "")
        self.assertEqual(len(response.results), 0)


class TestSearXNGClient(unittest.TestCase):
    """SearXNGClient 测试"""
    
    @patch('searxng_client.httpx.Client')
    def test_search_success(self, mock_client_class):
        """测试成功搜索"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "query": "python",
            "number_of_results": 1,
            "results": [
                {
                    "title": "Python Home",
                    "url": "https://python.org",
                    "content": "Python programming",
                    "engine": "google"
                }
            ]
        }
        
        mock_client = Mock()
        mock_client.get.return_value = mock_response
        mock_client_class.return_value = mock_client
        
        with SearXNGClient(cache_enabled=False) as client:
            client._client = mock_client
            response = client.search("python")
        
        self.assertEqual(response.query, "python")
        self.assertEqual(len(response.results), 1)
        self.assertEqual(response.results[0].title, "Python Home")
    
    @patch('searxng_client.httpx.Client')
    def test_search_with_max_results_limit(self, mock_client_class):
        """测试结果数量限制"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "query": "test",
            "number_of_results": 20,
            "results": [
                {"title": f"Result {i}", "url": f"https://test{i}.com", "content": "", "engine": "google"}
                for i in range(20)
            ]
        }
        
        mock_client = Mock()
        mock_client.get.return_value = mock_response
        mock_client_class.return_value = mock_client
        
        with SearXNGClient(cache_enabled=False) as client:
            client._client = mock_client
            response = client.search("test", max_results=5)
        
        self.assertEqual(len(response.results), 5)
    
    @patch('searxng_client.httpx.Client')
    def test_search_with_engines(self, mock_client_class):
        """测试指定搜索引擎"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "query": "test",
            "number_of_results": 0,
            "results": []
        }
        
        mock_client = Mock()
        mock_client.get.return_value = mock_response
        mock_client_class.return_value = mock_client
        
        with SearXNGClient(cache_enabled=False) as client:
            client._client = mock_client
            client.search("test", engines=["google", "arxiv"])
        
        call_args = mock_client.get.call_args
        params = call_args[1]["params"]
        
        self.assertEqual(params["engines"], "google,arxiv")
        self.assertEqual(params["format"], "json")
    
    @patch('searxng_client.httpx.Client')
    def test_search_403_error(self, mock_client_class):
        """测试 403 错误处理"""
        mock_response = Mock()
        mock_response.status_code = 403
        mock_response.raise_for_status.side_effect = Exception("403 Forbidden")
        
        mock_client = Mock()
        mock_client.get.return_value = mock_response
        mock_client_class.return_value = mock_client
        
        with SearXNGClient(cache_enabled=False) as client:
            client._client = mock_client
            response = client.search("test")
        
        self.assertEqual(response.query, "test")
        self.assertEqual(len(response.results), 0)


class TestSearchFunctions(unittest.TestCase):
    """搜索便捷函数测试"""
    
    @patch('searxng_client.SearXNGClient')
    def test_search_topics(self, mock_client_class):
        """测试 search_topics 函数"""
        from searxng_client import search_topics
        
        mock_client = Mock()
        mock_response = SearchResponse(
            query="Python",
            results=[
                SearchResult(title="Python", url="https://python.org", content="")
            ]
        )
        mock_client.search.return_value = mock_response
        mock_client_class.return_value = mock_client
        
        results = search_topics("Python", max_results=10)
        
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Python")
        mock_client.close.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
