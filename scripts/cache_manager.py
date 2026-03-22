#!/usr/bin/env python3
"""
Cache Manager - 缓存管理模块
管理知识提取结果的缓存
"""

import hashlib
import json
import os
from datetime import datetime
from typing import Optional, Dict, Any

from config import PATHS, LEARNING
from logger import logger

OUTPUT_DIR = PATHS["output_dir"]
CACHE_DIR = LEARNING.get("cache_dir", os.path.join(OUTPUT_DIR, "_cache"))
CACHE_ENABLED = LEARNING.get("cache_enabled", True)

_CACHE_SALT = "auto-learner-v5"

_cache_stats = {
    "hits": 0,
    "misses": 0,
    "saves": 0,
    "errors": 0,
}

MAX_CACHE_FILES = 1000
_cache_access_order = []
_cache_lock = None

try:
    import threading
    _cache_lock = threading.Lock()
except ImportError:
    pass


def get_cache_key(topic: str, date: str = "", category: str = "") -> str:
    """生成缓存键
    
    Args:
        topic: 主题名称
        date: 可选的日期标识
        category: 可选的类别标识
    
    Returns:
        MD5 哈希值作为缓存键
    """
    components = [_CACHE_SALT, topic]
    if date:
        components.append(date)
    if category:
        components.append(category)
    
    key_str = "|".join(components)
    return hashlib.md5(key_str.encode('utf-8')).hexdigest()


def clear_cache(confirm: bool = True, backup: bool = True, cache_dir: Optional[str] = None) -> None:
    """清空缓存目录
    
    Args:
        confirm: 是否需要确认
        backup: 是否备份后再删除
        cache_dir: 缓存目录路径（可选）
    """
    target_dir = cache_dir if cache_dir is not None else CACHE_DIR
    
    if not os.path.exists(target_dir):
        logger.info("缓存目录不存在")
        return
    
    if confirm and not _is_safe_to_delete(target_dir):
        logger.warning("缓存目录包含重要数据，跳过删除")
        return
    
    if backup:
        from datetime import datetime as dt
        backup_dir = f"{target_dir}_backup_{dt.now().strftime('%Y%m%d_%H%M%S')}"
        try:
            import shutil
            shutil.copytree(target_dir, backup_dir)
            logger.info(f"缓存已备份到: {backup_dir}")
        except Exception as e:
            logger.warning(f"备份失败: {e}，继续删除")
    
    import shutil
    shutil.rmtree(target_dir)
    logger.info("缓存已清空")


def _is_safe_to_delete(path: str) -> bool:
    """检查路径是否安全删除"""
    dangerous_patterns = ['skill', 'workspace', 'home', 'reference']
    path_lower = path.lower()
    return not any(p in path_lower for p in dangerous_patterns)


def get_cached_extraction(topic: str, date: str = "", use_cache: bool = True) -> Optional[Dict[str, Any]]:
    """获取缓存的提取结果
    
    Args:
        topic: 主题名称
        date: 日期标识（用于缓存key）
        use_cache: 是否使用缓存
    
    Returns:
        缓存的提取结果，如果不存在或过期则返回 None
    """
    if not use_cache or not CACHE_ENABLED:
        _cache_stats["misses"] += 1
        return None
    
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_file = os.path.join(CACHE_DIR, f"{get_cache_key(topic, date)}.json")
    
    if os.path.exists(cache_file):
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                cached_time = datetime.fromisoformat(data.get("cached_at", "2000-01-01"))
                cache_days = LEARNING.get("cache_days", 7)
                if (datetime.now() - cached_time).days < cache_days:
                    _cache_stats["hits"] += 1
                    logger.info(f"[缓存命中] {topic} (缓存时间: {cached_time.strftime('%Y-%m-%d %H:%M')})")
                    return data.get("extracted")
                else:
                    logger.debug(f"[缓存过期] {topic}")
        except Exception as e:
            _cache_stats["errors"] += 1
            logger.warning(f"[缓存错误] 读取失败: {e}")
    
    _cache_stats["misses"] += 1
    return None


