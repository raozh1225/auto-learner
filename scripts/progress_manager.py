#!/usr/bin/env python3
"""
进度管理器 - 支持测试进度保存和恢复
"""

import os
import json
from datetime import datetime

class ProgressManager:
    """进度管理器"""
    
    def __init__(self, test_id: str, output_dir: str = None):
        self.test_id = test_id
        self.output_dir = output_dir or f'C:/Users/Administrator/.openclaw-autoclaw/workspace/auto-learner/output'
        self.progress_file = os.path.join(self.output_dir, f'progress_{test_id}.json')
        self.progress = self._load()
    
    def _load(self) -> dict:
        """加载进度"""
        if os.path.exists(self.progress_file):
            try:
                with open(self.progress_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _save(self):
        """保存进度"""
        os.makedirs(os.path.dirname(self.progress_file), exist_ok=True)
        with open(self.progress_file, 'w', encoding='utf-8') as f:
            json.dump(self.progress, f, ensure_ascii=False, indent=2)
    
    def mark_completed(self, task: str, result: dict = None):
        """标记任务完成"""
        self.progress[task] = {
            'status': 'completed',
            'timestamp': datetime.now().isoformat(),
            'result': result or {}
        }
        self._save()
    
    def mark_failed(self, task: str, error: str = None):
        """标记任务失败"""
        self.progress[task] = {
            'status': 'failed',
            'timestamp': datetime.now().isoformat(),
            'error': error or 'Unknown error'
        }
        self._save()
    
    def is_completed(self, task: str) -> bool:
        """检查任务是否完成"""
        return task in self.progress and self.progress[task].get('status') == 'completed'
    
    def is_failed(self, task: str) -> bool:
        """检查任务是否失败"""
        return task in self.progress and self.progress[task].get('status') == 'failed'
    
    def get_completed_tasks(self) -> list:
        """获取已完成的任务列表"""
        return [task for task, data in self.progress.items() if data.get('status') == 'completed']
    
    def get_failed_tasks(self) -> list:
        """获取失败的任务列表"""
        return [task for task, data in self.progress.items() if data.get('status') == 'failed']
    
    def get_summary(self) -> dict:
        """获取进度汇总"""
        completed = len(self.get_completed_tasks())
        failed = len(self.get_failed_tasks())
        total = len(self.progress)
        
        return {
            'test_id': self.test_id,
            'total': total,
            'completed': completed,
            'failed': failed,
            'progress_rate': completed / total * 100 if total > 0 else 0
        }
    
    def clear(self):
        """清除进度"""
        self.progress = {}
        if os.path.exists(self.progress_file):
            os.remove(self.progress_file)


if __name__ == '__main__':
    # 测试
    pm = ProgressManager('test_001')
    pm.mark_completed('task_1', {'size': 100})
    pm.mark_completed('task_2', {'size': 200})
    pm.mark_failed('task_3', 'Timeout')
    
    print(f'已完成: {pm.get_completed_tasks()}')
    print(f'已失败: {pm.get_failed_tasks()}')
    print(f'汇总: {pm.get_summary()}')
