#!/usr/bin/env python3
"""
Fix Empty Excepts - 修复空异常捕获工具 v4.2

将所有空 except: 替换为有意义的错误处理
"""

import os
import re


EMPTY_EXCEPT_PATTERNS = [
    (r'except:\s*\n\s*pass', 'except Exception as e:\n            logger.warning(f"Unexpected error: {e}")'),
]


def fix_empty_except_in_file(filepath: str) -> int:
    """修复文件中的空异常捕获"""
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    fixed_count = 0
    new_lines = []
    
    i = 0
    while i < len(lines):
        line = lines[i]
        
        if re.match(r'\s*except:\s*$', line):
            indent = len(line) - len(line.lstrip())
            
            next_line = lines[i + 1] if i + 1 < len(lines) else ""
            
            if next_line.strip() == 'pass':
                next_next_line = lines[i + 2] if i + 2 < len(lines) else ""
                
                if re.match(r'\s*except.*:', next_next_line):
                    new_lines.append(line)
                    i += 1
                    continue
                
                new_lines.append(' ' * indent + 'except Exception as e:\n')
                new_lines.append(' ' * (indent + 4) + f'logger.warning(f"Unexpected error in {os.path.basename(filepath)}:{i+1}: {{e}}")\n')
                fixed_count += 1
                i += 2
                continue
        
        new_lines.append(line)
        i += 1
    
    if fixed_count > 0:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.writelines(new_lines)
    
    return fixed_count


def fix_empty_except_in_directory(directory: str, extensions: list = ['.py']) -> dict:
    """修复目录中所有文件的空异常捕获"""
    results = {}
    
    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
        
        for file in files:
            if any(file.endswith(ext) for ext in extensions):
                filepath = os.path.join(root, file)
                try:
                    fixed = fix_empty_except_in_file(filepath)
                    if fixed > 0:
                        results[file] = fixed
                except Exception as e:
                    print(f"Error processing {filepath}: {e}")
    
    return results


if __name__ == "__main__":
    import sys
    
    SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
    
    print("=" * 60)
    print("Fix Empty Excepts v4.2")
    print("=" * 60)
    
    results = fix_empty_except_in_directory(SCRIPTS_DIR)
    
    total_fixed = sum(results.values())
    
    print(f"\nFixed {total_fixed} empty except blocks in {len(results)} files:\n")
    
    for filename, count in sorted(results.items()):
        print(f"  {filename}: {count} fixed")
    
    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)
