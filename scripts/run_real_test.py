#!/usr/bin/env python3
"""
真实LLM测试脚本 - 高效版本
"""

import os
import sys
import time
import json
from datetime import datetime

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

print('='*60)
print('真实LLM测试 - 复杂用例')
print(f'测试ID: {test_id}')
print(f'输出目录: {output_dir}')
print('='*60)

# 创建生成器
generator = RealArtifactGenerator(use_mock=False, timeout=3600)

# 文档生成任务
tasks = [
    ('prd.md', 'PRD文档', generator.generate_prd, 'md'),
    ('api_spec.yaml', 'API规格', generator.generate_api_spec, 'yaml'),
    ('database_schema.sql', '数据库结构', generator.generate_db_schema, 'sql'),
    ('backend/main.py', '后端代码', generator.generate_backend, 'py'),
    ('frontend/App.tsx', '前端代码', generator.generate_frontend, 'tsx'),
    ('docker-compose.yaml', '部署配置', generator.generate_deployment, 'yaml'),
]

results = {}
total_start = time.time()

for i, (filename, desc, generator_func, content_type) in enumerate(tasks):
    print(f'\n[{i+1}/{len(tasks)}] {desc}...')
    start = time.time()
    
    try:
        # 生成内容
        content = generator_func(requirement, {})
        elapsed = time.time() - start
        
        # 验证内容
        is_valid = generator._validate_content(content, content_type)
        
        if is_valid:
            print(f'    ✅ 有效 ({len(content)}字节, {elapsed:.2f}秒)')
            results[filename] = {'status': 'valid', 'size': len(content), 'time': elapsed}
        else:
            print(f'    ⚠️ 无效，使用模板 ({len(content)}字节, {elapsed:.2f}秒)')
            content = getattr(generator, f'_mock_{content_type}')({})
            results[filename] = {'status': 'mock', 'size': len(content), 'time': elapsed}
        
        # 保存文件
        filepath = os.path.join(output_dir, filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
            
    except Exception as e:
        elapsed = time.time() - start
        print(f'    ❌ 失败: {e} ({elapsed:.2f}秒)')
        results[filename] = {'status': 'error', 'error': str(e), 'time': elapsed}

total_elapsed = time.time() - total_start

# 汇总结果
print('\n' + '='*60)
print('测试结果汇总')
print('='*60)

valid_count = sum(1 for r in results.values() if r.get('status') == 'valid')
mock_count = sum(1 for r in results.values() if r.get('status') == 'mock')
error_count = sum(1 for r in results.values() if r.get('status') == 'error')

print(f'总耗时: {total_elapsed:.2f}秒')
print(f'有效产出: {valid_count}/{len(tasks)}')
print(f'使用模板: {mock_count}/{len(tasks)}')
print(f'失败: {error_count}/{len(tasks)}')

for filename, data in results.items():
    status = data.get('status', 'unknown')
    if status == 'valid':
        icon = '✅'
        info = f'{data.get("size", 0)}字节'
    elif status == 'mock':
        icon = '⚠️'
        info = f'{data.get("size", 0)}字节 (模板)'
    else:
        icon = '❌'
        info = data.get('error', '未知错误')
    print(f'  {icon} {filename}: {info}')

# 保存测试报告
report = {
    'test_id': test_id,
    'timestamp': datetime.now().isoformat(),
    'requirement': requirement[:200] + '...',
    'total_time': total_elapsed,
    'results': results,
    'summary': {
        'valid': valid_count,
        'mock': mock_count,
        'error': error_count,
        'total': len(tasks)
    }
}

report_path = f'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output/test_report_{test_id}.json'
with open(report_path, 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print(f'\n测试报告: {report_path}')
print(f'产出物目录: {output_dir}')
print('='*60)
