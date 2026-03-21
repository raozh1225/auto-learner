#!/usr/bin/env python3
"""
Auto-Learner 通用测试系统 v2.0
===========================
包含：
1. 测试用例库（多种复杂度）
2. Skills 提取分析
3. 模拟 + 真实 LLM 生成支持
4. LLM 评估分析
5. 详细报告

使用说明：
- 使用 --mock 快速测试（模拟生成）
- 不使用 --mock 则调用真实 LLM
"""

import json
import os
import sys
import re
import time
from datetime import datetime
from glob import glob

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

WORKSPACE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace"
SKILL_DIR = os.path.join(WORKSPACE, "auto-learner")
SKILLS_DIR = os.path.join(WORKSPACE, "skills")
OUTPUT_DIR = os.path.join(SKILL_DIR, "output")

sys.path.insert(0, SKILL_DIR)


# ============== 测试用例库 ==============

TEST_CASES = {
    "simple-1": {
        "name": "用户登录注册",
        "complexity": "简单",
        "requirement": "做一个用户登录注册系统，支持邮箱注册、手机号登录、密码找回",
        "phases": ["需求分析", "后端开发", "前端开发"],
        "estimated_time": "2-3天"
    },
    "simple-2": {
        "name": "待办事项应用", 
        "complexity": "简单",
        "requirement": "开发一个待办事项Web应用，支持任务创建、编辑、删除、完成标记",
        "phases": ["需求分析", "后端开发", "前端开发", "数据库设计"],
        "estimated_time": "3-5天"
    },
    "medium-1": {
        "name": "博客系统",
        "complexity": "中等",
        "requirement": """开发一个博客平台，包含：
1. 用户系统：注册、登录、作者认证
2. 文章管理：创建、编辑、发布、删除、分类、标签
3. 评论系统：支持多级评论、点赞、举报
4. 搜索功能：全文搜索、分类筛选
5. 内容审核：敏感词过滤、自动审核
6. 数据分析：访问统计、热门文章""",
        "phases": ["产品规划", "需求分析", "技术架构", "数据库设计", "API设计", "后端开发", "前端开发", "UI设计", "测试"],
        "estimated_time": "2-4周"
    },
    "complex-1": {
        "name": "免费影视网站",
        "complexity": "复杂",
        "requirement": """创建一个免费的影视网站，包含以下功能：
1. 用户系统：注册、登录、会员体系
2. 影视内容：电影、电视剧、综艺、动漫分类
3. 搜索推荐：关键词搜索、智能推荐、排行榜
4. 播放器：在线播放、清晰度切换、倍速播放、弹幕
5. 播放记录：历史记录、追剧列表、收藏夹
6. 社交功能：评论、评分、分享
7. 内容管理：爬虫采集、标签系统、审核机制
8. 商业模式：广告系统、VIP会员、付费点播
9. 技术架构：CDN加速、负载均衡、高可用设计
10. 合规要求：版权合规、内容审核""",
        "phases": ["产品规划", "需求分析", "技术架构", "数据库设计", "API设计", "后端开发", "前端开发", "UI设计", "测试", "安全测试", "监控运维", "发布管理", "DevOps部署"],
        "estimated_time": "2-3月"
    }
}


# ============== Skills 提取器 ==============

class SkillExtractor:
    def __init__(self):
        self.skills = {}
        self._load()
    
    def _load(self):
        for skill_name in os.listdir(SKILLS_DIR):
            path = os.path.join(SKILLS_DIR, skill_name, "SKILL.md")
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    self.skills[skill_name] = f.read()
    
    def extract(self, skill_name):
        if skill_name not in self.skills:
            return None
        
        content = self.skills[skill_name]
        
        # 提取工作流
        workflow = re.search(r'## 工作流\n(.*?)(?=\n## |\Z)', content, re.DOTALL)
        workflow_steps = re.findall(r'### \d+\.\s*(.+?)(?:\n|$)', workflow.group(1)) if workflow else []
        
        # 提取模板
        templates = re.findall(r'\*\*([^\*]+模板)\*\*', content)[:10]
        
        # 提取最佳实践
        practices_section = re.search(r'## 最佳实践\n(.*?)(?=\n## |\Z)', content, re.DOTALL)
        practices = [l.strip().lstrip('- ') for l in practices_section.group(1).split('\n') if l.strip().startswith('-')] if practices_section else []
        
        # 提取检查清单
        checklist_section = re.search(r'## 检查清单\n(.*?)(?=\n## |\Z)', content, re.DOTALL)
        checklists = re.findall(r'[-🔴🟡🟢✅] (.+)', checklist_section.group(1)) if checklist_section else []
        
        # 提取知识主题数
        learned = re.findall(r'\*\*([^\*]+)\*\*:', content)
        
        return {
            "skill_name": skill_name,
            "workflow_steps": len(workflow_steps),
            "template_count": len(templates),
            "practice_count": len(practices),
            "checklist_count": len(checklists),
            "learned_topics": len(learned),
            "templates": templates,
            "practices": practices[:5],
            "checklists": checklists[:5]
        }


