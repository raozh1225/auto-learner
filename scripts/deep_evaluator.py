#!/usr/bin/env python3
"""
Deep Evaluator - 深度评估 Skills 质量
"""

import json
import os
import re
from glob import glob
from datetime import datetime

WORKSPACE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace"
SKILLS_DIR = os.path.join(WORKSPACE, "skills")
OUTPUT_DIR = os.path.join(WORKSPACE, "auto-learner", "output")


class DeepEvaluator:
    def __init__(self):
        self.issues = []
        self.warnings = []
        self.score = 0
        self.total_skills = 0
        self.passed_skills = 0
        
    def evaluate_all(self):
        """评估所有 Skills"""
        skill_dirs = glob(os.path.join(SKILLS_DIR, "*", "SKILL.md"))
        self.total_skills = len(skill_dirs)
        
        for skill_path in skill_dirs:
            self._evaluate_skill(skill_path)
        
        return self._generate_report()
    
    def _evaluate_skill(self, skill_path):
        """评估单个 Skill"""
        skill_dir = os.path.dirname(skill_path)
        skill_name = os.path.basename(skill_dir)
        
        with open(skill_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        issues = []
        score = 100
        
        # 1. 检查必要章节
        required_sections = ["概述", "能力", "最佳实践", "工作流", "模板库", "检查清单"]
        missing = [s for s in required_sections if s not in content]
        if missing:
            issues.append(f"缺少章节: {', '.join(missing)}")
            score -= 10 * len(missing)
        
        # 2. 检查占位符
        placeholders = [
            r'步骤\d+', r'待定', r'TODO', r'TBD', r'暂无', r'示例\d+',
            r'模板\d+', r'模式\d+', r'第\d+步'
        ]
        for p in placeholders:
            if re.search(p, content):
                issues.append(f"发现占位符: {p}")
                score -= 5
        
        # 3. 检查模板污染
        templates = re.findall(r'\*\*(\S+模板)\*\*', content)
        pollution_templates = {
            # req-analysis 允许 BRD, PRD, 用户故事, 用户画像, Roadmap (这些是需求分析的必备模板)
            "req-analysis": [],  
            "api-design": ["用户故事", "用户画像", "Product-Roadmap", "BRD", "PRD", "Product Roadmap", "用户画像"],
            "database": ["用户故事", "用户画像", "Product-Roadmap", "BRD", "PRD"],
            "testing": ["BRD", "PRD", "Product-Roadmap"],
            "frontend-dev": ["BRD", "PRD", "用户故事", "用户画像"],
            "backend-dev": ["BRD", "PRD", "用户画像", "Product-Roadmap"],
            "devops": ["用户故事", "用户画像", "BRD", "PRD", "Product-Roadmap"],
            "ui-design": ["BRD", "PRD", "Product-Roadmap"],
            "product-planning": [],  # 允许大部分模板
            "security": ["用户故事", "用户画像", "Product-Roadmap", "BRD", "PRD"],
            "tech-architecture": ["用户故事", "用户画像", "BRD", "PRD"],
            "monitoring": ["用户故事", "用户画像", "BRD", "PRD", "Product-Roadmap"],
            "release": ["用户故事", "用户画像", "BRD", "PRD", "Product-Roadmap"],
            "b2b-saas": ["用户故事", "用户画像", "BRD", "PRD"],
        }
        domain_templates = pollution_templates.get(skill_name, [])
        if domain_templates:
            for t in templates:
                if any(dt in t for dt in domain_templates):
                    issues.append(f"模板污染: {t} (不属于此领域)")
                    score -= 15
        
        # 4. 检查 LLM 污染
        llm_patterns = [
            r'The user wants', r'Extract', r'extract', r'分析此',
            r'将以下', r'请提取', r'根据以下'
        ]
        for p in llm_patterns:
            if re.search(p, content):
                issues.append(f"LLM 污染: {p}")
                score -= 10
        
        # 5. 检查完整性
        if "暂无检查清单" in content:
            issues.append("缺少检查清单")
            score -= 10
        if "暂无设计模式" in content:
            issues.append("缺少设计模式")
            score -= 5
        
        # 4. 检查模板数量 (支持 bold 和 plain 格式)
        # Bold格式: **xxx模板**
        # Plain格式: - xxx模板
        template_count = len(re.findall(r'\*\*[^\*]+模板\*\*', content))
        template_count += len(re.findall(r'^- [^\n]+模板', content, re.MULTILINE))
        if template_count < 3:
            issues.append(f"模板数量不足: {template_count} (建议≥3)")
            score -= 10
        
        # 7. 检查工作流完整性
        workflow_steps = len(re.findall(r'### \d+\.', content))
        if workflow_steps < 3:
            issues.append(f"工作流步骤不足: {workflow_steps} (建议≥3)")
            score -= 10
        
        # 8. 检查最佳实践数量
        practices = re.findall(r'^- .+', content, re.MULTILINE)
        if len(practices) < 3:
            issues.append(f"最佳实践数量不足: {len(practices)}")
            score -= 10
        
        score = max(0, score)
        
        self.issues.append({
            "skill": skill_name,
            "score": score,
            "issues": issues,
            "status": "PASS" if score >= 80 else "FAIL"
        })
        
        if score >= 80:
            self.passed_skills += 1
        
        return score
    
    def _generate_report(self):
        """生成评估报告"""
        total_score = sum(i["score"] for i in self.issues)
        avg_score = total_score / self.total_skills if self.total_skills > 0 else 0
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "total_skills": self.total_skills,
            "passed_skills": self.passed_skills,
            "pass_rate": f"{self.passed_skills}/{self.total_skills}",
            "average_score": avg_score,
            "skills": self.issues,
            "recommendations": self._get_recommendations()
        }
        
        # 保存报告
        report_file = os.path.join(OUTPUT_DIR, f"eval_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        # 生成 Markdown 报告
        md_report = self._generate_md_report(report)
        md_file = os.path.join(OUTPUT_DIR, "EVAL_REPORT.md")
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(md_report)
        
        return report
    
    def _get_recommendations(self):
        """获取优化建议"""
        recommendations = []
        
        # 统计各类问题
        issue_types = {}
        for skill_info in self.issues:
            for issue in skill_info["issues"]:
                # 提取问题类型
                issue_type = re.sub(r':.*', '', issue).strip()
                issue_types[issue_type] = issue_types.get(issue_type, 0) + 1
        
        # 生成建议
        for issue_type, count in sorted(issue_types.items(), key=lambda x: -x[1]):
            if issue_type == "缺少章节":
                recommendations.append({"priority": "HIGH", "issue": "部分 Skills 缺少必要章节", "action": "补充缺失章节"})
            elif issue_type == "发现占位符":
                recommendations.append({"priority": "HIGH", "issue": "存在占位符文本", "action": "替换为真实内容"})
            elif issue_type == "模板污染":
                recommendations.append({"priority": "HIGH", "issue": "模板跨领域污染", "action": "清理污染模板"})
            elif issue_type == "LLM 污染":
                recommendations.append({"priority": "HIGH", "issue": "存在 LLM 指令残留", "action": "清除 LLM 污染"})
            elif issue_type == "缺少检查清单":
                recommendations.append({"priority": "MEDIUM", "issue": "检查清单缺失", "action": "添加领域检查清单"})
            elif issue_type == "缺少设计模式":
                recommendations.append({"priority": "MEDIUM", "issue": "设计模式缺失", "action": "提取设计模式"})
        
        return recommendations
    
    def _generate_md_report(self, report):
        """生成 Markdown 报告"""
        lines = [
            "# Auto-Learner 深度评估报告",
            "",
            f"**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**评分**: {report['average_score']:.1f}/100",
            "",
            "---",
            "",
            "## 概览",
            "",
            f"| 指标 | 值 |",
            f"|------|-----|",
            f"| Skills 总数 | {report['total_skills']} |",
            f"| 合格 Skills | {report['passed_skills']} |",
            f"| 通过率 | {report['pass_rate']} |",
            f"| 平均评分 | {report['average_score']:.1f} |",
            "",
            "## 详细评估",
            "",
            "| Skill | 评分 | 状态 | 问题 |",
            "|-------|------|------|------|",
        ]
        
        for skill in report["skills"]:
            issues_str = "<br>".join(skill["issues"]) if skill["issues"] else "-"
            lines.append(f"| {skill['skill']} | {skill['score']} | {skill['status']} | {issues_str} |")
        
        if report["recommendations"]:
            lines.extend([
                "",
                "## 优化建议",
                "",
                "| 优先级 | 问题 | 建议操作 |",
                "|--------|------|----------|",
            ])
            for rec in report["recommendations"]:
                lines.append(f"| {rec['priority']} | {rec['issue']} | {rec['action']} |")
        
        lines.extend([
            "",
            "---",
            "*Auto-Learner Deep Evaluator*"
        ])
        
        return "\n".join(lines)


def run_evaluation():
    """运行评估"""
    evaluator = DeepEvaluator()
    report = evaluator.evaluate_all()
    
    print(f"\n{'='*60}")
    print(f"深度评估完成")
    print(f"{'='*60}")
    print(f"Skills: {report['passed_skills']}/{report['total_skills']} 通过")
    print(f"平均评分: {report['average_score']:.1f}/100")
    print(f"报告: {os.path.join(OUTPUT_DIR, 'EVAL_REPORT.md')}")
    print(f"{'='*60}\n")
    
    return report


if __name__ == "__main__":
    run_evaluation()
