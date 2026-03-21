#!/usr/bin/env python3
"""
并行真实LLM测试脚本
支持根据开发流程并行生成产出物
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
print('并行真实LLM测试 - 复杂用例')
print(f'测试ID: {test_id}')
print(f'输出目录: {output_dir}')
print('='*70)

# 创建生成器
generator = RealArtifactGenerator(use_mock=False, timeout=3600)

def generate_document(task_info):
    """生成单个文档"""
    filename, desc, generator_func, content_type, skill_name = task_info
    
    print(f'  启动生成: {desc}...')
    start = time.time()
    
    try:
        skill_ctx = generator._extract_skill_context(skill_name)
        content = generator_func(requirement, skill_ctx)
        elapsed = time.time() - start
        
        is_valid = generator._validate_content(content, content_type)
        
        if is_valid:
            print(f'  ✅ {desc}: 有效 ({len(content)}字节, {elapsed:.2f}秒)')
            return filename, content, 'valid', elapsed
        else:
            print(f'  ⚠️ {desc}: 无效，使用模板 ({elapsed:.2f}秒)')
            mock_func = getattr(generator, f'_mock_{content_type}')
            content = mock_func({})
            return filename, content, 'mock', elapsed
            
    except Exception as e:
        elapsed = time.time() - start
        print(f'  ❌ {desc}: 失败 - {e} ({elapsed:.2f}秒)')
        return filename, None, 'error', elapsed

def save_document(filename, content):
    """保存文档"""
    if content:
        filepath = os.path.join(output_dir, filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

# 定义任务（按开发流程分阶段）
# 阶段1：PRD（必须先完成）
stage1_tasks = [
    ('prd.md', 'PRD文档', generator.generate_prd, 'md', 'req-analysis'),
]

# 阶段2：API和数据库（可并行，依赖PRD）
stage2_tasks = [
    ('api_spec.yaml', 'API规格', generator.generate_api_spec, 'yaml', 'api-design'),
    ('database_schema.sql', '数据库结构', generator.generate_db_schema, 'sql', 'database'),
]

# 阶段3：后端和前端（可并行，依赖API）
stage3_tasks = [
    ('backend/main.py', '后端代码', generator.generate_backend, 'py', 'backend-dev'),
    ('frontend/App.tsx', '前端代码', generator.generate_frontend, 'tsx', 'frontend-dev'),
]

# 阶段4：部署配置（依赖后端和前端）
stage4_tasks = [
    ('docker-compose.yaml', '部署配置', generator.generate_deployment, 'yaml', 'devops'),
]

all_results = {}
total_start = time.time()

# 阶段1：PRD
print('\n[阶段1] 生成PRD文档...')
for task in stage1_tasks:
    filename, content, status, elapsed = generate_document(task)
    save_document(filename, content)
    all_results[filename] = {'status': status, 'size': len(content) if content else 0, 'time': elapsed}

# 阶段2：API和数据库（并行）
print('\n[阶段2] 并行生成API规格和数据库结构...')
with ThreadPoolExecutor(max_workers=2) as executor:
    futures = {executor.submit(generate_document, task): task for task in stage2_tasks}
    for future in as_completed(futures):
        filename, content, status, elapsed = future.result()
        save_document(filename, content)
        all_results[filename] = {'status': status, 'size': len(content) if content else 0, 'time': elapsed}

# 阶段3：后端和前端（并行）
print('\n[阶段3] 并行生成后端和前端代码...')
with ThreadPoolExecutor(max_workers=2) as executor:
    futures = {executor.submit(generate_document, task): task for task in stage3_tasks}
    for future in as_completed(futures):
        filename, content, status, elapsed = future.result()
        save_document(filename, content)
        all_results[filename] = {'status': status, 'size': len(content) if content else 0, 'time': elapsed}

# 阶段4：部署配置
print('\n[阶段4] 生成部署配置...')
for task in stage4_tasks:
    filename, content, status, elapsed = generate_document(task)
    save_document(filename, content)
    all_results[filename] = {'status': status, 'size': len(content) if content else 0, 'time': elapsed}

total_elapsed = time.time() - total_start

# 汇总结果
print('\n' + '='*70)
print('测试结果汇总')
print('='*70)

valid_count = sum(1 for r in all_results.values() if r.get('status') == 'valid')
mock_count = sum(1 for r in all_results.values() if r.get('status') == 'mock')
error_count = sum(1 for r in all_results.values() if r.get('status') == 'error')

print(f'总耗时: {total_elapsed:.2f}秒')
print(f'有效产出: {valid_count}/{len(all_results)}')
print(f'使用模板: {mock_count}/{len(all_results)}')
print(f'失败: {error_count}/{len(all_results)}')

print('\n各文档状态:')
for filename, data in all_results.items():
    status = data.get('status', 'unknown')
    if status == 'valid':
        icon = 'OK'
        info = f'{data.get("size", 0)}字节'
    elif status == 'mock':
        icon = 'MOCK'
        info = f'{data.get("size", 0)}字节 (模板)'
    else:
        icon = 'ERR'
        info = '失败'
    print(f'  [{icon}] {filename}: {info}')

# 保存测试报告
report = {
    'test_id': test_id,
    'timestamp': datetime.now().isoformat(),
    'requirement': requirement[:200] + '...',
    'total_time': total_elapsed,
    'results': all_results,
    'summary': {
        'valid': valid_count,
        'mock': mock_count,
        'error': error_count,
        'total': len(all_results)
    }
}

report_path = f'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output/parallel_test_report_{test_id}.json'
with open(report_path, 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print(f'\n测试报告: {report_path}')
print(f'产出物目录: {output_dir}')
print('='*70)
