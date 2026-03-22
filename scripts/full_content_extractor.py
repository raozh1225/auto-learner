#!/usr/bin/env python3
"""
Full Content Extractor - 全文提取模块
从搜索结果URL获取完整文章内容
支持全文缓存，避免重复爬取
"""

import json
import os
import hashlib
import httpx
from datetime import datetime
from typing import List, Dict, Optional, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup
from urllib.parse import urlparse

from config import PATHS, FULL_CONTENT_EXTRACTION
from logger import logger

import atexit
import threading

_http_client: Optional[httpx.Client] = None
_http_client_timeout: int = 15
_http_lock = threading.Lock()


def _get_http_client(timeout: int = 15) -> httpx.Client:
    """获取全局HTTP客户端（连接池复用）"""
    global _http_client, _http_client_timeout
    
    if _http_client is None:
        with _http_lock:
            if _http_client is None:
                limits = httpx.Limits(
                    max_connections=20,
                    max_keepalive_connections=10,
                    keepalive_expiry=60.0
                )
                _http_client = httpx.Client(
                    timeout=timeout,
                    limits=limits,
                    follow_redirects=True,
                    trust_env=False
                )
                _http_client_timeout = timeout
    
    return _http_client


def _cleanup_http_client():
    """清理全局HTTP客户端"""
    global _http_client
    if _http_client is not None:
        try:
            _http_client.close()
        except Exception:
            pass
        _http_client = None


atexit.register(_cleanup_http_client)


class FullContentCache:
    """全文内容缓存"""
    
    def __init__(self, cache_dir: Optional[str] = None, cache_days: int = 7):
        self.cache_dir = cache_dir or os.path.join(PATHS["output_dir"], "_full_content_cache")
        self.cache_days = cache_days
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def _get_cache_key(self, url: str) -> str:
        return hashlib.md5(url.encode()).hexdigest()
    
    def _get_cache_path(self, url: str) -> str:
        cache_key = self._get_cache_key(url)
        return os.path.join(self.cache_dir, f"{cache_key}.json")
    
    def get(self, url: str) -> Optional[Dict[str, Any]]:
        cache_path = self._get_cache_path(url)
        
        if not os.path.exists(cache_path):
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            cached_at = datetime.fromisoformat(data.get('cached_at', '2000-01-01'))
            if (datetime.now() - cached_at).days >= self.cache_days:
                logger.debug(f"缓存过期: {url}")
                return None
            
            logger.debug(f"使用缓存: {url}")
            return data.get('content')
            
        except Exception as e:
            logger.debug(f"缓存读取失败: {e}")
            return None
    
    def set(self, url: str, content: Dict[str, Any]) -> bool:
        cache_path = self._get_cache_path(url)
        
        try:
            cache_data = {
                'url': url,
                'content': content,
                'cached_at': datetime.now().isoformat(),
                'cached_at_timestamp': datetime.now().timestamp()
            }
            
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            
            return True
            
        except Exception as e:
            logger.debug(f"缓存保存失败: {e}")
            return False
    
    def clear_expired(self) -> int:
        if not os.path.exists(self.cache_dir):
            return 0
        
        cutoff_timestamp = datetime.now().timestamp() - (self.cache_days * 86400)
        removed = 0
        
        for f in os.listdir(self.cache_dir):
            if f.endswith('.json'):
                fpath = os.path.join(self.cache_dir, f)
                try:
                    with open(fpath, 'r', encoding='utf-8') as fp:
                        data = json.load(fp)
                    cached_timestamp = data.get('cached_at_timestamp', 0)
                    if cached_timestamp < cutoff_timestamp:
                        os.remove(fpath)
                        removed += 1
                except:
                    pass
        
        if removed > 0:
            logger.info(f"清理过期全文缓存: {removed} 个")
        
        return removed
    
    def get_stats(self) -> Dict[str, Any]:
        if not os.path.exists(self.cache_dir):
            return {"count": 0, "size_bytes": 0, "size_human": "0 B"}
        
        total_size = 0
        file_count = 0
        
        for f in os.listdir(self.cache_dir):
            if f.endswith('.json'):
                fpath = os.path.join(self.cache_dir, f)
                total_size += os.path.getsize(fpath)
                file_count += 1
        
        def format_size(size: float) -> str:
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size < 1024:
                    return f"{size:.1f} {unit}"
                size /= 1024.0
            return f"{size:.1f} TB"
        
        return {
            "count": file_count,
            "size_bytes": total_size,
            "size_human": format_size(total_size)
        }


