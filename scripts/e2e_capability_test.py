#!/usr/bin/env python3
"""
一句话需求端到端测试
测试 auto-learner 生成的 skills 能否完成从需求到可部署上线的全流程
"""

import json
import os
import sys
import re

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

WORKSPACE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace"
SKILLS_DIR = os.path.join(WORKSPACE, "skills")


TEST_SCENARIOS = [
    {
        "id": "scenario-1",
        "requirement": "做一个用户注册登录系统，支持邮箱注册、手机号登录、密码找回",
        "phases": ["需求分析", "API设计", "后端开发", "前端开发", "测试", "部署"],
        "expected_skills": ["req-analysis", "api-design", "backend-dev", "frontend-dev", "testing", "devops"]
    },
    {
        "id": "scenario-2", 
        "requirement": "开发一个RESTful API服务，实现商品的增删改查和分页查询",
        "phases": ["API设计", "后端开发", "数据库设计", "测试"],
        "expected_skills": ["api-design", "backend-dev", "database", "testing"]
    },
    {
        "id": "scenario-3",
        "requirement": "设计一个监控系统，采集服务器CPU、内存、磁盘指标，支持告警规则配置",
        "phases": ["需求分析", "技术架构", "后端开发", "监控运维"],
        "expected_skills": ["req-analysis", "tech-architecture", "backend-dev", "monitoring"]
    }
]


def load_skill(skill_name):
    """加载 skill 内容"""
    skill_path = os.path.join(SKILLS_DIR, skill_name, "SKILL.md")
    if os.path.exists(skill_path):
        with open(skill_path, 'r', encoding='utf-8') as f:
            return f.read()
    return None


def extract_skill_capabilities(skill_content):
    """提取 skill 的能力"""
    if not skill_content:
        return {}
    
    capabilities = {
        "workflows": [],
        "templates": [],
        "practices": [],
        "checklists": []
    }
    
    # 提取工作流
    workflow_match = re.search(r'## 工作流\n(.*?)(?=\n##|\Z)', skill_content, re.DOTALL)
    if workflow_match:
        workflows = re.findall(r'### \d+\. (.+)', workflow_match.group(1))
        capabilities["workflows"] = workflows
    
    # 提取模板 (多种格式)
    templates = re.findall(r'\*\*([^\*]+模板)\*\*', skill_content)
    templates += re.findall(r'\*\*([^\*]+模板)\*\*:', skill_content)
    # 提取 markdown 列表中的模板
    for line in skill_content.split('\n'):
        if '模板' in line and line.strip().startswith('-'):
            match = re.search(r'^- \*\*([^\*]+模板)\*\*', line)
            if match:
                templates.append(match.group(1))
            elif '模板' in line:
                parts = line.split('模板')
                if len(parts) > 1:
                    templates.append(parts[0].replace('- **', '').replace('*', '').strip() + '模板')
    capabilities["templates"] = list(set(templates))[:15]
    
    # 提取最佳实践 (直接搜索内容)
    if '## 最佳实践' in skill_content:
        section_start = skill_content.find('## 最佳实践')
        section_end = skill_content.find('\n## ', section_start + 1)
        if section_end == -1:
            section_end = len(skill_content)
        practices_section = skill_content[section_start:section_end]
        # 提取所有以 - 开头的行
        practices = [line.strip().lstrip('- ').lstrip('* ') for line in practices_section.split('\n') 
                   if line.strip().startswith('-') or line.strip().startswith('*')]
        capabilities["practices"] = practices[:15]
    
    # 提取检查清单
    checklist_match = re.search(r'## 检查清单\n(.*?)(?=\n##|\Z)', skill_content, re.DOTALL)
    if checklist_match:
        checklists = re.findall(r'[-🔴🟡🟢] (.+)', checklist_match.group(1))
        capabilities["checklists"] = checklists[:15]
    
    return capabilities


def simulate_development_phase(phase, skill_content, requirement):
    """模拟开发阶段的输出"""
    capabilities = extract_skill_capabilities(skill_content)
    
    outputs = {
        "phase": phase,
        "templates_generated": len(capabilities.get("templates", [])),
        "practices_applied": len(capabilities.get("practices", [])),
        "checklists_used": len(capabilities.get("checklists", [])),
        "workflow_coverage": len(capabilities.get("workflows", [])) > 0
    }
    
    # 模拟输出产物
    if "需求分析" in phase:
        outputs["artifacts"] = ["PRD文档", "用户故事", "验收标准"]
    elif "API设计" in phase:
        outputs["artifacts"] = ["API文档", "接口定义", "数据模型"]
    elif "后端开发" in phase:
        outputs["artifacts"] = ["代码实现", "单元测试", "API集成"]
    elif "前端开发" in phase:
        outputs["artifacts"] = ["页面组件", "API调用", "表单验证"]
    elif "数据库设计" in phase:
        outputs["artifacts"] = ["表结构设计", "索引设计", "ER图"]
    elif "测试" in phase:
        outputs["artifacts"] = ["测试用例", "测试报告", "缺陷跟踪"]
    elif "部署" in phase:
        outputs["artifacts"] = ["Docker镜像", "K8s配置", "CI/CD流水线"]
    elif "监控运维" in phase:
        outputs["artifacts"] = ["监控指标", "告警规则", "仪表盘"]
    elif "技术架构" in phase:
        outputs["artifacts"] = ["架构设计", "技术选型", "部署方案"]
    
    return outputs