def save_extraction_cache(topic: str, extracted: Dict[str, Any], date: str = "") -> None:
    """保存提取结果到缓存
    
    Args:
        topic: 主题名称
        extracted: 提取的知识
        date: 日期标识（用于缓存key）
    """
    if not CACHE_ENABLED:
        return
    
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_file = os.path.join(CACHE_DIR, f"{get_cache_key(topic, date)}.json")
    
    try:
        if _cache_lock:
            with _cache_lock:
                _enforce_cache_size_limit()
        
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump({
                "topic": topic,
                "date": date,
                "extracted": extracted,
                "cached_at": datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)
        _cache_stats["saves"] += 1
        logger.debug(f"[缓存保存] {topic}")
    except Exception as e:
        _cache_stats["errors"] += 1
        logger.warning(f"[缓存错误] 保存失败: {e}")


def _enforce_cache_size_limit() -> None:
    """强制执行缓存大小限制，删除最旧的缓存文件"""
    if not os.path.exists(CACHE_DIR):
        return
    
    files = [f for f in os.listdir(CACHE_DIR) if f.endswith('.json')]
    
    if len(files) <= MAX_CACHE_FILES:
        return
    
    files_with_time = []
    for f in files:
        fpath = os.path.join(CACHE_DIR, f)
        try:
            mtime = os.path.getmtime(fpath)
            files_with_time.append((mtime, f))
        except OSError:
            continue
    
    files_with_time.sort()
    
    to_delete = len(files) - MAX_CACHE_FILES + 10
    for mtime, fname in files_with_time[:to_delete]:
        try:
            os.remove(os.path.join(CACHE_DIR, fname))
            logger.debug(f"[缓存清理] 删除过期文件: {fname}")
        except OSError:
            pass


def get_cache_stats() -> Dict[str, Any]:
    """获取缓存统计信息
    
    Returns:
        包含缓存文件数量、大小和命中率的字典
    """
    if not os.path.exists(CACHE_DIR):
        return {
            "count": 0, 
            "size_bytes": 0, 
            "size_human": "0 B",
            "hits": 0,
            "misses": 0,
            "saves": 0,
            "errors": 0,
            "hit_rate": "0.0%"
        }
    
    total_size = 0
    file_count = 0
    
    for f in os.listdir(CACHE_DIR):
        if f.endswith('.json'):
            file_path = os.path.join(CACHE_DIR, f)
            total_size += os.path.getsize(file_path)
            file_count += 1
    
    def format_size(size: float) -> str:
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
    
    total_requests = _cache_stats["hits"] + _cache_stats["misses"]
    hit_rate = (_cache_stats["hits"] / total_requests * 100) if total_requests > 0 else 0.0
    
    return {
        "count": file_count,
        "size_bytes": total_size,
        "size_human": format_size(total_size),
        "hits": _cache_stats["hits"],
        "misses": _cache_stats["misses"],
        "saves": _cache_stats["saves"],
        "errors": _cache_stats["errors"],
        "hit_rate": f"{hit_rate:.1f}%"
    }


def clean_expired_cache(cache_days: Optional[int] = None) -> int:
    """清理过期缓存
    
    Args:
        cache_days: 缓存有效期（天），默认使用配置值
    
    Returns:
        清理的文件数量
    """
    if not os.path.exists(CACHE_DIR):
        return 0
    
    effective_days = cache_days if cache_days is not None else LEARNING.get("cache_days", 7)
    cutoff_time = datetime.now().timestamp() - (effective_days * 86400)
    cleaned = 0
    
    for f in os.listdir(CACHE_DIR):
        if f.endswith('.json'):
            file_path = os.path.join(CACHE_DIR, f)
            if os.path.getmtime(file_path) < cutoff_time:
                try:
                    os.remove(file_path)
                    cleaned += 1
                except Exception as e:
                    logger.warning(f"删除缓存失败 {f}: {e}")
    
    if cleaned > 0:
        logger.info(f"清理过期缓存: {cleaned} 个文件")
    
    return cleaned