class FullContentExtractor:
    """全文内容提取器"""
    
    SUPPORTED_DOMAINS = {
        'wikipedia.org': {'priority': 1, 'max_chars': 20000},
        'github.com': {'priority': 1, 'max_chars': 15000},
        'medium.com': {'priority': 2, 'max_chars': 10000},
        'stackoverflow.com': {'priority': 2, 'max_chars': 8000},
        'dev.to': {'priority': 2, 'max_chars': 10000},
        'zhihu.com': {'priority': 2, 'max_chars': 8000},
        'juejin.cn': {'priority': 2, 'max_chars': 10000},
        'aws.amazon.com': {'priority': 1, 'max_chars': 15000},
        'docs.microsoft.com': {'priority': 1, 'max_chars': 15000},
        'cloud.google.com': {'priority': 1, 'max_chars': 15000},
        'spring.io': {'priority': 1, 'max_chars': 15000},
        'react.dev': {'priority': 1, 'max_chars': 15000},
        'vuejs.org': {'priority': 1, 'max_chars': 15000},
        'docs.python.org': {'priority': 1, 'max_chars': 20000},
        'blog.chromium.org': {'priority': 2, 'max_chars': 10000},
        'engineering.fb.com': {'priority': 2, 'max_chars': 10000},
        'netflixtechblog.com': {'priority': 2, 'max_chars': 10000},
        'aliyun.com': {'priority': 3, 'max_chars': 8000},
        'tencent.com': {'priority': 3, 'max_chars': 8000},
        'cnblogs.com': {'priority': 3, 'max_chars': 8000},
        'csdn.net': {'priority': 4, 'max_chars': 6000},
    }
    
    LOW_QUALITY_DOMAINS = ['baidu.com', 'sina.com.cn', 'sohu.com', '163.com']
    
    def __init__(self, timeout: int = 15, max_workers: int = 4, use_cache: bool = True):
        self.timeout = timeout
        self.max_workers = max_workers
        self.use_cache = use_cache and FULL_CONTENT_EXTRACTION.get('enabled', True)
        self._cache = None
    
    @property
    def cache(self) -> FullContentCache:
        if self._cache is None:
            cache_days = FULL_CONTENT_EXTRACTION.get("cache_days", 7)
            self._cache = FullContentCache(cache_days=cache_days)
        return self._cache
    
    def _extract_domain(self, url: str) -> str:
        try:
            return urlparse(url).netloc.lower().replace('www.', '')
        except:
            return ''
    
    def is_supported(self, url: str) -> bool:
        domain = self._extract_domain(url)
        return domain not in self.LOW_QUALITY_DOMAINS
    
    def get_domain_config(self, url: str) -> Dict:
        domain = self._extract_domain(url)
        return self.SUPPORTED_DOMAINS.get(domain, {'priority': 5, 'max_chars': 5000})
    
    def extract_content(self, url: str, skip_cache: bool = False) -> Optional[Dict[str, Any]]:
        if not self.is_supported(url):
            return None
        
        if self.use_cache and not skip_cache:
            cached = self.cache.get(url)
            if cached:
                return cached
        
        result = self._fetch_and_parse(url)
        
        if result and self.use_cache:
            self.cache.set(url, result)
        
        return result
    
    def _fetch_and_parse(self, url: str) -> Optional[Dict[str, Any]]:
        domain_config = self.get_domain_config(url)
        max_chars = domain_config.get('max_chars', 5000)
        domain = self._extract_domain(url)
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            }
            
            client = _get_http_client(self.timeout)
            response = client.get(url, headers=headers)
            response.raise_for_status()
            
            html = response.text
            soup = BeautifulSoup(html, 'html.parser')
            
            for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
                tag.decompose()
            
            content = self._extract_by_strategy(soup, domain)
            
            if content:
                content = content[:max_chars].strip()
                
                return {
                    'url': url,
                    'domain': domain,
                    'title': self._extract_title(soup),
                    'content': content,
                    'content_length': len(content),
                    'priority': domain_config.get('priority', 5),
                    'success': True
                }
            
            return None
            
        except Exception as e:
            logger.debug(f"内容提取失败 {url}: {e}")
            return None
    
    def _extract_by_strategy(self, soup: BeautifulSoup, domain: str) -> str:
        strategies = {
            'wikipedia.org': self._extract_wikipedia,
            'github.com': self._extract_github,
            'stackoverflow.com': self._extract_stackoverflow,
            'medium.com': self._extract_medium,
            'zhihu.com': self._extract_zhihu,
            'dev.to': self._extract_devto,
            'juejin.cn': self._extract_juejin,
        }
        
        strategy = strategies.get(domain)
        if strategy:
            return strategy(soup)
        
        return self._extract_default(soup)
    
    def _extract_wikipedia(self, soup: BeautifulSoup) -> str:
        content = soup.find('div', {'id': 'mw-content-text'})
        if content:
            return content.get_text(separator='\n', strip=True)
        return self._extract_default(soup)
    
    def _extract_github(self, soup: BeautifulSoup) -> str:
        content = soup.find('article', {'class': 'markdown-body'})
        if not content:
            content = soup.find('div', {'id': 'readme'})
        if content:
            return content.get_text(separator='\n', strip=True)
        return self._extract_default(soup)
    
    def _extract_stackoverflow(self, soup: BeautifulSoup) -> str:
        content = soup.find('div', {'class': 'js-post-body'})
        if content:
            return content.get_text(separator='\n', strip=True)
        return self._extract_default(soup)
    
    def _extract_medium(self, soup: BeautifulSoup) -> str:
        content = soup.find('article')
        if content:
            return content.get_text(separator='\n', strip=True)
        return self._extract_default(soup)
    
    def _extract_zhihu(self, soup: BeautifulSoup) -> str:
        content = soup.find('div', {'class': 'RichText'})
        if not content:
            content = soup.find('div', {'class': 'Post-RichText'})
        if content:
            return content.get_text(separator='\n', strip=True)
        return self._extract_default(soup)
    
    def _extract_devto(self, soup: BeautifulSoup) -> str:
        content = soup.find('div', {'class': 'crayons-article__body'})
        if content:
            return content.get_text(separator='\n', strip=True)
        return self._extract_default(soup)
    
    def _extract_juejin(self, soup: BeautifulSoup) -> str:
        content = soup.find('div', {'class': 'article-content'})
        if not content:
            content = soup.find('div', {'class': 'markdown-body'})
        if content:
            return content.get_text(separator='\n', strip=True)
        return self._extract_default(soup)
    
    def _extract_default(self, soup: BeautifulSoup) -> str:
        selectors = ['article', 'main', 'div[class*="content"]', 'div[class*="article"]', 
                     'div[class*="post"]', 'div[class*="entry"]']
        
        for selector in selectors:
            content = soup.select_one(selector)
            if content and len(content.get_text(strip=True)) > 200:
                return content.get_text(separator='\n', strip=True)
        
        body = soup.find('body')
        if body:
            return body.get_text(separator='\n', strip=True)
        
        return soup.get_text(separator='\n', strip=True)
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        selectors = ['h1[class*="title"]', 'h1[class*="heading"]', 'article h1', 
                     '.post-title', '.article-title', 'h1']
        
        for selector in selectors:
            title = soup.select_one(selector)
            if title:
                return title.get_text(strip=True)
        
        meta = soup.find('meta', {'property': 'og:title'})
        if meta:
            content = meta.get('content')
            return content if content else ''
        
        title_tag = soup.find('title')
        if title_tag:
            return title_tag.get_text(strip=True)
        
        return ''
    
    def batch_extract(self, urls: List[str], max_results: int = 10) -> List[Dict[str, Any]]:
        results = []
        
        url_priorities = []
        for url in urls:
            config = self.get_domain_config(url)
            url_priorities.append((url, config.get('priority', 5)))
        
        url_priorities.sort(key=lambda x: x[1])
        selected_urls = [u[0] for u in url_priorities[:max_results]]
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {executor.submit(self.extract_content, url): url for url in selected_urls}
            
            for future in as_completed(futures):
                url = futures[future]
                try:
                    result = future.result(timeout=self.timeout + 5)
                    if result and result.get('content'):
                        results.append(result)
                except Exception as e:
                    logger.debug(f"批量提取失败 {url}: {e}")
        
        results.sort(key=lambda x: x.get('priority', 5))
        return results


def merge_extracted_content(
    search_results: List[Dict],
    extracted_contents: List[Dict],
    max_chars: int = 15000
) -> str:
    content_parts = []
    current_length = 0
    extracted_map = {e['url']: e for e in extracted_contents}
    
    for i, result in enumerate(search_results):
        url = result.get('url', '')
        title = result.get('title', '')[:80]
        
        if url in extracted_map and extracted_map[url].get('content'):
            full_content = extracted_map[url]['content']
            part = f"[来源{i+1}] {title}\n{full_content}"
        else:
            summary = result.get('content', '')[:2000]
            part = f"[来源{i+1}] {title}\n{summary}"
        
        if current_length + len(part) <= max_chars:
            content_parts.append(part)
            current_length += len(part)
        else:
            remaining = max_chars - current_length
            if remaining > 200:
                content_parts.append(part[:remaining])
            break
    
    return '\n\n'.join(content_parts)


_extractor = None

def get_extractor() -> FullContentExtractor:
    global _extractor
    if _extractor is None:
        config = FULL_CONTENT_EXTRACTION
        _extractor = FullContentExtractor(
            timeout=config.get('timeout', 15),
            max_workers=config.get('extract_workers', 4),
            use_cache=config.get('enabled', True)
        )
    return _extractor
