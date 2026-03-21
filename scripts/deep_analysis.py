#!/usr/bin/env python3
"""
深度分析报告：Auto-Learner Skills 端到端能力评估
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

from config import PATHS
WORKSPACE = PATHS.get("workspace", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILLS_DIR = os.path.join(WORKSPACE, "skills")
OUTPUT_DIR = PATHS.get("output_dir", "output")

# 复杂测试场景：创建一个免费的影视网站
VIDEO_SITE_SCENARIO = {
    "id": "video-streaming-website",
    "name": "免费影视网站",
    "requirement": "创建一个免费的影视网站，包含以下功能：\n1. 用户系统：注册、登录、会员体系\n2. 影视内容：电影、电视剧、综艺、动漫分类\n3. 搜索推荐：关键词搜索、智能推荐、排行榜\n4. 播放器：在线播放、清晰度切换、倍速播放、弹幕\n5. 播放记录：历史记录、追剧列表、收藏夹\n6. 社交功能：评论、评分、分享\n7. 内容管理：爬虫采集、标签系统、审核机制\n8. 商业模式：广告系统、VIP会员、付费点播\n9. 技术架构：CDN加速、负载均衡、高可用设计\n10. 合规要求：版权合规、内容审核、青少年保护",
    "phases": [
        "产品规划",
        "需求分析", 
        "技术架构",
        "数据库设计",
        "API设计",
        "后端开发",
        "前端开发",
        "UI设计",
        "测试",
        "安全测试",
        "监控运维",
        "发布管理",
        "DevOps部署"
    ],
    "expected_skills": [
        "product-planning",
        "req-analysis",
        "tech-architecture",
        "database",
        "api-design",
        "backend-dev",
        "frontend-dev",
        "ui-design",
        "testing",
        "security",
        "monitoring",
        "release",
        "devops"
    ],
    "technical_challenges": [
        "大规模视频存储与CDN分发",
        "高并发直播/点播架构",
        "分布式爬虫系统设计",
        "实时弹幕系统",
        "内容推荐算法",
        "版权内容合规",
        "广告投放系统"
    ]
}


def load_all_skills():
    """加载所有 Skills"""
    skills = {}
    skill_dirs = glob(os.path.join(SKILLS_DIR, "*", "SKILL.md"))
    
    for skill_path in skill_dirs:
        skill_name = os.path.basename(os.path.dirname(skill_path))
        with open(skill_path, 'r', encoding='utf-8') as f:
            content = f.read()
        skills[skill_name] = content
    
    return skills


def extract_detailed_capabilities(content):
    """提取详细能力"""
    if not content:
        return {}
    
    capabilities = {
        "templates": [],
        "practices": [],
        "checklists": [],
        "workflows": [],
        "concepts": [],
        "has_workflow": False
    }
    
    # 提取工作流
    if '## 工作流' in content:
        capabilities["has_workflow"] = True
        workflow_match = re.search(r'## 工作流\n(.*?)(?=\n## |\Z)', content, re.DOTALL)
        if workflow_match:
            workflows = re.findall(r'### \d+\.\s*(.+?)(?:\n|$)', workflow_match.group(1))
            capabilities["workflows"] = workflows
    
    # 提取模板
    templates = re.findall(r'\*\*([^\*]+模板)\*\*', content)
    for line in content.split('\n'):
        if '模板' in line and line.strip().startswith('-'):
            if '**' in line:
                matches = re.findall(r'\*\*([^\*]+模板)\*\*', line)
                templates.extend(matches)
    capabilities["templates"] = list(set(templates))
    
    # 提取最佳实践
    if '## 最佳实践' in content:
        section_start = content.find('## 最佳实践')
        section_end = content.find('\n## ', section_start + 1)
        if section_end == -1:
            section_end = len(content)
        practices_section = content[section_start:section_end]
        practices = [line.strip().lstrip('- ').lstrip('* ') for line in practices_section.split('\n') 
                   if line.strip().startswith('-') or line.strip().startswith('*')]
        capabilities["practices"] = practices
    
    # 提取检查清单
    if '## 检查清单' in content:
        section_start = content.find('## 检查清单')
        section_end = content.find('\n## ', section_start + 1)
        if section_end == -1:
            section_end = len(content)
        checklist_section = content[section_start:section_end]
        checklists = re.findall(r'[-🔴🟡🟢✅] (.+)', checklist_section)
        capabilities["checklists"] = checklists
    
    # 提取核心概念
    if '## 概述' in content:
        concept_match = re.search(r'## 概述\n(.*?)(?=\n## |\Z)', content, re.DOTALL)
        if concept_match:
            concepts = re.findall(r'[^\s,，]+', concept_match.group(1))
            capabilities["concepts"] = concepts[:20]
    
    return capabilities


def analyze_gap(skill_name, content, requirements):
    """分析单个 Skill 与需求的差距"""
    caps = extract_detailed_capabilities(content)
    
    gaps = []
    scores = {"templates": 0, "practices": 0, "checklists": 0, "workflows": 0}
    
    # 模板评分
    if len(caps.get("templates", [])) >= 10:
        scores["templates"] = 100
    elif len(caps.get("templates", [])) >= 5:
        scores["templates"] = 70
    elif len(caps.get("templates", [])) >= 1:
        scores["templates"] = 40
    else:
        gaps.append("缺少模板")
    
    # 最佳实践评分
    if len(caps.get("practices", [])) >= 15:
        scores["practices"] = 100
    elif len(caps.get("practices", [])) >= 10:
        scores["practices"] = 70
    elif len(caps.get("practices", [])) >= 5:
        scores["practices"] = 40
    else:
        gaps.append("最佳实践不足")
    
    # 检查清单评分
    if len(caps.get("checklists", [])) >= 10:
        scores["checklists"] = 100
    elif len(caps.get("checklists", [])) >= 5:
        scores["checklists"] = 70
    else:
        gaps.append("检查清单不足")
    
    # 工作流评分
    if caps.get("has_workflow"):
        scores["workflows"] = 100
    else:
        gaps.append("缺少工作流")
    
    overall_score = sum(scores.values()) / 4
    
    return {
        "skill": skill_name,
        "scores": scores,
        "overall_score": overall_score,
        "gaps": gaps,
        "template_count": len(caps.get("templates", [])),
        "practice_count": len(caps.get("practices", [])),
        "checklist_count": len(caps.get("checklists", [])),
        "workflow_count": len(caps.get("workflows", []))
    }


def generate_analysis_report():
    """生成深度分析报告"""
    print("="*70)
    print("Auto-Learner Skills 深度分析报告")
    print("="*70)
    
    skills = load_all_skills()
    scenario = VIDEO_SITE_SCENARIO
    
    print(f"\n📋 测试场景: {scenario['name']}")
    print(f"📝 需求: {scenario['requirement'][:100]}...")
    print(f"🎯 预期覆盖: {len(scenario['expected_skills'])} 个 Skills")
    
    results = []
    covered_skills = []
    missing_skills = []
    
    print("\n" + "-"*70)
    print("详细能力分析")
    print("-"*70)
    
    for skill_name in scenario['expected_skills']:
        if skill_name in skills:
            content = skills[skill_name]
            analysis = analyze_gap(skill_name, content, scenario['requirement'])
            results.append(analysis)
            covered_skills.append(skill_name)
            
            status = "✅" if analysis['overall_score'] >= 60 else "⚠️"
            print(f"\n{status} {skill_name:20} 得分: {analysis['overall_score']:.0f}/100")
            print(f"   模板: {analysis['template_count']:3} | 实践: {analysis['practice_count']:3} | 检查: {analysis['checklist_count']:2} | 工作流: {analysis['workflow_count']}")
            if analysis['gaps']:
                print(f"   缺口: {', '.join(analysis['gaps'])}")
        else:
            missing_skills.append(skill_name)
            print(f"\n❌ {skill_name:20} - Skill 不存在")
    
    # 计算总体得分
    if results:
        avg_score = sum(r['overall_score'] for r in results) / len(results)
        template_avg = sum(r['template_count'] for r in results) / len(results)
        practice_avg = sum(r['practice_count'] for r in results) / len(results)
        checklist_avg = sum(r['checklist_count'] for r in results) / len(results)
    
    # 输出汇总
    print("\n" + "="*70)
    print("汇总分析")
    print("="*70)
    
    print(f"\n📊 覆盖率:")
    print(f"   覆盖 Skills: {len(covered_skills)}/{len(scenario['expected_skills'])} ({len(covered_skills)/len(scenario['expected_skills'])*100:.0f}%)")
    print(f"   缺失 Skills: {len(missing_skills)}")
    if missing_skills:
        print(f"   缺失列表: {', '.join(missing_skills)}")
    
    print(f"\n📈 能力统计:")
    print(f"   平均得分: {avg_score:.1f}/100")
    print(f"   平均模板数: {template_avg:.1f}")
    print(f"   平均实践数: {practice_avg:.1f}")
    print(f"   平均检查清单: {checklist_avg:.1f}")
    
    # 识别改进点
    print("\n" + "="*70)
    print("改进建议")
    print("="*70)
    
    low_score_skills = [r for r in results if r['overall_score'] < 70]
    if low_score_skills:
        print("\n🔴 需要重点改进的 Skills:")
        for r in low_score_skills:
            print(f"   - {r['skill']}: {r['overall_score']:.0f}/100")
            print(f"     缺口: {', '.join(r['gaps'])}")
    
    # 检查流程完整性
    print("\n🛠️ 流程完整性检查:")
    phase_coverage = {
        "产品规划": "product-planning" in covered_skills,
        "需求分析": "req-analysis" in covered_skills,
        "技术架构": "tech-architecture" in covered_skills,
        "数据库设计": "database" in covered_skills,
        "API设计": "api-design" in covered_skills,
        "后端开发": "backend-dev" in covered_skills,
        "前端开发": "frontend-dev" in covered_skills,
        "UI设计": "ui-design" in covered_skills,
        "测试": "testing" in covered_skills,
        "安全测试": "security" in covered_skills,
        "监控运维": "monitoring" in covered_skills,
        "发布管理": "release" in covered_skills,
        "DevOps部署": "devops" in covered_skills
    }
    
    for phase, covered in phase_coverage.items():
        status = "✅" if covered else "❌"
        print(f"   {status} {phase}")
    
    missing_phases = [p for p, c in phase_coverage.items() if not c]
    
    # 输出改进建议
    print("\n" + "="*70)
    print("📝 Auto-Learner 改进建议")
    print("="*70)
    
    improvements = []
    
    if missing_skills:
        improvements.append(f"1. 补充缺失 Skills: {', '.join(missing_skills)}")
    
    low_template_skills = [r['skill'] for r in results if r['template_count'] < 10]
    if low_template_skills:
        improvements.append(f"2. 增加模板数量: {', '.join(low_template_skills)}")
    
    low_practice_skills = [r['skill'] for r in results if r['practice_count'] < 10]
    if low_practice_skills:
        improvements.append(f"3. 补充最佳实践: {', '.join(low_practice_skills)}")
    
    no_workflow_skills = [r['skill'] for r in results if not r['workflow_count']]
    if no_workflow_skills:
        improvements.append(f"4. 添加工作流: {', '.join(no_workflow_skills)}")
    
    improvements.append("5. 提升知识深度：针对复杂业务场景（如视频流媒体）补充专项知识")
    improvements.append("6. 增加案例库：补充完整的端到端开发案例")
    improvements.append("7. 完善检查清单：确保每个 Skill 都有可执行的检查清单")
    
    for imp in improvements:
        print(f"\n{imp}")
    
    # 结论
    print("\n" + "="*70)
    print("🎯 结论")
    print("="*70)
    
    coverage_rate = len(covered_skills) / len(scenario['expected_skills']) * 100
    quality_score = avg_score
    
    if coverage_rate >= 90 and quality_score >= 70:
        conclusion = "✅ Skills 覆盖完整，质量良好，具备复杂项目开发能力"
    elif coverage_rate >= 70:
        conclusion = "⚠️ Skills 基本覆盖，但部分质量需提升"
    else:
        conclusion = "❌ Skills 覆盖不足，需要补充多个关键领域"
    
    print(f"\n{conclusion}")
    print(f"\n流程覆盖率: {coverage_rate:.0f}%")
    print(f"质量得分: {quality_score:.1f}/100")
    
    if missing_phases:
        print(f"\n缺失流程: {', '.join(missing_phases)}")
    
    # 保存报告
    report = {
        "timestamp": datetime.now().isoformat(),
        "scenario": scenario['id'],
        "coverage_rate": coverage_rate,
        "quality_score": quality_score,
        "covered_skills": covered_skills,
        "missing_skills": missing_skills,
        "missing_phases": missing_phases,
        "skill_analyses": results,
        "improvements": improvements,
        "conclusion": conclusion
    }
    
    report_file = os.path.join(OUTPUT_DIR, "deep_analysis_report.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 报告已保存: {report_file}")
    
    return report


if __name__ == "__main__":
    generate_analysis_report()
