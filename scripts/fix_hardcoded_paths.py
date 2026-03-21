#!/usr/bin/env python3
"""
Fix Hardcoded Paths - 修复硬编码路径 v4.2

将硬编码的 SKILL_DIR 替换为从 config 导入
"""

import os
import re


def fix_hardcoded_paths_in_file(filepath: str) -> int:
    """修复文件中的硬编码路径"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    
    if 'from config import PATHS
SKILL_DIR = PATHS["skill_dir"] in content:
        content = re.sub(
            r'SKILL_DIR = r["\'].*?["\']',
            'from config import PATHS\nSKILL_DIR = PATHS["skill_dir"]',
            content
        )
    elif 'SKILL_DIR = "' in content:
        content = re.sub(
            r'SKILL_DIR = ["\'].*?["\']',
            'from config import PATHS\nSKILL_DIR = PATHS["skill_dir"]',
            content
        )
    
    fixed = content != original
    
    if fixed:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
    
    return 1 if fixed else 0


def fix_paths_in_directory(directory: str) -> dict:
    """修复目录中所有文件"""
    results = {}
    
    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
        
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                try:
                    fixed = fix_hardcoded_paths_in_file(filepath)
                    if fixed:
                        results[file] = filepath
                except Exception as e:
                    print(f"Error processing {filepath}: {e}")
    
    return results


if __name__ == "__main__":
    SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
    
    print("=" * 60)
    print("Fix Hardcoded Paths v4.2")
    print("=" * 60)
    
    results = fix_paths_in_directory(SCRIPTS_DIR)
    
    print(f"\nFixed {len(results)} files with hardcoded paths:\n")
    
    for filename in sorted(results.keys()):
        print(f"  {filename}")
    
    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)
