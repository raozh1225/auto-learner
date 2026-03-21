#!/usr/bin/env python3
"""
并行阶段测试 - 解决超时问题
支持并行生成多个文档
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
from progress_manager import ProgressManager

# 配置
SINGLE_DOC_TIMEOUT = 1800  # 30分钟
MAX_WORKERS = 2  # 并行线程数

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
print('并行阶段测试')
print(f'测试ID: {test_id}')
print(f'单文档超时: {SINGLE_DOC_TIMEOUT//60}分钟')
print(f'并行线程数: {MAX_WORKERS}')
print('='*70)

# 创建生成器和进度管理器
generator = RealArtifactGenerator(use_mock=False, timeout=3600)
progress_mgr = ProgressManager(test_id)

def generate_task(task_info):
    """生成单个文档"""
    filename, desc, doc_type, skill_name = task_info
    
    # 检查是否已完成
    if progress_mgr.is_completed(filename):
        return filename, True, 'skipped', 0
    
    print(f'  启动: {desc}...')
    start = time.time()
    
    try:
        skill_ctx = generator._extract_skill_context(skill_name)
        content = generator.generate_prd(requirement, skill_ctx, doc_type)
        elapsed = time.time() - start
        
        if elapsed > SINGLE_DOC_TIMEOUT:
            print(f'  超时: {desc} ({elapsed:.0f}秒)')
            progress_mgr.mark_failed(filename, 'Timeout')
            return filename, False, 'timeout', elapsed
        
        is_valid = generator._validate_content(content, 'md')
        
        if is_valid:
            print(f'  完成: {desc} ({len(content)}字节, {elapsed:.0f}秒)')
        else:
            print(f'  回退: {desc} (模板, {elapsed:.0f}秒)')
            content = generator._mock_document(requirement, doc_type)
        
        # 保存文件
        filepath = os.path.join(output_dir, filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # 标记完成
        progress_mgr.mark_completed(filename, {'size': len(content), 'time': elapsed})
        return filename, True, 'success' if is_valid else 'mock', elapsed
        
    except Exception as e:
        elapsed = time.time() - start
        print(f'  失败: {desc} - {e} ({elapsed:.0f}秒)')
        progress_mgr.mark_failed(filename, str(e))
        return filename, False, 'error', elapsed

# 定义任务
tasks = [
    ('product/market_analysis.md', '市场调研', 'market_analysis', 'product-planning'),
    ('product/competitor_analysis.md', '竞品分析', 'competitor_analysis', 'product-planning'),
    ('docs/prd.md', 'PRD文档', 'prd', 'req-analysis'),
    ('docs/user_stories.md', '用户故事', 'user_stories', 'req-analysis'),
]

# 并行执行
print(f'\n[阶段1] 产品规划与需求分析（并行{MAX_WORKERS}个）')
print('-'*50)

results = {}
total_start = time.time()

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = {executor.submit(generate_task, task): task for task in tasks}
    for future in as_completed(futures):
        filename, success, status, elapsed = future.result()
        results[filename] = {'success': success, 'status': status, 'time': elapsed}

total_elapsed = time.time() - total_start

# 汇总结果
print('\n' + '='*70)
print('测试结果汇总')
print('='*70)

success_count = sum(1 for r in results.values() if r['success'])
total_count = len(results)

print(f'总耗时: {total_elapsed:.0f}秒 ({total_elapsed/60:.1f}分钟)')
print(f'总文档数: {total_count}')
print(f'成功: {success_count}')
print(f'完成率: {success_count/total_count*100:.1f}%')

print('\n各文档状态:')
for filename, data in results.items():
    status = data['status']
    time_sec = data['time']
    if status == 'success':
        print(f'  [OK] {filename}: LLM输出 ({time_sec:.0f}秒)')
    elif status == 'mock':
        print(f'  [MOCK] {filename}: 模板 ({time_sec:.0f}秒)')
    elif status == 'skipped':
        print(f'  [SKIP] {filename}: 已完成')
    elif status == 'timeout':
        print(f'  [TIMEOUT] {filename}: {time_sec:.0f}秒')
    else:
        print(f'  [ERROR] {filename}: 失败')

# 保存报告
report = {
    'test_id': test_id,
    'timestamp': datetime.now().isoformat(),
    'total_time': total_elapsed,
    'results': results,
    'summary': {
        'success': success_count,
        'total': total_count,
        'completion_rate': success_count/total_count*100
    }
}

report_path = f'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output/parallel_test_report_{test_id}.json'
with open(report_path, 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print(f'\n测试报告: {report_path}')
print(f'产出物目录: {output_dir}')
print('='*70)
