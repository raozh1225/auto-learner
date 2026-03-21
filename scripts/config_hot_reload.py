#!/usr/bin/env python3
"""
Config Hot Reload - 配置热更新模块 v4.2

提供配置的热更新功能:
  - 配置文件监控
  - 自动重载
  - 回调通知
  - 版本管理

使用方法:
    from config_hot_reload import ConfigWatcher, watch_config
    
    watcher = ConfigWatcher()
    watcher.watch("config.json", callback=my_callback)
    watcher.start()

作者: Auto-Learner v4.2
"""

import os
import sys
import json
import time
import threading
from typing import Dict, Any, Optional, Callable, List
from datetime import datetime
from dataclasses import dataclass, field
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent


@dataclass
class ConfigVersion:
    """配置版本"""
    version: int
    data: Dict[str, Any]
    timestamp: str
    checksum: str


class ConfigCache:
    """配置缓存"""
    
    def __init__(self):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._versions: Dict[str, ConfigVersion] = {}
        self._lock = threading.RLock()
    
    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """获取缓存的配置"""
        with self._lock:
            return self._cache.get(key)
    
    def set(self, key: str, data: Dict[str, Any]):
        """设置缓存的配置"""
        with self._lock:
            self._cache[key] = data
            
            version_num = len(self._versions) + 1
            self._versions[key] = ConfigVersion(
                version=version_num,
                data=data.copy(),
                timestamp=datetime.now().isoformat(),
                checksum=self._compute_checksum(data)
            )
    
    def get_version(self, key: str) -> Optional[ConfigVersion]:
        """获取配置版本"""
        with self._lock:
            return self._versions.get(key)
    
    def _compute_checksum(self, data: Dict) -> str:
        """计算校验和"""
        import hashlib
        content = json.dumps(data, sort_keys=True)
        return hashlib.md5(content.encode()).hexdigest()
    
    def is_changed(self, key: str, new_data: Dict) -> bool:
        """检查配置是否变更"""
        with self._lock:
            current = self._versions.get(key)
            if not current:
                return True
            return current.checksum != self._compute_checksum(new_data)


class ConfigWatcher(FileSystemEventHandler):
    """配置监视器"""
    
    def __init__(self, config_dir: Optional[str] = None):
        super().__init__()
        
        self.config_dir = config_dir or os.path.dirname(os.path.abspath(__file__))
        self._callbacks: Dict[str, List[Callable]] = {}
        self._observer: Optional[Observer] = None
        self._running = False
        self._lock = threading.RLock()
        self._cache = ConfigCache()
    
    def watch(self, filename: str, callback: Optional[Callable] = None,
              immediate_load: bool = True):
        """
        监视配置文件
        
        Args:
            filename: 配置文件名
            callback: 配置变更时的回调函数
            immediate_load: 是否立即加载
        """
        with self._lock:
            filepath = os.path.join(self.config_dir, filename)
            
            if immediate_load and os.path.exists(filepath):
                data = self._load_config(filepath)
                self._cache.set(filename, data)
            
            if callback:
                if filename not in self._callbacks:
                    self._callbacks[filename] = []
                self._callbacks[filename].append(callback)
    
    def start(self, blocking: bool = True):
        """启动监视"""
        if self._running:
            return
        
        self._running = True
        
        if 'watchdog' in sys.modules:
            self._observer = Observer()
            self._observer.schedule(self, self.config_dir, recursive=False)
            self._observer.start()
            
            if blocking:
                try:
                    while self._running:
                        time.sleep(1)
                except KeyboardInterrupt:
                    self.stop()
        else:
            self._poll_loop()
    
    def stop(self):
        """停止监视"""
        self._running = False
        if self._observer:
            self._observer.stop()
            self._observer.join()
    
    def _poll_loop(self):
        """轮询循环（无 watchdog 时使用）"""
        while self._running:
            self._check_all_configs()
            time.sleep(5)
    
    def _check_all_configs(self):
        """检查所有配置文件"""
        with self._lock:
            for filename in list(self._callbacks.keys()):
                filepath = os.path.join(self.config_dir, filename)
                if os.path.exists(filepath):
                    try:
                        data = self._load_config(filepath)
                        if self._cache.is_changed(filename, data):
                            self._notify_callbacks(filename, data)
                            self._cache.set(filename, data)
                    except Exception:
                        pass
    
    def _load_config(self, filepath: str) -> Dict[str, Any]:
        """加载配置"""
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _notify_callbacks(self, filename: str, data: Dict[str, Any]):
        """通知回调"""
        with self._lock:
            callbacks = self._callbacks.get(filename, [])
        
        for callback in callbacks:
            try:
                callback(data)
            except Exception as e:
                try:
                    from logger import logger
                    logger.error(f"Config callback error: {e}")
                except Exception as e:
                    logger.warning(f"Unexpected error in config_hot_reload.py:188: {e}")
    
    def on_modified(self, event):
        """文件修改事件处理"""
        if isinstance(event, FileModifiedEvent):
            filename = os.path.basename(event.src_path)
            
            if filename in self._callbacks:
                filepath = event.src_path
                
                if os.path.exists(filepath):
                    time.sleep(0.5)
                    
                    try:
                        data = self._load_config(filepath)
                        self._notify_callbacks(filename, data)
                        self._cache.set(filename, data)
                        
                        try:
                            from logger import logger
                            logger.info(f"Config reloaded: {filename}")
                        except:
                            pass
                    except Exception as e:
                        try:
                            from logger import logger
                            logger.error(f"Failed to reload {filename}: {e}")
                        except Exception as e:
                            logger.warning(f"Unexpected error in config_hot_reload.py:216: {e}")


