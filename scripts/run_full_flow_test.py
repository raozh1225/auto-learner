#!/usr/bin/env python3
"""
完整项目开发流程测试脚本
支持9个阶段的并行/串行执行，单文档超时10分钟

运行方式:
    cd auto-learner/scripts
    python run_full_flow_test.py

配置:
    SINGLE_DOC_TIMEOUT: 单文档超时时间（默认600秒=10分钟）
"""

import os
import sys
import time
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from real_e2e_tester import RealArtifactGenerator
from llm_client import _llm_circuit_breaker, close_http_client

# ==================== 配置 ====================
SINGLE_DOC_TIMEOUT = 600  # 单文档超时：10分钟
# ==============================================

# 重置环境
_llm_circuit_breaker.reset()
close_http_client()

# 测试用例
requirement = '''创建一个免费的影视网站，包含以下功能：
1. 用户系统：注册、登录、会员体系
2. 影视内容：电影、电视剧、综艺、动漫分类
3. 搜索推荐：关键词搜索、智能推荐、排行榜
4. 播放器：在线播放、清晰度切换、倍速播放
5. 社交功能：评论、评分、分享
6. 内容管理：资源上传、标签系统'''

# 创建输出目录
test_id = datetime.now().strftime('%Y%m%d_%H%M%S')
output_dir = f'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output/artifacts/{test_id}'
os.makedirs(output_dir, exist_ok=True)

print('='*70)
print('完整项目开发流程测试 - 复杂用例')
print(f'测试ID: {test_id}')
print(f'单文档超时: {SINGLE_DOC_TIMEOUT}秒 ({SINGLE_DOC_TIMEOUT//60}分钟)')
print(f'输出目录: {output_dir}')
print('='*70)

# 创建生成器
generator = RealArtifactGenerator(use_mock=False, timeout=3600)

def generate_document(task_info):
    """生成单个文档（带超时控制）"""
    filename, desc, generator_func, content_type, skill_name = task_info
    
    print(f'  启动: {desc}...')
    start = time.time()
    
    try:
        skill_ctx = generator._extract_skill_context(skill_name)
        content = generator_func(requirement, skill_ctx)
        elapsed = time.time() - start
        
        # 检查是否超时
        if elapsed > SINGLE_DOC_TIMEOUT:
            print(f'  超时: {desc} ({elapsed:.0f}秒 > {SINGLE_DOC_TIMEOUT}秒)')
            return filename, None, 'timeout', elapsed
        
        is_valid = generator._validate_content(content, content_type)
        
        if is_valid:
            print(f'  完成: {desc} ({len(content)}字节, {elapsed:.0f}秒)')
            return filename, content, 'valid', elapsed
        else:
            print(f'  回退: {desc} (模板, {elapsed:.0f}秒)')
            mock_func = getattr(generator, f'_mock_{content_type}')
            content = mock_func({})
            return filename, content, 'mock', elapsed
            
    except Exception as e:
        elapsed = time.time() - start
        print(f'  失败: {desc} - {e} ({elapsed:.0f}秒)')
        return filename, None, 'error', elapsed

def save_document(filename, content):
    """保存文档"""
    if content:
        filepath = os.path.join(output_dir, filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

def run_stage(stage_name, tasks, max_workers=1):
    """运行一个阶段（支持并行）"""
    print(f'\n[阶段] {stage_name}')
    print('-'*50)
    
    results = {}
    
    if max_workers == 1:
        # 串行执行
        for task in tasks:
            filename, content, status, elapsed = generate_document(task)
            save_document(filename, content)
            results[filename] = {'status': status, 'size': len(content) if content else 0, 'time': elapsed}
    else:
        # 并行执行
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(generate_document, task): task for task in tasks}
            for future in as_completed(futures):
                filename, content, status, elapsed = future.result()
                save_document(filename, content)
                results[filename] = {'status': status, 'size': len(content) if content else 0, 'time': elapsed}
    
    return results

# 定义完整开发流程的各阶段任务
# 格式: (filename, desc, generator_func, content_type, skill_name)

# 阶段1: 产品规划（独立）
stage1_tasks = [
    ('product/market_analysis.md', '市场调研', generator.generate_prd, 'md', 'product-planning'),
    ('product/competitor_analysis.md', '竞品分析', generator.generate_prd, 'md', 'product-planning'),
]

# 阶段2: 需求分析（依赖产品规划）
stage2_tasks = [
    ('docs/prd.md', 'PRD文档', generator.generate_prd, 'md', 'req-analysis'),
    ('docs/user_stories.md', '用户故事', generator.generate_prd, 'md', 'req-analysis'),
]

# 阶段3: UI/UX设计（依赖需求分析，可并行）
stage3_tasks = [
    ('design/information_architecture.md', '信息架构', generator.generate_prd, 'md', 'ui-design'),
    ('design/wireframes.md', '原型图', generator.generate_prd, 'md', 'ui-design'),
    ('design/design_spec.md', '设计规范', generator.generate_prd, 'md', 'ui-design'),
]

# 阶段4: 技术设计（依赖需求分析，可并行）
stage4_tasks = [
    ('tech/architecture.md', '架构设计', generator.generate_prd, 'md', 'tech-architecture'),
    ('tech/api_spec.yaml', 'API设计', generator.generate_api_spec, 'yaml', 'api-design'),
    ('tech/database_schema.sql', '数据库设计', generator.generate_db_schema, 'sql', 'database'),
    ('tech/security_design.md', '安全设计', generator.generate_prd, 'md', 'security'),
]

