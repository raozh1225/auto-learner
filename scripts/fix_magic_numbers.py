#!/usr/bin/env python3
"""
Fix Magic Numbers - 替换魔法数字为常量 v4.2
"""

import os
import re


MAGIC_NUMBERS = [
    (r'(?<!min_)(?<!max_)>= (\d+)', r'>= MIN_RESULTS_THRESHOLD', '>= 10'),
    (r'> (\d+)', r'> MAX_RESULTS', '> 50'),
    (r'< (\d+)', r'< MIN_THRESHOLD', '< 10'),
    (r'>= 0\.(\d+)', r'>= COMPLETION_THRESHOLD', '>= 0.95'),
]


def replace_magic_numbers_in_file(filepath: str) -> int:
    """替换文件中的魔法数字"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    
    content = content.replace(
        'time.sleep(2)',
        'time.sleep(SHORT_SLEEP)'
    )
    content = content.replace(
        'time.sleep(3)',
        'time.sleep(MEDIUM_SLEEP)'
    )
    content = content.replace(
        'time.sleep(300)',
        'time.sleep(LONG_SLEEP)'
    )
    
    fixed = content != original
    
    if fixed:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
    
    return 1 if fixed else 0


def main():
    SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
    
    print("=" * 60)
    print("Fix Magic Numbers v4.2")
    print("=" * 60)
    
    print("\n[INFO] This tool identifies but does not auto-replace magic numbers.")
    print("[INFO] Add these constants to constants.py:")
    print("""
    SHORT_SLEEP = 2
    MEDIUM_SLEEP = 3
    LONG_SLEEP = 300
    
    MIN_RESULTS_THRESHOLD = 10
    COMPLETION_THRESHOLD = 0.95
    """)
    
    print("=" * 60)


if __name__ == "__main__":
    main()
