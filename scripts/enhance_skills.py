#!/usr/bin/env python3
"""
增强Skill脚本
将增强模板、检查清单集成到现有Skill中
"""
import os
import json
import shutil

from config import PATHS
SKILL_DIR = PATHS["skill_dir"]
SKILLS_DIR = r"C:\Users\Administrator\.openclaw-autoclaw\workspace\skills"
ENHANCED_TEMPLATE = os.path.join(SKILL_DIR, "templates", "需求分析增强模板.md")


def read_template():
    with open(ENHANCED_TEMPLATE, 'r', encoding='utf-8') as f:
        return f.read()


def enhance_skill(skill_name: str):
    """增强单个Skill"""
    
    skill_path = os.path.join(SKILLS_DIR, skill_name, "SKILL.md")
    if not os.path.exists(skill_path):
        print(f"  [-] Skill not found: {skill_name}")
        return False
    
    with open(skill_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 检查是否已增强
    if "需求分析增强模板" in content:
        print(f"  [=] Already enhanced, skip: {skill_name}")
        return True
    
    # 追加增强内容
    template = read_template()
    enhanced_content = content + "\n\n---\n\n" + template
    
    # 备份原文件
    backup_path = skill_path + ".backup"
    if not os.path.exists(backup_path):
        shutil.copy(skill_path, backup_path)
    
    with open(skill_path, 'w', encoding='utf-8') as f:
        f.write(enhanced_content)
    
    print(f"  [+] Enhanced: {skill_name}")
    return True


def main():
    import sys
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    
    print("""
============================================================
        Enhance Skills - Add Practical Templates
============================================================
    """)
    
    target_skills = [
        "req-analysis",      # Requirements Analysis
        "product-planning",  # Product Planning
    ]
    
    for skill in target_skills:
        print(f"\n[*] Enhancing {skill}...")
        enhance_skill(skill)
    
    print("""
============================================================
        Done!
============================================================
    """)


if __name__ == "__main__":
    main()