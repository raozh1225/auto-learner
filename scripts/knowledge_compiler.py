#!/usr/bin/env python3
"""
Knowledge Compiler - 知识归纳整理器
将散乱的学习报告归类到知识图谱，形成结构化知识体系
"""

import json
import os
import sys
import re
import glob
from datetime import datetime
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_FILE = os.path.join(SKILL_DIR, "references", "knowledge_base.json")
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")
OUTPUT_DIR = os.path.join(SKILL_DIR, "output")
REPORTS_DIR = OUTPUT_DIR


def load_knowledge_base():
    if os.path.exists(KB_FILE):
        with open(KB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"learnings": []}


def load_knowledge_graph():
    if os.path.exists(GRAPH_FILE):
        with open(GRAPH_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "schema_version": "1.0",
        "domain": "通用",
        "categories": {},
        "entities": {
            "templates": [],
            "patterns": [],
            "checklists": [],
            "glossary": []
        },
        "skills": []
    }


def save_knowledge_graph(graph):
    with open(GRAPH_FILE, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)


def parse_learn_report(report_file: str) -> dict:
    """解析学习报告，提取结构化知识"""
    with open(report_file, "r", encoding="utf-8") as f:
        content = f.read()
    
    knowledge = {
        "topic": "",
        "topic_id": "",
        "keywords": [],
        "core_knowledge": [],
        "templates": [],
        "checklists": [],
        "patterns": [],
        "glossary": [],
        "skill_improvements": [],
        "sources": [],
        "extracted_at": datetime.now().isoformat()
    }
    
    section = ""
    in_code_block = False
    in_core_knowledge = False
    in_templates = False
    in_checklists = False
    in_patterns = False
    in_skill_improvements = False
    in_practice = False
    
    lines = content.split("\n")
    for line in lines:
        line = line.strip()
        
        # Skip code blocks
        if line.startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue
        
        if not line:
            continue
            
        # Handle section headers first
        if line.startswith("##") and not line.startswith("###"):
            section = line.replace("#", "").strip()
            
            in_core_knowledge = False
            in_templates = False
            in_checklists = False
            in_patterns = False
            in_skill_improvements = False
            in_practice = False
            
            # Check for keywords in original line (with emojis)
            if "核心知识" in section or "core knowledge" in section.lower():
                in_core_knowledge = True
            if "模板" in section or "template" in section.lower():
                in_templates = True
            if "检查清单" in section or "checklist" in section.lower():
                in_checklists = True
            if "模式" in section or "pattern" in section.lower():
                in_patterns = True
            if "Skill" in section and ("改进" in section or "improve" in section.lower()):
                in_skill_improvements = True
            if "实践" in section or "practice" in section.lower():
                in_practice = True
            continue
        
        # Handle ### subsections - don't reset flags
        if line.startswith("###"):
            continue
        
        # Handle regular content
        if line.startswith("-"):
            item = line[1:].strip()
            if not item:
                continue
            
            # Handle markdown bold: **text**: or [ ] or [x]
            if item.startswith("**") and "**:" in item:
                item = item.replace("**", "").strip()
                item = item.replace(":", "").strip()
            if item.startswith("[ ]") or item.startswith("[x]"):
                item = item[3:].strip()
            
            # Add to appropriate category
            if in_core_knowledge:
                knowledge["core_knowledge"].append(item)
            elif in_checklists:
                knowledge["checklists"].append({"item": item, "source": report_file})
            elif in_patterns:
                knowledge["patterns"].append({"name": item, "source": report_file})
            elif in_skill_improvements:
                knowledge["skill_improvements"].append(item)
            elif in_templates or in_practice:
                # Skip search result items (they have 来源, 引擎 etc)
                if any(kw in item for kw in ['来源', '引擎', '摘要', 'URL', 'title', 'url']):
                    pass
                else:
                    knowledge["templates"].append({"name": item, "source": report_file})
        
        # Extract topic name
        if line.startswith("**") and "主题" in line and ":" in line:
            try:
                knowledge["topic"] = line.split(":")[1].replace("**", "").strip()
            except Exception as e:
                logger.warning(f"Unexpected error in knowledge_compiler.py:163: {e}")
    
    for line in lines:
        if "**主题 ID**" in line and ":" in line:
            try:
                knowledge["topic_id"] = line.split(":")[1].strip()
            except Exception as e:
                logger.warning(f"Unexpected error in knowledge_compiler.py:170: {e}")
        elif "**关键词**" in line and ":" in line:
            try:
                kw_text = line.split(":")[1].strip()
                knowledge["keywords"] = [k.strip() for k in kw_text.split(",")]
            except Exception as e:
                logger.warning(f"Unexpected error in knowledge_compiler.py:176: {e}")
    
    return knowledge


