#!/usr/bin/env python3
"""
设置 Windows 计划任务：每小时自动学习
"""

import os
import sys
import subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PYTHON_EXE = sys.executable
SCHEDULER_SCRIPT = os.path.join(SCRIPT_DIR, "high_freq_scheduler.py")


def create_scheduled_task():
    """创建 Windows 计划任务"""
    task_name = "AutoLearner_Hourly"
    
    # 删除已存在的任务
    print(f"检查任务 '{task_name}'...")
    subprocess.run(
        ["schtasks", "/delete", "/tn", task_name, "/f"],
        capture_output=True
    )
    
    # 创建新任务：每小时执行
    command = f'"{PYTHON_EXE}" "{SCHEDULER_SCRIPT}" --once'
    
    create_cmd = [
        "schtasks", "/create",
        "/tn", task_name,
        "/tr", command,
        "/sc", "hourly",
        "/st", "00:00",  # 从整点开始
        "/f"  # 强制创建
    ]
    
    print(f"创建计划任务: {task_name}")
    print(f"命令: {command}")
    print(f"频率: 每小时")
    
    result = subprocess.run(create_cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("\n✅ 计划任务创建成功！")
        print(f"   任务名称: {task_name}")
        print(f"   执行频率: 每小时")
        print(f"   脚本: {SCHEDULER_SCRIPT}")
        return True
    else:
        print(f"\n❌ 计划任务创建失败:")
        print(result.stderr)
        return False


def delete_scheduled_task():
    """删除计划任务"""
    task_name = "AutoLearner_Hourly"
    
    result = subprocess.run(
        f'schtasks /delete /tn "{task_name}" /f',
        shell=True,
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        print(f"✅ 任务 '{task_name}' 已删除")
    else:
        print(f"任务 '{task_name}' 不存在或删除失败")


def run_now():
    """立即运行一次"""
    print(f"\n立即执行学习任务...\n")
    subprocess.run([PYTHON_EXE, SCHEDULER_SCRIPT, "--once"])


def show_status():
    """显示状态"""
    print(f"\n显示当前状态...\n")
    subprocess.run([PYTHON_EXE, SCHEDULER_SCRIPT, "--status"])


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Auto-Learner 计划任务管理")
    parser.add_argument("--setup", action="store_true", help="设置每小时运行计划任务")
    parser.add_argument("--remove", action="store_true", help="删除计划任务")
    parser.add_argument("--run", action="store_true", help="立即运行一次")
    parser.add_argument("--status", action="store_true", help="显示学习状态")
    
    args = parser.parse_args()
    
    if args.setup:
        create_scheduled_task()
    elif args.remove:
        delete_scheduled_task()
    elif args.run:
        run_now()
    elif args.status:
        show_status()
    else:
        print("用法:")
        print("  --setup   设置每小时运行计划任务")
        print("  --remove  删除计划任务")
        print("  --run     立即运行一次")
        print("  --status  显示学习状态")


if __name__ == "__main__":
    main()
