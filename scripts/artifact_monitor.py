#!/usr/bin/env python3
"""
产出物监听器 - 实时监控产出物生成情况
"""

import os
import sys
import time
import json
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# 产出物目录
ARTIFACTS_DIR = 'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output/artifacts'

class ArtifactHandler(FileSystemEventHandler):
    """产出物文件事件处理器"""
    
    def __init__(self):
        self.events = []
        self.start_time = time.time()
    
    def on_created(self, event):
        """文件创建事件"""
        if event.is_directory:
            return
        
        elapsed = time.time() - self.start_time
        filepath = event.src_path
        filename = os.path.basename(filepath)
        rel_path = os.path.relpath(filepath, ARTIFACTS_DIR)
        
        # 获取文件信息
        try:
            size = os.path.getsize(filepath)
            
            # 读取文件内容进行分析
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 分析内容质量
            quality = self._analyze_quality(content, filename)
            
            print(f'\n[{elapsed:.0f}秒] 新文件: {rel_path}')
            print(f'  大小: {size} 字节')
            print(f'  质量: {quality["status"]}')
            if quality.get('issues'):
                print(f'  问题: {", ".join(quality["issues"])}')
            
            # 记录事件
            self.events.append({
                'time': datetime.now().isoformat(),
                'elapsed': elapsed,
                'file': rel_path,
                'size': size,
                'quality': quality
            })
            
        except Exception as e:
            print(f'[{elapsed:.0f}秒] 文件创建: {rel_path} (分析失败: {e})')
    
    def on_modified(self, event):
        """文件修改事件"""
        if event.is_directory:
            return
        
        elapsed = time.time() - self.start_time
        filepath = event.src_path
        rel_path = os.path.relpath(filepath, ARTIFACTS_DIR)
        
        try:
            size = os.path.getsize(filepath)
            print(f'[{elapsed:.0f}秒] 文件更新: {rel_path} ({size}字节)')
        except:
            pass
    
    def _analyze_quality(self, content: str, filename: str) -> dict:
        """分析内容质量"""
        issues = []
        
        if not content:
            return {'status': '空文件', 'issues': ['内容为空']}
        
        # 检查reasoning_content
        reasoning_indicators = [
            'Thinking Process:',
            '**Analyze the',
            '**Determine the',
            '**Draft Options',
            'Let me',
            'I need to',
        ]
        
        for indicator in reasoning_indicators:
            if indicator in content[:500]:
                issues.append('包含reasoning_content')
                break
        
        # 检查内容长度
        if len(content) < 100:
            issues.append('内容过短')
        
        # 检查文件类型
        ext = filename.split('.')[-1] if '.' in filename else ''
        
        if ext == 'md':
            if '#' not in content:
                issues.append('缺少标题结构')
        elif ext == 'yaml':
            if 'openapi:' not in content.lower() and 'version:' not in content.lower():
                issues.append('缺少YAML结构')
        elif ext == 'sql':
            if 'CREATE TABLE' not in content.upper():
                issues.append('缺少SQL结构')
        elif ext == 'py':
            if 'def ' not in content and 'class ' not in content:
                issues.append('缺少Python代码结构')
        
        # 判断整体质量
        if not issues:
            status = '优秀'
        elif len(issues) == 1 and issues[0] == '内容过短':
            status = '一般'
        else:
            status = '需要改进'
        
        return {'status': status, 'issues': issues}
    
    def get_summary(self):
        """获取汇总信息"""
        total = len(self.events)
        excellent = sum(1 for e in self.events if e['quality']['status'] == '优秀')
        good = sum(1 for e in self.events if e['quality']['status'] == '一般')
        poor = sum(1 for e in self.events if e['quality']['status'] == '需要改进')
        
        return {
            'total': total,
            'excellent': excellent,
            'good': good,
            'poor': poor,
            'elapsed': time.time() - self.start_time
        }

def main():
    """主函数"""
    print('='*70)
    print('产出物监听器')
    print(f'监听目录: {ARTIFACTS_DIR}')
    print('='*70)
    
    # 创建事件处理器
    handler = ArtifactHandler()
    
    # 创建观察者
    observer = Observer()
    observer.schedule(handler, ARTIFACTS_DIR, recursive=True)
    
    # 启动观察者
    observer.start()
    print('\n监听已启动，等待产出物生成...')
    print('按 Ctrl+C 停止监听\n')
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print('\n\n停止监听...')
        observer.stop()
        
        # 输出汇总
        summary = handler.get_summary()
        print('\n' + '='*70)
        print('监听汇总')
        print('='*70)
        print(f'监听时长: {summary["elapsed"]:.0f}秒')
        print(f'总文件数: {summary["total"]}')
        print(f'优秀: {summary["excellent"]}')
        print(f'一般: {summary["good"]}')
        print(f'需要改进: {summary["poor"]}')
        
        # 保存事件记录
        report_path = f'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output/artifact_monitor_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump({
                'summary': summary,
                'events': handler.events
            }, f, ensure_ascii=False, indent=2)
        
        print(f'\n监听报告: {report_path}')
    
    observer.join()

if __name__ == '__main__':
    main()
