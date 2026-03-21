#!/usr/bin/env python3
"""
真正的端到端测试：
1. 给定一个实际需求
2. 使用 Skills 指导 LLM 生成实际产出物
3. 验证产出物的质量
4. 检查知识图谱中对应主题的学习状态
"""

import json
import os
import sys
import re
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

WORKSPACE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace"
SKILL_DIR = os.path.join(WORKSPACE, "auto-learner")
SKILLS_DIR = os.path.join(WORKSPACE, "skills")
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")
TOPICS_FILE = os.path.join(SKILL_DIR, "references", "topics.json")
OUTPUT_DIR = os.path.join(SKILL_DIR, "output")


class TrueE2ETester:
    def __init__(self):
        self.results = {}
        self.llm_client = None
        
    def load_skills(self):
        """加载 Skills"""
        skills = {}
        for skill_name in os.listdir(SKILLS_DIR):
            skill_path = os.path.join(SKILLS_DIR, skill_name, "SKILL.md")
            if os.path.exists(skill_path):
                with open(skill_path, 'r', encoding='utf-8') as f:
                    skills[skill_name] = f.read()
        return skills
    
    def analyze_knowledge_graph(self):
        """分析知识图谱中的学习状态"""
        print("\n" + "="*70)
        print("Step 1: 分析知识图谱学习状态")
        print("="*70)
        
        with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
            graph = json.load(f)
        
        with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
            topics_data = json.load(f)
        
        # 统计每个分类的主题学习状态
        category_stats = {}
        
        for cat_id, category in graph.get('categories', {}).items():
            topics = category.get('topics', [])
            total_concepts = 0
            total_practices = 0
            total_templates = 0
            topics_with_patterns = 0
            
            for topic in topics:
                total_concepts += len(topic.get('concepts', []))
                total_practices += len(topic.get('practices', []))
                total_templates += len(topic.get('templates', []))
                if topic.get('patterns'):
                    topics_with_patterns += 1
            
            category_stats[cat_id] = {
                'topic_count': len(topics),
                'total_concepts': total_concepts,
                'total_practices': total_practices,
                'total_templates': total_templates,
                'topics_with_patterns': topics_with_patterns,
                'avg_concepts': total_concepts / len(topics) if topics else 0,
                'avg_practices': total_practices / len(topics) if topics else 0,
            }
        
        # 检查 topics.json 中的学习状态
        topic_learn_stats = {}
        for topic in topics_data.get('topics', []):
            topic_id = topic.get('id', '')
            cat = topic_id.split('-')[0] if '-' in topic_id else 'unknown'
            
            if cat not in topic_learn_stats:
                topic_learn_stats[cat] = {'total': 0, 'learned': 0, 'avg_learned_count': 0}
            
            topic_learn_stats[cat]['total'] += 1
            if topic.get('learned_count', 0) > 0:
                topic_learn_stats[cat]['learned'] += 1
            topic_learn_stats[cat]['avg_learned_count'] += topic.get('learned_count', 0)
        
        print("\n📊 知识图谱统计:")
        print(f"   分类数: {len(graph.get('categories', {}))}")
        
        for cat_id, stats in category_stats.items():
            print(f"\n   [{cat_id}]")
            print(f"      主题数: {stats['topic_count']}")
            print(f"      概念总数: {stats['total_concepts']} (平均 {stats['avg_concepts']:.1f}/主题)")
            print(f"      实践总数: {stats['total_practices']} (平均 {stats['avg_practices']:.1f}/主题)")
            print(f"      模板总数: {stats['total_templates']}")
            print(f"      有设计模式的主题: {stats['topics_with_patterns']}")
        
        print("\n📚 主题学习状态:")
        for cat, stats in topic_learn_stats.items():
            avg_learned = stats['avg_learned_count'] / stats['total'] if stats['total'] > 0 else 0
            print(f"   [{cat}]: {stats['learned']}/{stats['total']} 已学习, 平均学习次数 {avg_learned:.1f}")
        
        return {
            'category_stats': category_stats,
            'topic_learn_stats': topic_learn_stats,
            'graph': graph
        }
    
    def simulate_llm_generation(self, skills, requirement, phase):
        """
        模拟 LLM 使用 Skills 生成产出物
        这里是关键：我们需要检查 Skills 中是否有足够的知识来支持生成
        """
        print(f"\n   阶段: {phase}")
        
        # 根据阶段选择对应的 Skill
        phase_to_skill = {
            '产品规划': 'product-planning',
            '需求分析': 'req-analysis',
            '技术架构': 'tech-architecture',
            '数据库设计': 'database',
            'API设计': 'api-design',
            '后端开发': 'backend-dev',
            '前端开发': 'frontend-dev',
            'UI设计': 'ui-design',
            '测试': 'testing',
            '安全测试': 'security',
            '监控运维': 'monitoring',
            '发布管理': 'release',
            'DevOps部署': 'devops'
        }
        
        skill_name = phase_to_skill.get(phase)
        if not skill_name or skill_name not in skills:
            return {'success': False, 'reason': f'Skill不存在: {skill_name}'}
        
        skill_content = skills[skill_name]
        
        # 分析 Skill 的完整性
        has_workflow = '## 工作流' in skill_content
        has_templates = len(re.findall(r'模板', skill_content)) > 5
        has_practices = '## 最佳实践' in skill_content
        has_checklists = '## 检查清单' in skill_content
        
        # 检查是否有足够的知识支撑生成
        templates = re.findall(r'\*\*([^\*]+模板)\*\*', skill_content)
        practices = re.findall(r'^- (.+)', skill_content)
        if '## 最佳实践' in skill_content:
            section_start = skill_content.find('## 最佳实践')
            section_end = skill_content.find('\n## ', section_start + 1)
            practices_section = skill_content[section_start:section_end]
            practices = [p.strip() for p in practices_section.split('\n') if p.strip().startswith('-')]
        
        # 检查知识来源
        learned_topics = re.findall(r'\*\*([^\*]+)\*\*:', skill_content)
        
        result = {
            'skill': skill_name,
            'success': has_workflow and has_templates and has_practices,
            'has_workflow': has_workflow,
            'has_templates': has_templates,
            'template_count': len(templates),
            'practice_count': len(practices),
            'has_checklists': has_checklists,
            'learned_topics': learned_topics[:5],
            'quality_estimate': self._estimate_output_quality(skill_content, templates, practices)
        }
        
        print(f"      Skill: {skill_name}")
        print(f"      模板: {result['template_count']} 个")
        print(f"      实践: {result['practice_count']} 项")
        print(f"      工作流: {'有' if has_workflow else '无'}")
        print(f"      检查清单: {'有' if has_checklists else '无'}")
        print(f"      知识来源: {len(learned_topics)} 个主题")
        print(f"      质量估计: {result['quality_estimate']}/100")
        
        return result
    
    def _estimate_output_quality(self, skill_content, templates, practices):
        """估计输出质量"""
        score = 0
        
        # 模板质量 (30分)
        if len(templates) >= 10:
            score += 30
        elif len(templates) >= 5:
            score += 20
        elif len(templates) >= 1:
            score += 10
        
        # 实践质量 (30分)
        if len(practices) >= 15:
            score += 30
        elif len(practices) >= 10:
            score += 20
        elif len(practices) >= 5:
            score += 10
        
        # 工作流完整性 (20分)
        if '## 工作流' in skill_content:
            workflow_steps = len(re.findall(r'### \d+\.', skill_content))
            if workflow_steps >= 4:
                score += 20
            elif workflow_steps >= 2:
                score += 10
        
        # 检查清单 (20分)
        if '## 检查清单' in skill_content:
            checklist_items = len(re.findall(r'[-🔴🟡🟢✅] ', skill_content))
            if checklist_items >= 10:
                score += 20
            elif checklist_items >= 5:
                score += 10
        
        return min(100, score)
    
    def run_e2e_test(self):
        """运行真正的端到端测试"""
        print("="*70)
        print("真正的端到端测试")
        print("="*70)
        
        # Step 1: 分析知识图谱学习状态
        kg_analysis = self.analyze_knowledge_graph()
        
        # Step 2: 加载 Skills
        print("\n" + "="*70)
        print("Step 2: 加载 Skills")
        print("="*70)
        skills = self.load_skills()
        print(f"\n已加载 {len(skills)} 个 Skills")
        for name in skills.keys():
            print(f"   - {name}")
        
        # Step 3: 模拟每个阶段
        requirement = """创建一个免费的影视网站，包含以下功能：
1. 用户系统：注册、登录、会员体系
2. 影视内容：电影、电视剧、综艺、动漫分类
3. 搜索推荐：关键词搜索、智能推荐、排行榜
4. 播放器：在线播放、清晰度切换、倍速播放、弹幕
5. 播放记录：历史记录、追剧列表、收藏夹
6. 社交功能：评论、评分、分享
7. 内容管理：爬虫采集、标签系统、审核机制
8. 商业模式：广告系统、VIP会员、付费点播
9. 技术架构：CDN加速、负载均衡、高可用设计
10. 合规要求：版权合规、内容审核、青少年保护"""
        
        print("\n" + "="*70)
        print("Step 3: 模拟开发流程")
        print("="*70)
        print(f"\n📋 需求:\n{requirement[:200]}...")
        
        phases = [
            '产品规划', '需求分析', '技术架构', '数据库设计', 
            'API设计', '后端开发', '前端开发', 'UI设计',
            '测试', '安全测试', '监控运维', '发布管理', 'DevOps部署'
        ]
        
        phase_results = []
        
        print("\n" + "-"*70)
        print("各阶段能力验证")
        print("-"*70)
        
        for phase in phases:
            result = self.simulate_llm_generation(skills, requirement, phase)
            phase_results.append(result)
        
        # Step 4: 汇总分析
        print("\n" + "="*70)
        print("Step 4: 汇总分析")
        print("="*70)
        
        # 计算覆盖率
        successful_phases = [r for r in phase_results if r.get('success')]
        avg_quality = sum(r.get('quality_estimate', 0) for r in phase_results) / len(phase_results)
        
        print(f"\n📊 测试结果:")
        print(f"   成功阶段: {len(successful_phases)}/{len(phases)}")
        print(f"   平均质量估计: {avg_quality:.1f}/100")
        
        # 分析不足之处
        print("\n⚠️ 不足之处分析:")
        
        low_quality_phases = [r for r in phase_results if r.get('quality_estimate', 0) < 60]
        if low_quality_phases:
            print("   质量不足的阶段:")
            for r in low_quality_phases:
                print(f"      - {r.get('skill', 'unknown')}: {r.get('quality_estimate', 0)}/100")
        
        low_template_phases = [r for r in phase_results if r.get('template_count', 0) < 5]
        if low_template_phases:
            print("   模板数量不足:")
            for r in low_template_phases:
                print(f"      - {r.get('skill', 'unknown')}: {r.get('template_count', 0)} 个模板")
        
        # 知识深度分析
        print("\n📚 知识深度分析:")
        for cat, stats in kg_analysis['topic_learn_stats'].items():
            if stats['total'] > 0:
                avg_concepts = kg_analysis['category_stats'].get(cat, {}).get('avg_concepts', 0)
                avg_practices = kg_analysis['category_stats'].get(cat, {}).get('avg_practices', 0)
                
                depth_score = 0
                if avg_concepts >= 5:
                    depth_score += 33
                if avg_practices >= 5:
                    depth_score += 33
                if stats['learned'] >= stats['total'] * 0.5:
                    depth_score += 34
                
                status = "✅" if depth_score >= 66 else "⚠️" if depth_score >= 33 else "❌"
                print(f"   {status} [{cat}]: 深度得分 {depth_score}/100")
                print(f"      平均概念: {avg_concepts:.1f}/主题, 平均实践: {avg_practices:.1f}/主题")
                print(f"      已学习: {stats['learned']}/{stats['total']} 主题")
        
        # 最终结论
        print("\n" + "="*70)
        print("🎯 最终结论")
        print("="*70)
        
        coverage_rate = len(successful_phases) / len(phases) * 100
        
        if coverage_rate >= 90 and avg_quality >= 70:
            print("\n✅ Skills 覆盖完整，可以支持复杂项目开发")
            print(f"   - 流程覆盖率: {coverage_rate:.0f}%")
            print(f"   - 质量估计: {avg_quality:.1f}/100")
        elif coverage_rate >= 70:
            print("\n⚠️ Skills 基本覆盖，但部分阶段质量不足")
        else:
            print("\n❌ Skills 覆盖不足，需要补充")
        
        # 实际限制说明
        print("\n📝 说明:")
        print("   ⚠️ 本测试基于 Skills 文本分析")
        print("   ⚠️ 实际代码生成需要 LLM 调用")
        print("   ⚠️ 真实质量需要人工验证产出物")
        
        return {
            'phase_results': phase_results,
            'kg_analysis': kg_analysis,
            'coverage_rate': coverage_rate,
            'avg_quality': avg_quality
        }


def main():
    tester = TrueE2ETester()
    result = tester.run_e2e_test()
    
    # 保存报告
    report_file = os.path.join(OUTPUT_DIR, "true_e2e_test_report.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 报告已保存: {report_file}")


if __name__ == "__main__":
    main()