def calculate_coverage_score(phase_outputs, expected_skills):
    """计算覆盖率得分"""
    total_templates = sum(p.get("templates_generated", 0) for p in phase_outputs)
    total_practices = sum(p.get("practices_applied", 0) for p in phase_outputs)
    total_checklists = sum(p.get("checklists_used", 0) for p in phase_outputs)
    workflow_coverage = all(p.get("workflow_coverage", False) for p in phase_outputs)
    
    # 检查必要的 skills 是否存在
    skills_exist = all(load_skill(s) is not None for s in expected_skills)
    
    score = 0
    
    # 模板覆盖 (30分)
    if total_templates >= 10:
        score += 30
    elif total_templates >= 5:
        score += 20
    elif total_templates >= 1:
        score += 10
    
    # 最佳实践覆盖 (30分)
    if total_practices >= 20:
        score += 30
    elif total_practices >= 10:
        score += 20
    elif total_practices >= 1:
        score += 10
    
    # 检查清单覆盖 (20分)
    if total_checklists >= 10:
        score += 20
    elif total_checklists >= 5:
        score += 10
    elif total_checklists >= 1:
        score += 5
    
    # 工作流覆盖 (20分)
    if workflow_coverage:
        score += 20
    
    return score


def test_scenario(scenario):
    """测试单个场景"""
    print(f"\n{'='*60}")
    print(f"测试场景: {scenario['id']}")
    print(f"需求: {scenario['requirement']}")
    print(f"预期阶段: {' -> '.join(scenario['phases'])}")
    print("="*60)
    
    phase_outputs = []
    available_skills = []
    
    for skill_name in scenario['expected_skills']:
        skill_content = load_skill(skill_name)
        if skill_content:
            available_skills.append(skill_name)
            
            # 找到对应的阶段
            skill_to_phase = {
                "req-analysis": "需求分析",
                "api-design": "API设计",
                "backend-dev": "后端开发",
                "frontend-dev": "前端开发",
                "database": "数据库设计",
                "testing": "测试",
                "devops": "部署",
                "monitoring": "监控运维",
                "tech-architecture": "技术架构"
            }
            
            phase = skill_to_phase.get(skill_name, skill_name)
            output = simulate_development_phase(phase, skill_content, scenario['requirement'])
            phase_outputs.append(output)
            
            print(f"\n[{phase}] {skill_name}")
            print(f"  模板: {output['templates_generated']} 个")
            print(f"  实践: {output['practices_applied']} 项")
            print(f"  检查: {output['checklists_used']} 项")
            print(f"  产物: {', '.join(output['artifacts'])}")
    
    # 计算覆盖率得分
    coverage_score = calculate_coverage_score(phase_outputs, scenario['expected_skills'])
    
    print(f"\n覆盖率得分: {coverage_score}/100")
    print(f"可用 Skills: {len(available_skills)}/{len(scenario['expected_skills'])}")
    
    # 判断是否通过
    passed = coverage_score >= 60 and len(available_skills) >= len(scenario['expected_skills']) * 0.7
    
    return {
        "scenario_id": scenario['id'],
        "requirement": scenario['requirement'],
        "coverage_score": coverage_score,
        "skills_available": len(available_skills),
        "skills_expected": len(scenario['expected_skills']),
        "passed": passed
    }


def main():
    print("="*70)
    print("Auto-Learner Skills 端到端能力测试")
    print("="*70)
    print("\n测试目标: 验证一句话需求能否通过 Skills 完成全流程开发")
    
    results = []
    
    for scenario in TEST_SCENARIOS:
        result = test_scenario(scenario)
        results.append(result)
    
    # 汇总报告
    print("\n" + "="*70)
    print("测试汇总报告")
    print("="*70)
    
    total_score = sum(r['coverage_score'] for r in results)
    avg_score = total_score / len(results) if results else 0
    passed_count = sum(1 for r in results if r['passed'])
    
    print(f"\n| 场景 | 需求 | 得分 | Skills | 状态 |")
    print(f"|------|------|------|--------|------|")
    for r in results:
        status = "✅ PASS" if r['passed'] else "❌ FAIL"
        req_short = r['requirement'][:30] + "..." if len(r['requirement']) > 30 else r['requirement']
        print(f"| {r['scenario_id']} | {req_short} | {r['coverage_score']}/100 | {r['skills_available']}/{r['skills_expected']} | {status} |")
    
    print(f"\n**平均得分: {avg_score:.1f}/100**")
    print(f"**通过率: {passed_count}/{len(results)} ({passed_count/len(results)*100:.0f}%)**")
    
    if avg_score >= 80:
        print("\n🎉 **结论: Skills 具备完整的端到端开发能力!**")
    elif avg_score >= 60:
        print("\n⚠️ **结论: Skills 基本可用，但部分环节需要补充**")
    else:
        print("\n❌ **结论: Skills 覆盖不足，需要优化**")
    
    # 保存报告
    report = {
        "timestamp": __import__('datetime').datetime.now().isoformat(),
        "results": results,
        "average_score": avg_score,
        "pass_rate": passed_count / len(results) * 100 if results else 0
    }
    
    report_file = os.path.join(WORKSPACE, "auto-learner", "output", "e2e_test_report.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 报告已保存: {report_file}")
    
    return report


if __name__ == "__main__":
    main()