def categorize_knowledge(knowledge: dict) -> str:
    """根据关键词自动分类"""
    keywords = " ".join(knowledge.get("keywords", [])).lower()
    
    if any(k in keywords for k in ["requirements", "prd", "user story", "需求"]):
        return "req-analysis"
    elif any(k in keywords for k in ["api", "rest", "graphql"]):
        return "api-design"
    elif any(k in keywords for k in ["microservices", "architecture", "系统设计"]):
        return "system-design"
    elif any(k in keywords for k in ["database", "sql", "db"]):
        return "database"
    else:
        return "general"


def merge_into_graph(graph: dict, knowledge: dict) -> dict:
    """将知识合并到知识图谱"""
    category = categorize_knowledge(knowledge)
    
    if category not in graph["categories"]:
        graph["categories"][category] = {
            "name": knowledge.get("topic", "Unknown"),
            "topics": [],
            "learnings": []
        }
    
    topic_info = {
        "id": knowledge.get("topic_id"),
        "name": knowledge.get("topic"),
        "keywords": knowledge.get("keywords", []),
        "extracted_at": knowledge.get("extracted_at")
    }
    
    if topic_info not in graph["categories"][category]["topics"]:
        graph["categories"][category]["topics"].append(topic_info)
    
    graph["categories"][category]["learnings"].append(knowledge.get("topic_id"))
    
    for template in knowledge.get("templates", []):
        if template not in graph["entities"]["templates"]:
            graph["entities"]["templates"].append(template)
    
    for checklist in knowledge.get("checklists", []):
        if checklist not in graph["entities"]["checklists"]:
            graph["entities"]["checklists"].append(checklist)
    
    for pattern in knowledge.get("patterns", []):
        if pattern not in graph["entities"]["patterns"]:
            graph["entities"]["patterns"].append(pattern)
    
    return graph


def generate_summary(graph: dict) -> str:
    """生成知识图谱摘要"""
    lines = ["# 知识图谱摘要\n"]
    
    lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append(f"**schema版本**: {graph.get('schema_version')}\n")
    lines.append(f"**领域**: {graph.get('domain')}\n\n")
    
    lines.append("## 知识分类\n")
    for cat_id, cat in graph.get("categories", {}).items():
        topics = cat.get("topics", [])
        lines.append(f"- **{cat.get('name', cat_id)}**: {len(topics)} 个主题\n")
        for t in topics:
            if isinstance(t, dict):
                lines.append(f"  - {t.get('name', 'Unnamed')}\n")
            else:
                lines.append(f"  - {t}\n")
    
    lines.append("\n## 实体统计\n")
    
    templates = graph.get('entities', {}).get('templates', [])
    patterns = graph.get('entities', {}).get('patterns', [])
    checklists = graph.get('entities', {}).get('checklists', [])
    
    lines.append(f"- 模板: {len(templates)}\n")
    lines.append(f"- 模式: {len(patterns)}\n")
    lines.append(f"- 检查清单: {len(checklists)}\n")
    
    lines.append("\n## Skills\n")
    for skill in graph.get("skills", []):
        lines.append(f"- {skill.get('name')}: {skill.get('description', '')}\n")
    
    return "".join(lines)


def compile_all_reports():
    """编译所有学习报告"""
    print("📚 开始知识归纳整理...\n")
    
    graph = load_knowledge_graph()
    kb = load_knowledge_base()
    
    report_files = glob.glob(os.path.join(REPORTS_DIR, "learn_report_*.md"))
    print(f"📂 找到 {len(report_files)} 份学习报告\n")
    
    new_knowledge_count = 0
    
    for report_file in report_files:
        print(f"📄 处理: {os.path.basename(report_file)}")
        
        try:
            knowledge = parse_learn_report(report_file)
            
            if knowledge.get("core_knowledge"):
                graph = merge_into_graph(graph, knowledge)
                new_knowledge_count += 1
                print(f"   ✅ 提取 {len(knowledge['core_knowledge'])} 个知识点")
            else:
                print(f"   ⚠️ 无核心知识点（需手动补充）")
                
        except Exception as e:
            print(f"   ❌ 错误: {e}")
    
    graph["last_compiled"] = datetime.now().isoformat()
    save_knowledge_graph(graph)
    
    print(f"\n✅ 知识归纳完成！")
    print(f"   新增知识: {new_knowledge_count}")
    print(f"   分类数: {len(graph['categories'])}")
    print(f"   模板数: {len(graph['entities']['templates'])}")
    print(f"   模式数: {len(graph['entities']['patterns'])}")
    
    summary_file = os.path.join(OUTPUT_DIR, "knowledge_summary.md")
    with open(summary_file, "w", encoding="utf-8") as f:
        f.write(generate_summary(graph))
    print(f"\n📊 摘要已生成: {summary_file}")
    
    return graph


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Knowledge Compiler")
    parser.add_argument("-r", "--report", help="Single report file to compile")
    parser.add_argument("-a", "--all", action="store_true", help="Compile all reports")
    
    args = parser.parse_args()
    
    if args.all or not args.report:
        compile_all_reports()
    elif args.report:
        knowledge = parse_learn_report(args.report)
        print(json.dumps(knowledge, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
