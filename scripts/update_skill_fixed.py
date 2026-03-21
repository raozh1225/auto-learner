#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8')

"""
Skill Updater Fixed - Skill 更新器（修复版）
根据学习成果自动更新目标 Skill
"""

import json
import os
import re
import glob
from datetime import datetime
from pathlib import Path

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE = os.path.dirname(os.path.dirname(SKILL_DIR))


def find_skill(skill_name: str) -> str:
    """查找目标 Skill 路径"""
    skill_base = os.path.join(WORKSPACE, skill_name)
    if os.path.exists(skill_base):
        return skill_base
    
    pattern = os.path.join(WORKSPACE, "**", skill_name)
    matches = glob.glob(pattern, recursive=True)
    if matches:
        return matches[0]
    
    pattern = os.path.join(WORKSPACE, "**", "SKILL.md")
    for skill_md in glob.glob(pattern, recursive=True):
        if skill_name.lower() in skill_md.lower():
            return os.path.dirname(skill_md)
    
    raise FileNotFoundError("Skill '{}' not found".format(skill_name))


def parse_learn_report(report_file: str) -> dict:
    """解析学习报告，提取关键信息"""
    with open(report_file, "r", encoding="utf-8") as f:
        content = f.read()
    
    extracted = {
        "topic": "",
        "keywords": [],
        "core_knowledge": [],
        "practice_suggestions": [],
        "improvement_suggestions": [],
        "sources": []
    }
    
    lines = content.split("\n")
    current_section = ""
    
    for line in lines:
        line = line.strip()
        if line.startswith("## "):
            current_section = line[3:]
        elif line.startswith("### "):
            current_section = line[4:]
        
        if current_section == "主题":
            extracted["topic"] = line.replace("**", "").strip()
        elif "关键词" in current_section and line.startswith("-"):
            keyword = line.replace("-", "").strip()
            if keyword:
                extracted["keywords"].append(keyword)
        elif "核心知识" in current_section and line.startswith("-"):
            knowledge = line.replace("-", "").strip()
            if knowledge:
                extracted["core_knowledge"].append(knowledge)
        elif "实践建议" in current_section and line.startswith("-"):
            suggestion = line.replace("-", "").strip()
            if suggestion:
                extracted["practice_suggestions"].append(suggestion)
        elif "改进建议" in current_section and line.startswith("-"):
            improvement = line.replace("-", "").strip()
            if improvement:
                extracted["improvement_suggestions"].append(improvement)
        elif line.startswith("**来源**") or "来源" in current_section:
            pass
    
    return extracted


def generate_update_prompt(learned: dict, target_skill_path: str) -> str:
    """生成 Skill 更新 Prompt"""
    topic = learned.get("topic", "Unknown")
    keywords = ", ".join(learned.get("keywords", [])[:5])
    knowledge = "\n".join(["- " + k for k in learned.get("core_knowledge", [])[:5]])
    improvements = "\n".join(["- " + i for i in learned.get("improvement_suggestions", [])[:3]])
    
    skill_name = os.path.basename(target_skill_path)
    
    return """## Skill 更新任务

### 目标 Skill
""" + skill_name + """

### 学习主题
""" + topic + """

### 关键词
""" + keywords + """

### 提取的核心知识
""" + knowledge + """

### 改进建议
""" + improvements + """

### 任务
1. 读取目标 Skill 的 SKILL.md 文件
2. 分析学习到的知识，确定可以融入的内容
3. 更新 SKILL.md，添加：
   - 新增功能/能力（如果适用）
   - 最佳实践补充
   - 检查清单或模板
4. 保持 SKILL.md 简洁，冗余信息放到 references/ 目录

### 注意
- 只做增量更新，不删除原有内容
- 如果有冲突，以新学习的内容为准
- 更新后汇报具体修改内容
"""


def update_skill(learn_report: str, target_skill: str) -> str:
    """执行 Skill 更新"""
    target_path = find_skill(target_skill)
    skill_md = os.path.join(target_path, "SKILL.md")
    
    if not os.path.exists(skill_md):
        return "Error: Skill file not found: " + skill_md
    
    learned = parse_learn_report(learn_report)
    prompt = generate_update_prompt(learned, target_path)
    
    update_file = os.path.join(SKILL_DIR, "output", "skill_update_prompt_" + datetime.now().strftime('%Y%m%d') + ".md")
    os.makedirs(os.path.dirname(update_file), exist_ok=True)
    
    with open(update_file, "w", encoding="utf-8") as f:
        f.write("# Skill 更新 - " + learned.get('topic', target_skill) + "\n\n")
        f.write("目标 Skill: " + target_skill + "\n")
        f.write("Skill 路径：" + target_path + "\n\n")
        f.write(prompt)
    
    return "Success: Update prompt generated at: " + update_file + "\nSkill path: " + target_path


def record_learning(learn_report: str, topic_id: str):
    """记录学习历史到知识库"""
    kb_file = os.path.join(SKILL_DIR, "references", "knowledge_base.json")
    
    kb = {"learnings": [], "last_updated": ""}
    if os.path.exists(kb_file):
        with open(kb_file, "r", encoding="utf-8") as f:
            kb = json.load(f)
    
    learned = parse_learn_report(learn_report)
    learned["topic_id"] = topic_id
    learned["learned_at"] = datetime.now().isoformat()
    
    kb["learnings"].append(learned)
    kb["last_updated"] = datetime.now().isoformat()
    
    with open(kb_file, "w", encoding="utf-8") as f:
        json.dump(kb, f, indent=2, ensure_ascii=False)
    
    print("Learning recorded to knowledge base")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Skill Updater")
    parser.add_argument("-r", "--report", required=True, help="Learn report file")
    parser.add_argument("-s", "--skill", required=True, help="Target skill name")
    parser.add_argument("--topic-id", help="Topic ID for tracking")
    
    args = parser.parse_args()
    
    result = update_skill(args.report, args.skill)
    print(result)
    
    if args.topic_id:
        record_learning(args.report, args.topic_id)


if __name__ == "__main__":
    main()