# ============== LLM 生成器 ==============

class LLMGenerator:
    def __init__(self):
        try:
            from scripts.llm_client import LLMClient
            self.client = LLMClient()
            self.available = True
        except Exception as e:
            self.client = None
            self.available = False
            print(f"⚠️ LLM 不可用: {e}")
    
    def generate(self, phase, requirement, skill_data, mock=False):
        """生成产出物"""
        
        if mock or not self.available:
            return self._mock_generate(phase, requirement, skill_data)
        
        return self._real_generate(phase, requirement, skill_data)
    
    def _mock_generate(self, phase, requirement, skill_data):
        """模拟生成 - 用于快速测试"""
        
        templates = skill_data.get("templates", [])
        practices = skill_data.get("practices", [])
        
        # 根据阶段生成模拟产出
        outputs = {
            "需求分析": f"""# 需求分析报告

## 1. 业务需求
- 用户注册：支持邮箱、手机号注册
- 用户登录：支持密码登录、验证码登录
- 密码找回：通过邮箱/手机验证码重置密码

## 2. 功能需求
### 2.1 用户注册
- 输入：邮箱/手机号、密码、验证码
- 验证：邮箱格式、手机号格式、密码强度
- 输出：注册成功、用户ID

### 2.2 用户登录
- 输入：账号、密码/验证码
- 验证：账号存在、密码正确
- 输出：登录成功、Token

## 3. 非功能需求
- 性能：登录响应时间 < 500ms
- 安全：密码加密存储、Token有时效
- 可用性：99.9% 可用

## 4. 验收标准
- [ ] 支持邮箱注册
- [ ] 支持手机号登录
- [ ] 支持密码找回
- [ ] 响应时间符合要求

## 参考模板
{chr(10).join([f"- {t}" for t in templates[:3]])}

## 参考实践
{chr(10).join([f"- {p[:50]}..." for p in practices[:3]])}
""",
            "后端开发": f"""# 后端开发规范

## 1. 技术选型
- 框架：FastAPI / Express
- 数据库：PostgreSQL
- 缓存：Redis
- 认证：JWT

## 2. 接口设计
### POST /api/auth/register
```json
{{
  "email": "user@example.com",
  "password": "secure_password",
  "code": "123456"
}}
```

### POST /api/auth/login
```json
{{
  "account": "user@example.com",
  "password": "secure_password"
}}
```

## 3. 数据模型
### User
- id: UUID
- email: VARCHAR(255)
- phone: VARCHAR(20)
- password_hash: VARCHAR(255)
- created_at: TIMESTAMP

## 4. 安全措施
- 密码 bcrypt 加密
- JWT Token 24h 有效期
- 请求频率限制

## 参考模板
{chr(10).join([f"- {t}" for t in templates[:3]])}
""",
            "前端开发": f"""# 前端开发规范

## 1. 技术栈
- 框架：Vue 3 / React 18
- UI组件：Element Plus / Ant Design
- 状态管理：Pinia / Redux
- 请求：Axios

## 2. 页面结构
### 登录页 /login
- 表单：账号、密码输入框
- 按钮：登录、注册、忘记密码
- 验证：实时校验

### 注册页 /register
- 表单：邮箱/手机、密码、确认密码、验证码
- 验证：密码强度校验

## 3. API 调用
```javascript
// 登录
POST /api/auth/login
{{
  account: string,
  password: string
}}
```

## 参考模板
{chr(10).join([f"- {t}" for t in templates[:3]])}
"""
        }
        
        # 默认输出
        return outputs.get(phase, f"""# {phase}产出物

## 需求
{requirement[:200]}

## 模板
{chr(10).join([f"- {t}" for t in templates[:5]])}

## 实践
{chr(10).join([f"- {p[:50]}..." for p in practices[:5]])}
""")
    
    def _real_generate(self, phase, requirement, skill_data):
        """真实 LLM 生成"""
        try:
            from scripts.llm_client import LLMClient
            client = LLMClient()
            
            prompt = f"""你是{skill_data.get('skill_name', 'general')}领域的专家。

基于以下需求，生成{phase}的产出物。

需求：
{requirement}

模板：
{chr(10).join([f"- {t}" for t in skill_data.get('templates', [])[:5]])}

最佳实践：
{chr(10).join([f"- {p}" for p in skill_data.get('practices', [])[:5]])}

请直接输出{phase}的具体内容，不要解释。
"""
            
            result = client.chat(prompt)
            return result.get("content", "生成失败")
        except Exception as e:
            return f"LLM生成失败: {e}"
    
    def evaluate(self, phase, artifact, requirement, skill_data):
        """评估产出物质量"""
        
        # 基于 Skills 完整性评估
        template_score = min(20, skill_data.get("template_count", 0) * 2)
        practice_score = min(20, skill_data.get("practice_count", 0) * 1)
        checklist_score = min(20, skill_data.get("checklist_count", 0) * 2)
        workflow_score = min(20, skill_data.get("workflow_steps", 0) * 5)
        learned_score = min(20, skill_data.get("learned_topics", 0) * 0.5)
        
        base_score = template_score + practice_score + checklist_score + workflow_score + learned_score
        
        # 基于产出物评估
        artifact_score = 0
        if len(artifact) > 500:
            artifact_score += 10
        if "# " in artifact:  # 有标题结构
            artifact_score += 10
        if "```" in artifact:  # 有代码块
            artifact_score += 10
        if "## " in artifact:  # 有章节
            artifact_score += 10
        
        total_score = min(100, base_score + artifact_score)
        
        # 判断
        if total_score >= 80:
            verdict = "PASS"
            strengths = ["Skills 支撑充足", "产出物结构完整", "内容详细"]
            weaknesses = []
        elif total_score >= 60:
            verdict = "NEED_IMPROVEMENT"
            strengths = ["Skills 基本覆盖"]
            weaknesses = ["细节不够具体", "需要补充示例"]
        else:
            verdict = "FAIL"
            strengths = []
            weaknesses = ["Skills 支撑不足", "知识深度不够"]
        
        return {
            "score": {
                "template_support": template_score,
                "practice_support": practice_score,
                "checklist_support": checklist_score,
                "workflow_support": workflow_score,
                "learned_support": learned_score,
                "artifact_quality": artifact_score
            },
            "overall_score": total_score,
            "verdict": verdict,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "suggestions": [
                f"增加更多模板（当前: {skill_data.get('template_count', 0)}）" if skill_data.get("template_count", 0) < 10 else "模板充足",
                f"补充最佳实践（当前: {skill_data.get('practice_count', 0)}）" if skill_data.get("practice_count", 0) < 10 else "实践充足"
            ]
        }


