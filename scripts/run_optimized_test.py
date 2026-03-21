#!/usr/bin/env python3
"""
优化版真实流程测试 - 支持并行和10分钟超时
"""

import os
import sys
import time
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from real_e2e_tester import RealArtifactGenerator
from llm_client import _llm_circuit_breaker, close_http_client

# 重置环境
_llm_circuit_breaker.reset()
close_http_client()

# 超时设置（秒）
SINGLE_DOC_TIMEOUT = 600  # 单个文档10分钟超时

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
print('优化版真实流程测试')
print(f'测试ID: {test_id}')
print(f'单文档超时: {SINGLE_DOC_TIMEOUT}秒 (10分钟)')
print('='*70)

# 创建生成器
generator = RealArtifactGenerator(use_mock=False, timeout=3600)

def generate_with_timeout(task_info, timeout=SINGLE_DOC_TIMEOUT):
    """带超时的文档生成"""
    filename, desc, generator_func, content_type, skill_name = task_info
    
    print(f'  启动: {desc}...')
    start = time.time()
    
    try:
        skill_ctx = generator._extract_skill_context(skill_name)
        content = generator_func(requirement, skill_ctx)
        elapsed = time.time() - start
        
        if elapsed > timeout:
            print(f'  超时: {desc} ({elapsed:.0f}秒 > {timeout}秒)')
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

# 核心产出物任务（按真实开发流程）
# 格式: (filename, desc, generator_func, content_type, skill_name)

# 阶段1: 需求分析（独立）
stage1_tasks = [
    ('prd.md', 'PRD文档', generator.generate_prd, 'md', 'req-analysis'),
]

# 阶段2: 设计阶段（可并行）
stage2_tasks = [
    ('api_spec.yaml', 'API规格', generator.generate_api_spec, 'yaml', 'api-design'),
    ('database_schema.sql', '数据库结构', generator.generate_db_schema, 'sql', 'database'),
]

# 阶段3: 开发阶段（可并行）
stage3_tasks = [
    ('backend/main.py', '后端代码', generator.generate_backend, 'py', 'backend-dev'),
    ('frontend/App.tsx', '前端代码', generator.generate_frontend, 'tsx', 'frontend-dev'),
]

# 阶段4: 部署阶段（独立）
stage4_tasks = [
    ('docker-compose.yaml', '部署配置', generator.generate_deployment, 'yaml', 'devops'),
]

all_results = {}
total_start = time.time()

# 阶段1: 需求分析
print('\n[阶段1] 需求分析')
print('-'*50)
for task in stage1_tasks:
    filename, content, status, elapsed = generate_with_timeout(task)
    save_document(filename, content)
    all_results[filename] = {'status': status, 'size': len(content) if content else 0, 'time': elapsed}

# 阶段2: 设计阶段（并行）
print('\n[阶段2] 设计阶段（并行）')
print('-'*50)
with ThreadPoolExecutor(max_workers=2) as executor:
    futures = {executor.submit(generate_with_timeout, task): task for task in stage2_tasks}
    for future in as_completed(futures):
        filename, content, status, elapsed = future.result()
        save_document(filename, content)
        all_results[filename] = {'status': status, 'size': len(content) if content else 0, 'time': elapsed}

# 阶段3: 开发阶段（并行）
print('\n[阶段3] 开发阶段（并行）')
print('-'*50)
with ThreadPoolExecutor(max_workers=2) as executor:
    futures = {executor.submit(generate_with_timeout, task): task for task in stage3_tasks}
    for future in as_completed(futures):
        filename, content, status, elapsed = future.result()
        save_document(filename, content)
        all_results[filename] = {'status': status, 'size': len(content) if content else 0, 'time': elapsed}

# 阶段4: 部署阶段
print('\n[阶段4] 部署阶段')
print('-'*50)
for task in stage4_tasks:
    filename, content, status, elapsed = generate_with_timeout(task)
    save_document(filename, content)
    all_results[filename] = {'status': status, 'size': len(content) if content else 0, 'time': elapsed}

total_elapsed = time.time() - total_start

# 汇总结果
print('\n' + '='*70)
print('测试结果汇总')
print('='*70)

valid_count = sum(1 for r in all_results.values() if r.get('status') == 'valid')
mock_count = sum(1 for r in all_results.values() if r.get('status') == 'mock')
timeout_count = sum(1 for r in all_results.values() if r.get('status') == 'timeout')
error_count = sum(1 for r in all_results.values() if r.get('status') == 'error')

print(f'总耗时: {total_elapsed:.0f}秒 ({total_elapsed/60:.1f}分钟)')
print(f'总文档数: {len(all_results)}')
print(f'有效产出: {valid_count}')
print(f'使用模板: {mock_count}')
print(f'超时: {timeout_count}')
print(f'失败: {error_count}')
print(f'完成率: {valid_count/len(all_results)*100:.1f}%')

print('\n各文档状态:')
for filename, data in all_results.items():
    status = data.get('status', 'unknown')
    size = data.get('size', 0)
    time_sec = data.get('time', 0)
    
    if status == 'valid':
        print(f'  [OK] {filename}: {size}字节 ({time_sec:.0f}秒)')
    elif status == 'mock':
        print(f'  [MOCK] {filename}: {size}字节 ({time_sec:.0f}秒)')
    elif status == 'timeout':
        print(f'  [TIMEOUT] {filename}: {time_sec:.0f}秒')
    else:
        print(f'  [ERROR] {filename}')

# 保存测试报告
report = {
    'test_id': test_id,
    'timestamp': datetime.now().isoformat(),
    'single_doc_timeout': SINGLE_DOC_TIMEOUT,
    'total_time': total_elapsed,
    'results': all_results,
    'summary': {
        'valid': valid_count,
        'mock': mock_count,
        'timeout': timeout_count,
        'error': error_count,
        'total': len(all_results),
        'completion_rate': valid_count/len(all_results)*100
    }
}

report_path = f'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output/optimized_test_report_{test_id}.json'
with open(report_path, 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print(f'\n测试报告: {report_path}')
print(f'产出物目录: {output_dir}')
print('='*70)