# 阶段5: 后端开发（依赖技术设计）
stage5_tasks = [
    ('backend/main.py', '后端主程序', generator.generate_backend, 'py', 'backend-dev'),
    ('backend/models.py', '数据模型', generator.generate_backend, 'py', 'backend-dev'),
    ('backend/tests/test_api.py', '后端测试', generator.generate_backend, 'py', 'testing'),
]

# 阶段6: 前端开发（依赖UI设计和API设计）
stage6_tasks = [
    ('frontend/src/App.tsx', '前端主程序', generator.generate_frontend, 'tsx', 'frontend-dev'),
    ('frontend/src/components/Login.tsx', '登录组件', generator.generate_frontend, 'tsx', 'frontend-dev'),
    ('frontend/src/tests/App.test.tsx', '前端测试', generator.generate_frontend, 'tsx', 'testing'),
]

# 阶段7: 测试阶段（依赖后端和前端）
stage7_tasks = [
    ('tests/integration_test.py', '集成测试', generator.generate_backend, 'py', 'testing'),
    ('tests/performance_test.py', '性能测试', generator.generate_backend, 'py', 'testing'),
    ('tests/security_test.py', '安全测试', generator.generate_backend, 'py', 'security'),
]

# 阶段8: 部署阶段（依赖测试）
stage8_tasks = [
    ('deploy/Dockerfile', 'Docker配置', generator.generate_deployment, 'yaml', 'devops'),
    ('deploy/docker-compose.yaml', 'Docker Compose', generator.generate_deployment, 'yaml', 'devops'),
    ('deploy/.github/workflows/ci.yml', 'CI/CD配置', generator.generate_deployment, 'yaml', 'devops'),
    ('deploy/monitoring.yaml', '监控配置', generator.generate_deployment, 'yaml', 'monitoring'),
]

# 阶段9: 验收阶段（依赖部署）
stage9_tasks = [
    ('acceptance/functional_test.md', '功能验收', generator.generate_prd, 'md', 'testing'),
    ('acceptance/performance_test.md', '性能验收', generator.generate_prd, 'md', 'monitoring'),
    ('acceptance/security_test.md', '安全验收', generator.generate_prd, 'md', 'security'),
]

# 执行所有阶段
all_results = {}
total_start = time.time()

# 阶段1: 产品规划（串行）
results = run_stage('阶段1: 产品规划', stage1_tasks, max_workers=1)
all_results.update(results)

# 阶段2: 需求分析（串行）
results = run_stage('阶段2: 需求分析', stage2_tasks, max_workers=1)
all_results.update(results)

# 阶段3: UI/UX设计（并行）
results = run_stage('阶段3: UI/UX设计', stage3_tasks, max_workers=3)
all_results.update(results)

# 阶段4: 技术设计（并行）
results = run_stage('阶段4: 技术设计', stage4_tasks, max_workers=4)
all_results.update(results)

# 阶段5: 后端开发（并行）
results = run_stage('阶段5: 后端开发', stage5_tasks, max_workers=3)
all_results.update(results)

# 阶段6: 前端开发（并行）
results = run_stage('阶段6: 前端开发', stage6_tasks, max_workers=3)
all_results.update(results)

# 阶段7: 测试阶段（并行）
results = run_stage('阶段7: 测试阶段', stage7_tasks, max_workers=3)
all_results.update(results)

# 阶段8: 部署阶段（并行）
results = run_stage('阶段8: 部署阶段', stage8_tasks, max_workers=4)
all_results.update(results)

# 阶段9: 验收阶段（并行）
results = run_stage('阶段9: 验收阶段', stage9_tasks, max_workers=3)
all_results.update(results)

total_elapsed = time.time() - total_start

# 汇总结果
print('\n' + '='*70)
print('测试结果汇总')
print('='*70)

valid_count = sum(1 for r in all_results.values() if r.get('status') == 'valid')
mock_count = sum(1 for r in all_results.values() if r.get('status') == 'mock')
error_count = sum(1 for r in all_results.values() if r.get('status') == 'error')

print(f'总耗时: {total_elapsed:.0f}秒 ({total_elapsed/60:.1f}分钟)')
print(f'总文档数: {len(all_results)}')
print(f'有效产出: {valid_count}')
print(f'使用模板: {mock_count}')
print(f'失败: {error_count}')
print(f'完成率: {valid_count/len(all_results)*100:.1f}%')

# 按阶段统计
print('\n各阶段状态:')
stages_summary = {}
for filename, data in all_results.items():
    stage = filename.split('/')[0]
    if stage not in stages_summary:
        stages_summary[stage] = {'valid': 0, 'mock': 0, 'error': 0}
    stages_summary[stage][data.get('status', 'error')] += 1

for stage, counts in stages_summary.items():
    total = sum(counts.values())
    valid = counts.get('valid', 0)
    print(f'  {stage}: {valid}/{total} 有效')

# 保存测试报告
report = {
    'test_id': test_id,
    'timestamp': datetime.now().isoformat(),
    'requirement': requirement[:200] + '...',
    'total_time': total_elapsed,
    'results': all_results,
    'stages_summary': stages_summary,
    'summary': {
        'valid': valid_count,
        'mock': mock_count,
        'error': error_count,
        'total': len(all_results),
        'completion_rate': valid_count/len(all_results)*100
    }
}

report_path = f'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output/full_flow_test_report_{test_id}.json'
with open(report_path, 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print(f'\n测试报告: {report_path}')
print(f'产出物目录: {output_dir}')
print('='*70)
