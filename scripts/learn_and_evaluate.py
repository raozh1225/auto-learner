#!/usr/bin/env python3
"""
DevOps 主题学习 + Skill 质量评估
1. 学习 DevOps 主题 (max_workers=3)
2. 生成 Skill
3. 评估 Skill 质量
"""

import json
import os
import sys
import subprocess
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

WORKSPACE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace"
SKILL_DIR = os.path.join(WORKSPACE, "auto-learner")
SKILLS_DIR = os.path.join(WORKSPACE, "skills")
OUTPUT_DIR = os.path.join(SKILL_DIR, "output")

MAX_WORKERS = 3


def run_command(cmd, cwd=None, timeout=None):
    """运行命令并返回结果
    
    Args:
        cmd: 命令（字符串会自动转换为列表）
        cwd: 工作目录
        timeout: 超时时间
    """
    try:
        if isinstance(cmd, str):
            cmd = cmd.split()
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=cwd or SKILL_DIR,
            timeout=timeout
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Timeout"
    except Exception as e:
        return -1, "", str(e)


def step1_learn_devops_topics():
    """Step 1: 学习 DevOps 主题"""
    print("\n" + "=" * 60)
    print("Step 1: 学习 DevOps 主题 (max_workers=3)")
    print("=" * 60)
    
    topics_file = os.path.join(SKILL_DIR, "references", "topics.json")
    
    with open(topics_file, 'r', encoding='utf-8') as f:
        topics_data = json.load(f)
    
    devops_topics = [t for t in topics_data.get('topics', []) 
                     if t.get('id', '').startswith('devops-')]
    
    print(f"找到 {len(devops_topics)} 个 DevOps 主题")
    
    # 运行增量学习
    cmd = f'python scripts/auto_pipeline.py --incremental -w {MAX_WORKERS} --generate-skill'
    print(f"\n执行: {cmd}")
    
    returncode, stdout, stderr = run_command(cmd, timeout=600)
    
    print(stdout)
    if stderr:
        print(f"stderr: {stderr[:500]}")
    
    return returncode == 0


def step2_generate_skill():
    """Step 2: 生成 DevOps Skill"""
    print("\n" + "=" * 60)
    print("Step 2: 生成 DevOps Skill")
    print("=" * 60)
    
    cmd = f'python scripts/skill_generator.py -d devops'
    print(f"\n执行: {cmd}")
    
    returncode, stdout, stderr = run_command(cmd, timeout=300)
    
    print(stdout)
    if stderr:
        print(f"stderr: {stderr[:500]}")
    
    return returncode == 0


def step3_evaluate_skills():
    """Step 3: 评估 Skill 质量"""
    print("\n" + "=" * 60)
    print("Step 3: 评估 Skill 质量")
    print("=" * 60)
    
    import re
    from glob import glob
    
    issues = []
    total_skills = 0
    passed_skills = 0
    
    skill_dirs = glob(os.path.join(SKILLS_DIR, "*", "SKILL.md"))
    total_skills = len(skill_dirs)
    
    print(f"\n评估 {total_skills} 个 Skills...")
    
    for skill_path in skill_dirs:
        skill_dir = os.path.dirname(skill_path)
        skill_name = os.path.basename(skill_dir)
        
        with open(skill_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        skill_issues = []
        score = 100
        
        required_sections = ["概述", "能力", "最佳实践", "工作流", "模板库", "检查清单"]
        missing = [s for s in required_sections if s not in content]
        if missing:
            skill_issues.append(f"缺少章节: {', '.join(missing)}")
            score -= 10 * len(missing)
        
        placeholders = [r'步骤\d+', r'待定', r'TODO', r'TBD', r'暂无', r'示例\d+', r'模板\d+', r'模式\d+', r'第\d+步']
        for p in placeholders:
            if re.search(p, content):
                skill_issues.append(f"占位符: {p}")
                score -= 5
        
        llm_patterns = [r'The user wants', r'Extract', r'extract', r'分析此', r'将以下', r'请提取']
        for p in llm_patterns:
            if re.search(p, content):
                skill_issues.append(f"LLM污染: {p}")
                score -= 10
        
        if "暂无检查清单" in content:
            skill_issues.append("缺少检查清单")
            score -= 10
        
        template_count = len(re.findall(r'\*\*[^\*]+模板\*\*', content))
        template_count += len(re.findall(r'^- [^\n]+模板', content, re.MULTILINE))
        if template_count < 3:
            skill_issues.append(f"模板不足: {template_count}")
            score -= 10
        
        workflow_steps = len(re.findall(r'### \d+\.', content))
        if workflow_steps < 3:
            skill_issues.append(f"工作流不足: {workflow_steps}")
            score -= 10
        
        practices = re.findall(r'^- .+', content, re.MULTILINE)
        if len(practices) < 3:
            skill_issues.append(f"最佳实践不足: {len(practices)}")
            score -= 10
        
        score = max(0, score)
        status = "✅ PASS" if score >= 80 else "❌ FAIL"
        
        if score >= 80:
            passed_skills += 1
        
        issues.append({
            "skill": skill_name,
            "score": score,
            "status": status,
            "issues": skill_issues
        })
        
        print(f"\n{status} {skill_name}: {score}/100")
        if skill_issues:
            for iss in skill_issues[:3]:
                print(f"   - {iss}")
    
    avg_score = sum(i["score"] for i in issues) / len(issues) if issues else 0
    pass_rate = (passed_skills / total_skills * 100) if total_skills > 0 else 0
    
    print("\n" + "=" * 60)
    print("评估汇总")
    print("=" * 60)
    print(f"总 Skills: {total_skills}")
    print(f"通过: {passed_skills} ({pass_rate:.1f}%)")
    print(f"平均分: {avg_score:.1f}/100")
    
    report = {
        "timestamp": datetime.now().isoformat(),
        "total_skills": total_skills,
        "passed_skills": passed_skills,
        "pass_rate": pass_rate,
        "average_score": avg_score,
        "skills": issues
    }
    
    report_file = os.path.join(OUTPUT_DIR, "skill_quality_report.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"\n报告已保存: {report_file}")
    
    return report


def main():
    print("=" * 60)
    print("DevOps 主题学习 + Skill 质量评估")
    print(f"LLM 线程数: {MAX_WORKERS}")
    print("=" * 60)
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    success = True
    
    if not step1_learn_devops_topics():
        print("\n⚠️ Step 1 学习失败，继续执行后续步骤...")
        success = False
    
    if not step2_generate_skill():
        print("\n⚠️ Step 2 生成 Skill 失败，继续执行后续步骤...")
        success = False
    
    report = step3_evaluate_skills()
    
    print("\n" + "=" * 60)
    print("全部完成!")
    print("=" * 60)
    
    return report


if __name__ == "__main__":
    main()
