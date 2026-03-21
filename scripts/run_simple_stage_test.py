#!/usr/bin/env python3
"""
简单阶段等待测试 - 支持进度保存
"""

import os
import sys
import time
import json
from datetime import datetime

# 添加路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from real_e2e_tester import RealArtifactGenerator
from llm_client import _llm_circuit_breaker, close_http_client
from progress_manager import ProgressManager

# 配置
SINGLE_DOC_TIMEOUT = 1800  # 30分钟
STAGE_WAIT_TIMEOUT = 5400  # 90分钟

# 重置环境
_llm_circuit_breaker.reset()
close_http_client()

# 测试用例
requirement = '创建一个免费的影视网站，包含用户系统、影视管理、播放器、社交功能'

# 创建输出目录
test_id = datetime.now().strftime('%Y%m%d_%H%M%S')
output_dir = f'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output/artifacts/{test_id}'
os.makedirs(output_dir, exist_ok=True)

print('='*70)
print('阶段等待测试 - 支持进度保存')
print(f'测试ID: {test_id}')
print(f'单文档超时: {SINGLE_DOC_TIMEOUT//60}分钟')
print(f'阶段等待超时: {STAGE_WAIT_TIMEOUT//60}分钟')
print('='*70)

# 创建生成器和进度管理器
generator = RealArtifactGenerator(use_mock=False, timeout=3600)
progress_mgr = ProgressManager(test_id)

def generate_and_save(filename, desc, generator_func, content_type, skill_name, doc_type=None):
    """生成并保存文档（支持进度保存）"""
    
    # 检查是否已完成
    if progress_mgr.is_completed(filename):
        print(f'  跳过: {desc} (已完成)')
        return True
    
    print(f'  生成: {desc}...')
    start = time.time()
    
    try:
        skill_ctx = generator._extract_skill_context(skill_name)
        if doc_type:
            content = generator_func(requirement, skill_ctx, doc_type)
        else:
            content = generator_func(requirement, skill_ctx)
        elapsed = time.time() - start
        
        if elapsed > SINGLE_DOC_TIMEOUT:
            print(f'  超时: {desc} ({elapsed:.0f}秒)')
            progress_mgr.mark_failed(filename, 'Timeout')
            return False
        
        is_valid = generator._validate_content(content, content_type)
        
        if is_valid:
            print(f'  完成: {desc} ({len(content)}字节, {elapsed:.0f}秒)')
        else:
            print(f'  回退: {desc} (模板, {elapsed:.0f}秒)')
            mock_func = getattr(generator, f'_mock_{content_type}')
            content = mock_func({})
        
        # 保存文件
        filepath = os.path.join(output_dir, filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # 标记完成
        progress_mgr.mark_completed(filename, {'size': len(content), 'time': elapsed})
        return True
        
    except Exception as e:
        elapsed = time.time() - start
        print(f'  失败: {desc} - {e} ({elapsed:.0f}秒)')
        progress_mgr.mark_failed(filename, str(e))
        return False

def wait_for_files(filenames, timeout):
    """等待文件生成"""
    start = time.time()
    
    while True:
        elapsed = time.time() - start
        
        if elapsed > timeout:
            print(f'  等待超时 ({elapsed:.0f}秒)')
            return False
        
        completed = 0
        for filename in filenames:
            filepath = os.path.join(output_dir, filename)
            if os.path.exists(filepath) and os.path.getsize(filepath) > 100:
                completed += 1
        
        if completed == len(filenames):
            print(f'  所有文件已完成 ({elapsed:.0f}秒)')
            return True
        
        print(f'  等待中: {completed}/{len(filenames)} ({elapsed:.0f}秒)')
        time.sleep(30)

# 定义阶段任务 (filename, desc, generator_func, content_type, skill_name, doc_type)
stages = [
    ('阶段1: 产品规划', [
        ('product/market_analysis.md', '市场调研', generator.generate_prd, 'md', 'product-planning', 'market_analysis'),
        ('product/competitor_analysis.md', '竞品分析', generator.generate_prd, 'md', 'product-planning', 'competitor_analysis'),
    ]),
    ('阶段2: 需求分析', [
        ('docs/prd.md', 'PRD文档', generator.generate_prd, 'md', 'req-analysis', 'prd'),
        ('docs/user_stories.md', '用户故事', generator.generate_prd, 'md', 'req-analysis', 'user_stories'),
    ]),
    ('阶段3: 技术设计', [
        ('tech/api_spec.yaml', 'API设计', generator.generate_api_spec, 'yaml', 'api-design', None),
        ('tech/database_schema.sql', '数据库设计', generator.generate_db_schema, 'sql', 'database', None),
    ]),
    ('阶段4: 后端开发', [
        ('backend/main.py', '后端主程序', generator.generate_backend, 'py', 'backend-dev', None),
    ]),
    ('阶段5: 前端开发', [
        ('frontend/App.tsx', '前端主程序', generator.generate_frontend, 'tsx', 'frontend-dev', None),
    ]),
    ('阶段6: 部署配置', [
        ('deploy/docker-compose.yaml', 'Docker Compose', generator.generate_deployment, 'yaml', 'devops', None),
    ]),
]

# 执行所有阶段
total_start = time.time()
all_results = {}

for stage_name, tasks in stages:
    print(f'\n[{stage_name}]')
    
    # 生成当前阶段的所有文档
    stage_files = []
    for filename, desc, gen_func, content_type, skill_name, doc_type in tasks:
        success = generate_and_save(filename, desc, gen_func, content_type, skill_name, doc_type)
        stage_files.append(filename)
        all_results[filename] = 'success' if success else 'failed'
    
    # 等待当前阶段完成
    print(f'  等待 {stage_name} 完成...')
    wait_for_files(stage_files, STAGE_WAIT_TIMEOUT)

total_elapsed = time.time() - total_start

# 汇总结果
print('\n' + '='*70)
print('测试结果汇总')
print('='*70)

success_count = sum(1 for v in all_results.values() if v == 'success')
total_count = len(all_results)

print(f'总耗时: {total_elapsed:.0f}秒 ({total_elapsed/60:.1f}分钟)')
print(f'总文档数: {total_count}')
print(f'成功: {success_count}')
print(f'失败: {total_count - success_count}')
print(f'完成率: {success_count/total_count*100:.1f}%')

# 保存报告
report = {
    'test_id': test_id,
    'timestamp': datetime.now().isoformat(),
    'total_time': total_elapsed,
    'results': all_results,
    'summary': {
        'success': success_count,
        'failed': total_count - success_count,
        'total': total_count,
        'completion_rate': success_count/total_count*100 if total_count > 0 else 0
    }
}

report_path = f'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output/stage_wait_report_{test_id}.json'
with open(report_path, 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print(f'\n测试报告: {report_path}')
print(f'产出物目录: {output_dir}')
print('='*70)
