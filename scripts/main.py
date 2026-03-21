#!/usr/bin/env python3
"""
Auto-Learner 主入口
统一管理：学习 → 编译知识 → 生成 Skill
"""

import sys
import os

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))


def run_learn():
    """运行学习流程"""
    from auto_learn import main as learn_main
    learn_main()


def run_compile():
    """运行知识编译"""
    import knowledge_compiler
    knowledge_compiler.compile_all_reports()


def run_auto_compile():
    """运行自动化编译流程（带 LLM 知识提取）"""
    import auto_pipeline
    auto_pipeline.run_full_pipeline()


def run_generate():
    """运行 Skill 生成"""
    import skill_generator
    skill_generator.generate_skill("requirement-analysis")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Auto-Learner v3.0 - 自学习 + 知识归纳 + Skill 生成"
    )
    parser.add_argument(
        "action",
        choices=["learn", "compile", "generate", "full", "auto"],
        help="执行的操作"
    )
    
    args = parser.parse_args()
    
    print("""
╔══════════════════════════════════════════════════════╗
║         🤖 Auto-Learner v3.0                         ║
║    学习 → 编译知识 → 生成 Skill                      ║
╚══════════════════════════════════════════════════════╝
""")
    
    if args.action == "learn":
        print("📚 阶段 1: 执行学习...\n")
        run_learn()
        
    elif args.action == "compile":
        print("📚 阶段 2: 编译知识图谱...\n")
        run_compile()
        
    elif args.action == "generate":
        print("📚 阶段 3: 生成 Skill...\n")
        run_generate()
        
    elif args.action == "full":
        print("📚 阶段 1: 执行学习...\n")
        run_learn()
        
        print("\n" + "="*50)
        input("📝 请补充学习报告中的核心知识点，然后按回车继续...")
        print("="*50 + "\n")
        
        print("📚 阶段 2: 编译知识图谱...\n")
        run_compile()
        
        print("\n" + "="*50)
        print("📚 阶段 3: 生成 Skill...\n")
        run_generate()
        
    elif args.action == "auto":
        print("📚 自动模式: LLM 知识提取 + 编译...\n")
        run_auto_compile()
        
        print("\n" + "="*50)
        print("📚 生成 Skill...\n")
        run_generate()


if __name__ == "__main__":
    main()
