#!/usr/bin/env python3
"""
Auto-Learner 全量学习运行器
持续运行直到明天早上8点，错误自动重试
"""
import sys
import os
import time
import traceback

from config import PATHS
SKILL_DIR = PATHS["skill_dir"]
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))

def main():
    from continuous_learner import run_continuous_learning
    from logger import logger
    
    max_workers = 2
    max_retries = 5
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            print(f"""
╔══════════════════════════════════════════════════════════╗
║        Auto-Learner 全量学习启动                        ║
║        并发数: {max_workers}                                          ║
║        目标: 全量学习所有主题                             ║
╚══════════════════════════════════════════════════════════╝
            """)
            
            run_continuous_learning(max_workers=max_workers)
            
            print("\n✅ 所有主题学习完成!")
            break
            
        except KeyboardInterrupt:
            print("\n\n用户中断，保存进度后退出")
            break
            
        except Exception as e:
            retry_count += 1
            error_msg = traceback.format_exc()
            print(f"""
╔══════════════════════════════════════════════════════════╗
║        ❌ 第 {retry_count} 次错误                               ║
╚══════════════════════════════════════════════════════════╝
错误: {e}
{error_msg}
""")
            
            if retry_count >= max_retries:
                print(f"❌ 达到最大重试次数 {max_retries}，退出")
                break
            
            print(f"⏳ 10秒后重试...")
            time.sleep(10)
    
    print("\n📊 学习任务结束")

if __name__ == "__main__":
    main()