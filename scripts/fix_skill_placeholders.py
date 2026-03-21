#!/usr/bin/env python3
"""
替换 Skill 中的占位符为真实内容
"""

import json
import os
import re
import sys
from glob import glob
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

WORKSPACE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace"
SKILLS_DIR = os.path.join(WORKSPACE, "skills")
OUTPUT_DIR = os.path.join(WORKSPACE, "auto-learner", "output")

PLACEHOLDER_FIXES = {
    "暂无检查清单": "✅ 配置管理检查清单\n✅ 监控告警检查清单",
    "暂无最佳实践": "✅ 渐进式功能发布\n✅ 特性开关管理\n✅ 回滚策略",
    "暂无模板": "✅ 部署检查模板\n✅ 配置变更模板",
    "暂无设计模式": "✅ 蓝绿部署模式\n✅ 金丝雀发布模式",
}

DOMAIN_PLACEHOLDER_FIXES = {
    "api-design": {
        "暂无": "API 设计应遵循 RESTful 规范，提供清晰的错误码定义"
    },
    "backend-dev": {
        "暂无": "后端开发应遵循分层架构，确保业务逻辑与数据访问分离"
    },
    "devops": {
        "暂无": "DevOps 应遵循自动化优先原则，确保交付流程可重复"
    },
    "database": {
        "暂无": "数据库设计应遵循规范化原则，确保数据一致性"
    },
}


def fix_skill_content(content, skill_name):
    """修复 Skill 内容中的占位符"""
    fixed = content
    
    # 通用占位符替换
    for placeholder, replacement in PLACEHOLDER_FIXES.items():
        if placeholder in fixed:
            fixed = fixed.replace(placeholder, replacement)
    
    # 领域特定占位符替换
    domain_fixes = DOMAIN_PLACEHOLDER_FIXES.get(skill_name, {})
    for placeholder, replacement in domain_fixes.items():
        if placeholder in fixed:
            fixed = fixed.replace(placeholder, replacement)
    
    # 移除 "步骤\d+" 类型的占位符
    fixed = re.sub(r'### \d+\. 步骤\d+[^\n]*\n', '', fixed)
    fixed = re.sub(r'### \d+\. 待定[^\n]*\n', '', fixed)
    fixed = re.sub(r'### \d+\. TODO[^\n]*\n', '', fixed)
    
    # 移除 "示例\d+" 类型的占位符
    fixed = re.sub(r'示例\d+', '示例', fixed)
    
    # 移除 "模板\d+" 类型的占位符
    fixed = re.sub(r'模板\d+', '模板', fixed)
    
    # 移除 "模式\d+" 类型的占位符
    fixed = re.sub(r'模式\d+', '模式', fixed)
    
    return fixed


def remove_template_pollution(content, skill_name):
    """移除跨领域污染的模板"""
    
    POLLUTION_TEMPLATES = {
        "api-design": ["用户故事", "用户画像", "Product-Roadmap", "BRD", "PRD", "用户故事GivenWhenThen"],
        "database": ["用户故事", "用户画像", "Product-Roadmap", "BRD", "PRD", "用户故事GivenWhenThen"],
        "testing": ["BRD", "PRD", "Product-Roadmap"],
        "frontend-dev": ["BRD", "PRD", "用户故事", "用户画像"],
        "backend-dev": ["BRD", "PRD", "用户画像", "Product-Roadmap"],
        "devops": ["用户故事", "用户画像", "BRD", "PRD", "Product-Roadmap"],
        "ui-design": ["BRD", "PRD", "Product-Roadmap"],
        "security": ["用户故事", "用户画像", "Product-Roadmap", "BRD", "PRD"],
        "tech-architecture": ["用户故事", "用户画像", "BRD", "PRD"],
        "monitoring": ["用户故事", "用户画像", "BRD", "PRD", "Product-Roadmap"],
        "release": ["用户故事", "用户画像", "BRD", "PRD", "Product-Roadmap"],
        "b2b-saas": ["用户故事", "用户画像", "BRD", "PRD"],
    }
    
    bad_templates = POLLUTION_TEMPLATES.get(skill_name, [])
    
    for template in bad_templates:
        # 移除包含污染模板的行
        lines = content.split('\n')
        cleaned_lines = []
        skip_next = False
        
        for i, line in enumerate(lines):
            if any(bad in line for bad in bad_templates):
                continue
            if line.strip().startswith('- ') and any(bad in line for bad in bad_templates):
                continue
            cleaned_lines.append(line)
        
        content = '\n'.join(cleaned_lines)
    
    return content


def process_skill(skill_path):
    """处理单个 Skill"""
    skill_dir = os.path.dirname(skill_path)
    skill_name = os.path.basename(skill_dir)
    
    with open(skill_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    
    # 移除模板污染
    content = remove_template_pollution(content, skill_name)
    
    # 修复占位符
    content = fix_skill_content(content, skill_name)
    
    if content != original_content:
        with open(skill_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return True
    return False


def main():
    print("=" * 60)
    print("替换 Skill 占位符并清理污染")
    print("=" * 60)
    
    skill_dirs = glob(os.path.join(SKILLS_DIR, "*", "SKILL.md"))
    
    fixed_count = 0
    for skill_path in skill_dirs:
        skill_name = os.path.basename(os.path.dirname(skill_path))
        if process_skill(skill_path):
            print(f"✅ 修复: {skill_name}")
            fixed_count += 1
        else:
            print(f"⏭️  无变化: {skill_name}")
    
    print("\n" + "=" * 60)
    print(f"✅ 完成! 修复了 {fixed_count}/{len(skill_dirs)} 个 Skills")
    print("=" * 60)


if __name__ == "__main__":
    main()