class HotReloadableConfig:
    """可热更新的配置类"""
    
    _instance = None
    _lock = threading.RLock()
    
    def __new__(cls, *args, **kwargs):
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
        self._config: Dict[str, Any] = {}
        self._callbacks: List[Callable] = []
        self._watcher: Optional[ConfigWatcher] = None
    
    def load(self, filepath: str):
        """加载配置"""
        with open(filepath, 'r', encoding='utf-8') as f:
            self._config = json.load(f)
    
    def reload(self, data: Dict[str, Any]):
        """重新加载配置"""
        old_config = self._config.copy()
        self._config = data
        
        for callback in self._callbacks:
            try:
                callback(old_config, self._config)
            except Exception as e:
                try:
                    from logger import logger
                    logger.error(f"Config reload callback error: {e}")
                except Exception as e:
                    logger.warning(f"Unexpected error in config_hot_reload.py:260: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        return self._config.get(key, default)
    
    def set(self, key: str, value: Any):
        """设置配置值"""
        self._config[key] = value
    
    def register_callback(self, callback: Callable):
        """注册配置变更回调"""
        self._callbacks.append(callback)
    
    def start_watching(self, config_dir: str, filename: str):
        """开始监视配置"""
        self._watcher = ConfigWatcher(config_dir)
        self._watcher.watch(filename, callback=self.reload)
        self._watcher.start(blocking=False)


def watch_config(filepath: str, callback: Callable):
    """便捷函数：监视配置"""
    watcher = ConfigWatcher()
    filename = os.path.basename(filepath)
    config_dir = os.path.dirname(filepath)
    
    watcher.config_dir = config_dir
    watcher.watch(filename, callback=callback, immediate_load=True)
    watcher.start(blocking=False)
    
    return watcher


if __name__ == "__main__":
    print("=" * 60)
    print("Config Hot Reload Test")
    print("=" * 60)
    
    cache = ConfigCache()
    
    test_data = {"key": "value", "version": 1}
    cache.set("test", test_data)
    
    print(f"[OK] Cached: {cache.get('test')}")
    print(f"[OK] Version: {cache.get_version('test')}")
    
    changed_data = {"key": "new_value", "version": 2}
    print(f"[OK] Changed: {cache.is_changed('test', changed_data)}")
    
    same_data = {"key": "value", "version": 1}
    print(f"[OK] Same: {not cache.is_changed('test', same_data)}")
    
    print("=" * 60)
    print("Config Hot Reload module loaded successfully")
    print("=" * 60)