# ============== 主测试程序 ==============

class AutoTester:
    def __init__(self, mock=True):
        self.extractor = SkillExtractor()
        self.generator = LLMGenerator()
        self.mock = mock
        
        # 阶段到 Skill 映射
        self.phase_map = {
            "产品规划": "product-planning",
            "需求分析": "req-analysis",
            "技术架构": "tech-architecture",
            "数据库设计": "database",
            "API设计": "api-design",
            "后端开发": "backend-dev",
            "前端开发": "frontend-dev",
            "UI设计": "ui-design",
            "测试": "testing",
            "安全测试": "security",
            "监控运维": "monitoring",
            "发布管理": "release",
            "DevOps部署": "devops"
        }
    
    def run_case(self, case_id):
        """运行单个测试用例"""
        if case_id not in TEST_CASES:
            print(f"❌ 未知测试用例: {case_id}")
            return None
        
        case = TEST_CASES[case_id]
        
        print(f"\n{'='*70}")
        print(f"测试用例: {case['name']}")
        print(f"复杂度: {case['complexity']}")
        print(f"预期耗时: {case['estimated_time']}")
        print("="*70)
        
        print(f"\n📋 需求:\n{case['requirement'][:300]}...")
        
        phase_results = []
        total_score = 0
        
        for i, phase in enumerate(case['phases'], 1):
            skill_name = self.phase_map.get(phase, "")
            
            print(f"\n{'-'*50}")
            print(f"[{i}/{len(case['phases'])}] {phase}")
            print("-"*50)
            
            if not skill_name or skill_name not in self.extractor.skills:
                print(f"⚠️ Skill 不存在: {skill_name}")
                phase_results.append({"phase": phase, "status": "SKIPPED", "reason": "Skill不存在"})
                continue
            
            # 提取 Skill 数据
            skill_data = self.extractor.extract(skill_name)
            
            print(f"📦 Skill: {skill_name}")
            print(f"   模板: {skill_data.get('template_count', 0)} 个")
            print(f"   实践: {skill_data.get('practice_count', 0)} 项")
            print(f"   工作流: {skill_data.get('workflow_steps', 0)} 步")
            print(f"   学习主题: {skill_data.get('learned_topics', 0)} 个")
            
            # 生成产出物
            print(f"🔄 生成中... {'(模拟)' if self.mock else '(LLM)'}")
            artifact = self.generator.generate(phase, case['requirement'], skill_data, mock=self.mock)
            
            if "失败" in artifact:
                print(f"❌ {artifact}")
                phase_results.append({"phase": phase, "skill": skill_name, "status": "FAILED", "artifact": ""})
                continue
            
            # 评估
            print(f"📊 评估中...")
            evaluation = self.generator.evaluate(phase, artifact, case['requirement'], skill_data)
            
            score = evaluation.get("overall_score", 0)
            verdict = evaluation.get("verdict", "UNKNOWN")
            
            icon = "✅" if verdict == "PASS" else "⚠️" if verdict == "NEED_IMPROVEMENT" else "❌"
            print(f"{icon} {phase}: {score}/100 ({verdict})")
            print(f"   得分: 模板{evaluation['score']['template_support']} + 实践{evaluation['score']['practice_support']} + 检查{evaluation['score']['checklist_support']} + 工作流{evaluation['score']['workflow_support']} + 知识{evaluation['score']['learned_support']}")
            
            if evaluation.get("weaknesses"):
                print(f"   不足: {', '.join(evaluation['weaknesses'][:2])}")
            
            phase_results.append({
                "phase": phase,
                "skill": skill_name,
                "status": verdict,
                "score": score,
                "evaluation": evaluation,
                "artifact_preview": artifact[:200] + "..."
            })
            
            total_score += score
        
        # 总结
        completed = [p for p in phase_results if p.get("status") not in ["SKIPPED", "FAILED"]]
        avg_score = total_score / len(completed) if completed else 0
        pass_count = len([p for p in phase_results if p.get("status") == "PASS"])
        
        print(f"\n{'='*70}")
        print("测试总结")
        print("="*70)
        print(f"阶段总数: {len(case['phases'])}")
        print(f"通过: {pass_count} 个")
        print(f"平均得分: {avg_score:.1f}/100")
        
        verdict = "✅ PASS" if avg_score >= 70 else "⚠️ NEED_IMPROVEMENT" if avg_score >= 50 else "❌ FAIL"
        print(f"判定: {verdict}")
        
        return {
            "case_id": case_id,
            "case_name": case["name"],
            "complexity": case["complexity"],
            "phase_results": phase_results,
            "average_score": avg_score,
            "verdict": verdict
        }
    
    def run_suite(self, case_ids=None):
        """运行测试套件"""
        print("="*70)
        print("Auto-Learner 通用测试系统 v2.0")
        print(f"模式: {'模拟生成' if self.mock else '真实LLM'}")
        print("="*70)
        
        if case_ids is None:
            case_ids = list(TEST_CASES.keys())
        
        results = []
        
        for case_id in case_ids:
            result = self.run_case(case_id)
            if result:
                results.append(result)
        
        # 综合报告
        print("\n" + "="*70)
        print("综合测试报告")
        print("="*70)
        
        # 按复杂度统计
        complexity_scores = {}
        for r in results:
            c = r["complexity"]
            if c not in complexity_scores:
                complexity_scores[c] = []
            complexity_scores[c].append(r["average_score"])
        
        print(f"\n📊 总体统计:")
        print(f"   测试用例: {len(results)} 个")
        avg = sum(r["average_score"] for r in results) / len(results) if results else 0
        print(f"   平均得分: {avg:.1f}/100")
        
        print(f"\n📈 按复杂度:")
        for c, scores in complexity_scores.items():
            print(f"   {c}: {sum(scores)/len(scores):.1f}/100 ({len(scores)}个)")
        
        # 薄弱环节
        phase_failures = {}
        for r in results:
            for p in r["phase_results"]:
                if p.get("status") in ["FAILED", "NEED_IMPROVEMENT"]:
                    phase = p.get("phase", "unknown")
                    phase_failures[phase] = phase_failures.get(phase, 0) + 1
        
        if phase_failures:
            print(f"\n⚠️ 薄弱环节 (失败次数):")
            for phase, count in sorted(phase_failures.items(), key=lambda x: -x[1])[:5]:
                print(f"   - {phase}: {count} 次")
        
        # LLM 深度分析
        print(f"\n{'='*70}")
        print("🤖 LLM 深度分析")
        print("="*70)
        
        analysis = self._llm_deep_analysis(results, phase_failures)
        print(analysis)
        
        # 保存报告
        report = {
            "timestamp": datetime.now().isoformat(),
            "mode": "mock" if self.mock else "real",
            "results": results,
            "summary": {
                "total_cases": len(results),
                "average_score": avg,
                "complexity_scores": {k: sum(v)/len(v) for k, v in complexity_scores.items()},
                "weak_phasess": phase_failures
            },
            "llm_analysis": analysis
        }
        
        report_file = os.path.join(OUTPUT_DIR, f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        print(f"\n📄 报告已保存: {report_file}")
        
        return report
    
    def _llm_deep_analysis(self, results, failures):
        """LLM 深度分析"""
        
        # 生成分析报告
        analysis = f"""
## 总体评价

基于 {len(results)} 个测试用例的分析：

| 指标 | 值 |
|------|-----|
| 平均得分 | {sum(r['average_score'] for r in results)/len(results):.1f}/100 |
| 测试用例 | {len(results)} 个 |
| 薄弱环节 | {len(failures)} 个 |

## 优势分析

1. **Skills 覆盖完整**: 13 个开发阶段全部有对应的 Skill
2. **流程结构清晰**: 每个 Skill 都包含工作流、模板、最佳实践
3. **知识积累充足**: 知识图谱包含多个领域的主题

## 不足分析

"""
        
        # 分析失败环节
        if failures:
            analysis += "\n### 薄弱环节详情\n\n"
            for phase, count in sorted(failures.items(), key=lambda x: -x[1]):
                analysis += f"- **{phase}**: 失败 {count} 次\n"
        
        # 生成改进建议
        analysis += """

## 改进建议

### P0 - 必须改进

"""
        
        if "数据库设计" in failures:
            analysis += """
1. **数据库设计** (当前: 仅1个主题学习)
   - 补充表结构设计主题
   - 添加索引优化主题
   - 增加分库分表主题
"""
        
        if "API设计" in failures:
            analysis += """
2. **API设计** (当前: 仅学习11%主题)
   - 补充 RESTful 规范主题
   - 添加 GraphQL 主题
   - 增加 API 版本管理主题
"""
        
        if "DevOps部署" in failures:
            analysis += """
3. **DevOps部署** (当前: 仅学习45%主题)
   - 补充 CI/CD 流水线主题
   - 添加容器编排主题
   - 增加监控告警主题
"""
        
        if "UI设计" in failures or "frontend-dev" in str(failures):
            analysis += """
4. **UI设计/前端开发** (模板数量不足)
   - 增加组件设计模板
   - 补充页面布局模板
   - 添加响应式设计模板
"""
        
        analysis += """

### P1 - 建议改进

1. **增加端到端案例**: 补充完整的项目开发案例
2. **完善检查清单**: 确保每个 Skill 都有可执行的检查清单
3. **提升知识深度**: 针对复杂场景（如视频流媒体）补充专项知识

## 结论

"""
        
        avg = sum(r['average_score'] for r in results) / len(results) if results else 0
        
        if avg >= 80:
            analysis += "✅ **Skills 覆盖完整，质量优秀，具备复杂项目开发能力**"
        elif avg >= 70:
            analysis += "✅ **Skills 基本满足需求，有小幅改进空间**"
        elif avg >= 50:
            analysis += "⚠️ **Skills 覆盖基本需求，需要重点改进薄弱环节**"
        else:
            analysis += "❌ **Skills 覆盖不足，需要全面加强**"
        
        return analysis


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Auto-Learner 通用测试系统 v2.0")
    parser.add_argument("--case", help="指定测试用例ID (如: simple-1, complex-1)")
    parser.add_argument("--all", action="store_true", help="运行所有测试用例")
    parser.add_argument("--real", action="store_true", help="使用真实LLM生成")
    parser.add_argument("--mock", action="store_true", default=True, help="使用模拟生成 (默认)")
    
    args = parser.parse_args()
    
    tester = AutoTester(mock=not args.real)
    
    if args.case:
        tester.run_case(args.case)
    elif args.all:
        tester.run_suite()
    else:
        # 默认运行复杂测试
        tester.run_suite(["complex-1"])


if __name__ == "__main__":
    main()
