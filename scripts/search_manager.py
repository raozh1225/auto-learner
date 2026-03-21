#!/usr/bin/env python3
"""
统一搜索管理模块
提供多种搜索方式的统一入口
"""

import json
import os
import glob
import subprocess
import time
from typing import List, Dict, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import SEARXNG, LEARNING, PATHS, CURRENT_YEAR
from logger import logger, log_step, ProgressBar


class SearchManager:
    """统一搜索管理器"""
    
    MIN_QUERY_LENGTH = 2
    MAX_QUERY_LENGTH = 200
    DANGEROUS_PATTERNS = [';', '&&', '|', '>', '<', '`', '$', '(', ')']
    
    def __init__(self):
        self.searxng_url = SEARXNG["url"]
        self.timeout = SEARXNG["timeout"]
        self.max_results = SEARXNG["max_results"]
        self._searxng_script = None
    
    def _validate_query(self, query: str) -> tuple:
        """
        验证查询字符串
        
        Returns:
            (is_valid, error_message)
        """
        if not query or not isinstance(query, str):
            return False, "Query must be a non-empty string"
        
        query = query.strip()
        
        if len(query) < self.MIN_QUERY_LENGTH:
            return False, f"Query too short (min {self.MIN_QUERY_LENGTH} chars)"
        
        if len(query) > self.MAX_QUERY_LENGTH:
            return False, f"Query too long (max {self.MAX_QUERY_LENGTH} chars)"
        
        for pattern in self.DANGEROUS_PATTERNS:
            if pattern in query:
                return False, f"Query contains forbidden character: {pattern}"
        
        return True, ""
    
    def _sanitize_query(self, query: str) -> str:
        """清理查询字符串"""
        query = query.strip()
        for pattern in self.DANGEROUS_PATTERNS:
            query = query.replace(pattern, '')
        return query[:self.MAX_QUERY_LENGTH]
    
    def _find_searxng_script(self) -> str:
        """查找 SearXNG 脚本"""
        if self._searxng_script:
            return self._searxng_script
        
        skills_dir = os.path.join(PATHS["workspace"], "skills")
        pattern = os.path.join(skills_dir, "searxng-*", "scripts", "searxng.py")
        matches = glob.glob(pattern)
        
        if matches:
            self._searxng_script = matches[0]
            return self._searxng_script
        
        raise FileNotFoundError("SearXNG script not found")
    
    def search_once(self, query: str, limit: int = None) -> List[Dict]:
        """执行单次搜索"""
        is_valid, error_msg = self._validate_query(query)
        if not is_valid:
            logger.warning(f"Invalid query: {error_msg}")
            return []
        
        query = self._sanitize_query(query)
        limit = min(limit or self.max_results, 50)
        
        try:
            searxng = self._find_searxng_script()
            result = subprocess.run(
                ["python", searxng, "search", query, "-n", str(limit), "-f", "json"],
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            if result.returncode == 0:
                data = json.loads(result.stdout)
                return data.get("results", [])
            else:
                logger.warning(f"Search failed for '{query}': {result.stderr}")
                return []
                
        except subprocess.TimeoutExpired:
            logger.warning(f"Search timeout for '{query}'")
            return []
        except Exception as e:
            logger.error(f"Search error for '{query}': {e}")
            return []
    
    def batch_search(self, queries: List[str], limit: int = None, max_workers: int = None) -> List[Dict]:
        """批量搜索"""
        max_workers = max_workers or LEARNING["max_workers"]
        all_results = []
        
        logger.info(f"Starting batch search: {len(queries)} queries, {max_workers} workers")
        
        with ProgressBar(len(queries), desc="搜索中") as pbar:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = {executor.submit(self.search_once, q, limit): q for q in queries}
                
                for future in as_completed(futures):
                    query = futures[future]
                    try:
                        results = future.result(timeout=self.timeout + 10)
                        all_results.extend(results)
                        pbar.update(1, f"+{len(results)}")
                    except Exception as e:
                        logger.warning(f"Query '{query}' failed: {e}")
                        pbar.update(1, "failed")
        
        return all_results
    
    def deduplicate_results(self, results: List[Dict]) -> List[Dict]:
        """去重搜索结果"""
        seen = set()
        unique = []
        
        for r in results:
            url = r.get("url", "")
            if url and url not in seen:
                seen.add(url)
                unique.append(r)
        
        logger.info(f"Deduplicated: {len(results)} -> {len(unique)} results")
        return unique
    
    def fast_search(self, topic: str, keywords: List[str]) -> List[Dict]:
        """快速搜索（单主题，少量查询）"""
        queries = [
            f"{topic} best practices",
            f"{topic} methodology",
            f"{topic} guide",
        ]
        
        results = self.batch_search(queries[:3], max_workers=3)
        return self.deduplicate_results(results)
    
    def mass_search(self, topic: str, keywords: List[str], target: int = 100) -> List[Dict]:
        """大规模搜索"""
        # 基础查询
        queries = [
            f"{topic} best practices",
            f"{topic} methodology",
            f"{topic} guide",
            f"{topic} patterns",
            f"{topic} tutorial"
        ]
        
        # 扩展查询
        for kw in keywords[:20]:
            queries.append(f"{topic} {kw}")
            queries.append(f"{kw} best practices")
        
        # 限制查询数量
        queries = queries[:LEARNING["batch_size"]]
        
        # 批量搜索
        results = self.batch_search(queries, max_workers=LEARNING["max_workers"])
        
        # 去重
        results = self.deduplicate_results(results)
        
        # 深度扩展（如果结果足够）
        if len(results) >= 50:
            extra_keywords = self._extract_keywords(results[:30])
            extra_queries = [f"{topic} {kw}" for kw in extra_keywords[:20]]
            extra_results = self.batch_search(extra_queries[:20], max_workers=3)
            results = self.deduplicate_results(results + extra_results)
        
        return results[:target]
    
    def _extract_keywords(self, results: List[Dict]) -> List[str]:
        """从结果中提取关键词"""
        keywords = set()
        
        patterns = [
            "PRD", "MVP", "OKR", "Roadmap", "Agile", "Scrum",
            "API", "REST", "GraphQL", "DDD", "Microservices",
            "CI/CD", "DevOps", "Testing", "Monitoring"
        ]
        
        for r in results:
            content = (r.get("title", "") + " " + r.get("content", "")).upper()
            for p in patterns:
                if p.upper() in content:
                    keywords.add(p)
        
        return list(keywords)


# 全局实例
_search_manager = None

def get_search_manager() -> SearchManager:
    """获取搜索管理器实例"""
    global _search_manager
    if _search_manager is None:
        _search_manager = SearchManager()
    return _search_manager
