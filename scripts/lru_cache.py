#!/usr/bin/env python3
"""
LRU Cache - 带大小限制的 LRU 缓存 v4.2

功能:
  - LRU 缓存策略
  - 最大容量限制
  - TTL 支持
  - 磁盘持久化
"""

import os
import json
import time
import hashlib
import threading
from typing import Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import OrderedDict


@dataclass
class CacheEntry:
    """缓存条目"""
    value: Any
    created_at: float = field(default_factory=time.time)
    accessed_at: float = field(default_factory=time.time)
    hit_count: int = 0
    
    def is_expired(self, ttl: Optional[float]) -> bool:
        """检查是否过期"""
        if ttl is None:
            return False
        return time.time() - self.created_at > ttl


class LRUCache:
    """
    LRU 缓存实现
    
    Args:
        max_size: 最大缓存条目数
        ttl: 过期时间（秒），None 表示永不过期
        persist_path: 持久化文件路径
    """
    
    def __init__(
        self,
        max_size: int = 1000,
        ttl: Optional[float] = None,
        persist_path: Optional[str] = None
    ):
        self.max_size = max_size
        self.ttl = ttl
        self.persist_path = persist_path
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.RLock()
        self._stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "expired": 0
        }
        
        if self.persist_path and os.path.exists(self.persist_path):
            self._load_from_disk()
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取缓存值
        
        Args:
            key: 缓存键
            default: 默认值
        
        Returns:
            缓存值或默认值
        """
        with self._lock:
            if key not in self._cache:
                self._stats["misses"] += 1
                return default
            
            entry = self._cache[key]
            
            if entry.is_expired(self.ttl):
                del self._cache[key]
                self._stats["expired"] += 1
                self._stats["misses"] += 1
                return default
            
            entry.accessed_at = time.time()
            entry.hit_count += 1
            self._cache.move_to_end(key)
            self._stats["hits"] += 1
            
            return entry.value
    
    def set(self, key: str, value: Any):
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
        """
        with self._lock:
            if key in self._cache:
                self._cache[key].value = value
                self._cache[key].accessed_at = time.time()
                self._cache.move_to_end(key)
            else:
                if len(self._cache) >= self.max_size:
                    evicted_key, _ = self._cache.popitem(last=False)
                    self._stats["evictions"] += 1
                
                self._cache[key] = CacheEntry(value=value)
            
            if self.persist_path:
                self._save_to_disk()
    
    def delete(self, key: str) -> bool:
        """
        删除缓存条目
        
        Args:
            key: 缓存键
        
        Returns:
            是否成功删除
        """
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                if self.persist_path:
                    self._save_to_disk()
                return True
            return False
    
    def clear(self):
        """清空缓存"""
        with self._lock:
            self._cache.clear()
            if self.persist_path and os.path.exists(self.persist_path):
                os.remove(self.persist_path)
    
    def cleanup_expired(self):
        """清理过期条目"""
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry.is_expired(self.ttl)
            ]
            for key in expired_keys:
                del self._cache[key]
                self._stats["expired"] += 1
    
    def get_stats(self) -> dict:
        """获取缓存统计"""
        with self._lock:
            total = self._stats["hits"] + self._stats["misses"]
            hit_rate = self._stats["hits"] / total if total > 0 else 0
            
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "hits": self._stats["hits"],
                "misses": self._stats["misses"],
                "hit_rate": f"{hit_rate:.2%}",
                "evictions": self._stats["evictions"],
                "expired": self._stats["expired"]
            }
    
    def _save_to_disk(self):
        """保存到磁盘"""
        try:
            data = {
                key: {
                    "value": entry.value,
                    "created_at": entry.created_at,
                    "accessed_at": entry.accessed_at,
                    "hit_count": entry.hit_count
                }
                for key, entry in self._cache.items()
            }
            
            os.makedirs(os.path.dirname(self.persist_path), exist_ok=True)
            with open(self.persist_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False)
        except Exception:
            pass
    
    def _load_from_disk(self):
        """从磁盘加载"""
        try:
            with open(self.persist_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            for key, entry_data in data.items():
                entry = CacheEntry(
                    value=entry_data["value"],
                    created_at=entry_data["created_at"],
                    accessed_at=entry_data["accessed_at"],
                    hit_count=entry_data["hit_count"]
                )
                if not entry.is_expired(self.ttl):
                    self._cache[key] = entry
        except Exception:
            pass
    
    def __contains__(self, key: str) -> bool:
        """检查键是否存在"""
        with self._lock:
            if key not in self._cache:
                return False
            if self._cache[key].is_expired(self.ttl):
                del self._cache[key]
                return False
            return True
    
    def __len__(self) -> int:
        """获取缓存大小"""
        with self._lock:
            return len(self._cache)


def cache_key(*args, **kwargs) -> str:
    """生成缓存键"""
    content = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True, default=str)
    return hashlib.md5(content.encode()).hexdigest()


class CachedFunction:
    """缓存函数装饰器"""
    
    def __init__(self, cache: LRUCache, key_func: Optional[Callable] = None):
        self.cache = cache
        self.key_func = key_func
    
    def __call__(self, func: Callable) -> Callable:
        def wrapper(*args, **kwargs):
            if self.key_func:
                key = self.key_func(*args, **kwargs)
            else:
                key = cache_key(func.__module__, func.__name__, args, kwargs)
            
            result = self.cache.get(key)
            if result is not None:
                return result
            
            result = func(*args, **kwargs)
            self.cache.set(key, result)
            return result
        
        wrapper.cache = self.cache
        wrapper.cache_clear = self.cache.clear
        wrapper.cache_stats = self.cache.get_stats
        
        return wrapper


_global_cache: Optional[LRUCache] = None


def get_global_cache(
    max_size: int = 1000,
    ttl: float = 3600
) -> LRUCache:
    """获取全局缓存实例"""
    global _global_cache
    
    if _global_cache is None:
        _global_cache = LRUCache(max_size=max_size, ttl=ttl)
    
    return _global_cache


def cached(max_size: int = 1000, ttl: float = 3600):
    """
    缓存装饰器
    
    Usage:
        @cached(max_size=500, ttl=1800)
        def my_function(x, y):
            ...
    """
    cache = LRUCache(max_size=max_size, ttl=ttl)
    
    def decorator(func: Callable) -> Callable:
        @CappedFunction(cache)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        return wrapper
    
    return decorator


if __name__ == "__main__":
    print("=" * 60)
    print("LRU Cache Test")
    print("=" * 60)
    
    cache = LRUCache(max_size=3, ttl=60)
    
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    
    print(f"Get 'a': {cache.get('a')}")
    print(f"Get 'b': {cache.get('b')}")
    
    cache.set("d", 4)
    
    print(f"Get 'a' (should be None): {cache.get('a')}")
    print(f"Get 'd' (should be 4): {cache.get('d')}")
    
    print(f"\nStats: {cache.get_stats()}")
    
    print("=" * 60)
    print("LRU Cache loaded successfully")
    print("=" * 60)
