#!/usr/bin/env python3
"""
Config Loader - 配置加载模块
支持 YAML 和 JSON 两种配置格式
"""

import os
import json
from typing import Dict, Any, Optional
from pathlib import Path


class ConfigLoader:
    """配置加载器"""
    
    _cache: Dict[str, Any] = {}
    
    @classmethod
    def load_yaml(cls, file_path: str) -> Dict[str, Any]:
        """加载 YAML 配置文件
        
        Args:
            file_path: 配置文件路径
        
        Returns:
            配置字典
        """
        try:
            import yaml
            with open(file_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except ImportError:
            raise ImportError("请安装 pyyaml: pip install pyyaml")
        except FileNotFoundError:
            raise FileNotFoundError(f"配置文件不存在: {file_path}")
        except yaml.YAMLError as e:
            raise ValueError(f"YAML 解析错误: {e}")
    
    @classmethod
    def load_json(cls, file_path: str) -> Dict[str, Any]:
        """加载 JSON 配置文件
        
        Args:
            file_path: 配置文件路径
        
        Returns:
            配置字典
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"配置文件不存在: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    @classmethod
    def load(cls, file_path: str, use_cache: bool = True) -> Dict[str, Any]:
        """智能加载配置文件（自动识别格式）
        
        Args:
            file_path: 配置文件路径
            use_cache: 是否使用缓存
        
        Returns:
            配置字典
        """
        if use_cache and file_path in cls._cache:
            return cls._cache[file_path]
        
        ext = Path(file_path).suffix.lower()
        
        if ext in ['.yaml', '.yml']:
            config = cls.load_yaml(file_path)
        elif ext == '.json':
            config = cls.load_json(file_path)
        else:
            raise ValueError(f"不支持的配置文件格式: {ext}")
        
        if use_cache:
            cls._cache[file_path] = config
        
        return config
    
    @classmethod
    def save_yaml(cls, file_path: str, data: Dict[str, Any]) -> None:
        """保存为 YAML 配置文件
        
        Args:
            file_path: 配置文件路径
            data: 要保存的数据
        """
        try:
            import yaml
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                yaml.safe_dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
        except ImportError:
            raise ImportError("请安装 pyyaml: pip install pyyaml")
    
    @classmethod
    def save_json(cls, file_path: str, data: Dict[str, Any], indent: int = 2) -> None:
        """保存为 JSON 配置文件
        
        Args:
            file_path: 配置文件路径
            data: 要保存的数据
            indent: 缩进空格数
        """
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
    
    @classmethod
    def save(cls, file_path: str, data: Dict[str, Any]) -> None:
        """智能保存配置文件（根据扩展名自动选择格式）
        
        Args:
            file_path: 配置文件路径
            data: 要保存的数据
        """
        ext = Path(file_path).suffix.lower()
        
        if ext in ['.yaml', '.yml']:
            cls.save_yaml(file_path, data)
        elif ext == '.json':
            cls.save_json(file_path, data)
        else:
            raise ValueError(f"不支持的配置文件格式: {ext}")
    
    @classmethod
    def clear_cache(cls):
        """清除缓存"""
        cls._cache.clear()
    
    @classmethod
    def get_cached(cls, file_path: str) -> Optional[Dict[str, Any]]:
        """获取缓存的配置"""
        return cls._cache.get(file_path)


def load_config(file_path: str, use_cache: bool = True) -> Dict[str, Any]:
    """便捷函数：加载配置文件"""
    return ConfigLoader.load(file_path, use_cache)


def save_config(file_path: str, data: Dict[str, Any]) -> None:
    """便捷函数：保存配置文件"""
    ConfigLoader.save(file_path, data)


if __name__ == "__main__":
    import tempfile
    
    print("=" * 60)
    print("Config Loader Test")
    print("=" * 60)
    
    test_config = {
        "llm": {
            "model": "qwen3.5-35b-a3b",
            "base_url": "http://localhost:1234/v1",
            "timeout": 600
        },
        "search": {
            "url": "http://localhost:18452",
            "max_results": 30
        },
        "features": {
            "cache_enabled": True,
            "retry_enabled": True
        }
    }
    
    yaml_file = os.path.join(tempfile.gettempdir(), "test_config.yaml")
    json_file = os.path.join(tempfile.gettempdir(), "test_config.json")
    
    print("\n1. Save YAML config...")
    ConfigLoader.save_yaml(yaml_file, test_config)
    print(f"   [OK] Saved to: {yaml_file}")
    
    print("\n2. Load YAML config...")
    loaded_yaml = ConfigLoader.load(yaml_file)
    print(f"   [OK] Model: {loaded_yaml['llm']['model']}")
    
    print("\n3. Save JSON config...")
    ConfigLoader.save_json(json_file, test_config)
    print(f"   [OK] Saved to: {json_file}")
    
    print("\n4. Load JSON config...")
    loaded_json = ConfigLoader.load(json_file)
    print(f"   [OK] URL: {loaded_json['search']['url']}")
    
    print("\n5. Smart load (auto-detect format)...")
    yaml_auto = ConfigLoader.load(yaml_file)
    json_auto = ConfigLoader.load(json_file)
    print(f"   [OK] YAML cached: {yaml_auto is ConfigLoader.get_cached(yaml_file)}")
    print(f"   [OK] JSON cached: {json_auto is ConfigLoader.get_cached(json_file)}")
    
    print("\n" + "=" * 60)
    print("Config Loader Test Passed!")
    print("=" * 60)
