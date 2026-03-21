#!/usr/bin/env python3
"""
Thread Safe Knowledge Graph - 线程安全的知识图谱写入 v4.2

添加文件锁机制确保并发写入安全
"""

import os
import json
import sys
import threading
from typing import Dict, Optional
from datetime import datetime
from contextlib import contextmanager


class FileLock:
    """文件锁"""
    
    _locks = {}
    _lock = threading.RLock()
    
    @classmethod
    @contextmanager
    def acquire(cls, filepath: str, timeout: float = 30.0):
        """获取文件锁"""
        lock_key = filepath
        
        with cls._lock:
            if lock_key not in cls._locks:
                cls._locks[lock_key] = threading.RLock()
            lock = cls._locks[lock_key]
        
        acquired = lock.acquire(timeout=timeout)
        if not acquired:
            raise TimeoutError(f"Failed to acquire lock for {filepath}")
        
        try:
            yield
        finally:
            lock.release()


class AtomicWrite:
    """原子写入"""
    
    @staticmethod
    def write(filepath: str, data: dict):
        """原子写入 JSON 文件"""
        temp_file = filepath + ".tmp"
        
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        if os.path.exists(filepath):
            backup_file = filepath + ".bak"
            try:
                with open(filepath, 'r', encoding='utf-8') as rf:
                    with open(backup_file, 'w', encoding='utf-8') as wf:
                        wf.write(rf.read())
            except:
                pass
        
        os.replace(temp_file, filepath)
    
    @staticmethod
    @contextmanager
    def write_with_lock(filepath: str, data: dict, lock_timeout: float = 30.0):
        """带锁的原子写入"""
        with FileLock.acquire(filepath, lock_timeout):
            AtomicWrite.write(filepath, data)


def patch_knowledge_graph_save():
    """为 KnowledgeGraph 添加线程安全的保存方法"""
    try:
        from knowledge_graph import KnowledgeGraph
        
        original_save = KnowledgeGraph.save
        
        def thread_safe_save(self):
            """线程安全的保存"""
            try:
                AtomicWrite.write_with_lock(self.graph_file, self.data)
            except TimeoutError:
                import traceback
                from logger import logger
                logger.warning(f"Failed to acquire lock for {self.graph_file}, using original save")
                original_save(self)
            except Exception as e:
                from logger import logger
                logger.error(f"Failed to save knowledge graph: {e}")
        
        KnowledgeGraph.save = thread_safe_save
        print("[OK] KnowledgeGraph thread-safe save patched")
        
    except ImportError as e:
        print(f"[WARN] Failed to patch KnowledgeGraph: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("Thread Safe Knowledge Graph Patch")
    print("=" * 60)
    
    patch_knowledge_graph_save()
    
    print("\nUsage:")
    print("  from thread_safe_kg import patch_knowledge_graph_save")
    print("  patch_knowledge_graph_save()  # Call once at startup")
    
    print("=" * 60)
