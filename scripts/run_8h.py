#!/usr/bin/env python3
"""
Auto-Learner 8小时执行脚本
运行8小时后自动停止
"""
import sys
import os
import subprocess
from datetime import datetime, timedelta

from config import PATHS
SKILL_DIR = PATHS["skill_dir"]
SCRIPT = os.path.join(SKILL_DIR, "scripts", "continuous_learner.py")
LOG_FILE = os.path.join(SKILL_DIR, "output", "learning_8h.log")


def main():
    start_time = datetime.now()
    deadline = start_time + timedelta(hours=8)
    
    print(f"""
============================================================
        Auto-Learner 8小时执行脚本
============================================================
  开始时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}
  截止时间: {deadline.strftime('%Y-%m-%d %H:%M:%S')}
  日志文件: {LOG_FILE}
============================================================
    """)
    
    env = os.environ.copy()
    env['DEADLINE_HOUR'] = str(deadline.hour)
    
    cmd = [sys.executable, SCRIPT, '-w', '2']
    
    with open(LOG_FILE, 'a', encoding='utf-8') as log:
        log.write(f"\n{'='*60}\n")
        log.write(f"开始: {start_time.isoformat()}\n")
        log.write(f"截止: {deadline.isoformat()}\n")
        log.write(f"{'='*60}\n\n")
        log.flush()
        
        process = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
        
        print(f"进程已启动 PID: {process.pid}")
        print("按 Ctrl+C 安全停止...")
        
        try:
            return_code = process.wait()
            print(f"\n进程结束，退出码: {return_code}")
        except KeyboardInterrupt:
            print("\n用户中断...")
            process.terminate()
            process.wait(timeout=10)


if __name__ == "__main__":
    main()
