#!/usr/bin/env python3
"""
improve_low_skills.py - 增强低质量 Skills 的内容
"""

import json
import os
import sys
from datetime import datetime

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

SKILLS_OUTPUT = r"C:\Users\Administrator\.openclaw-autoclaw\skills"


RELEASE_ENHANCEMENTS = {
    "best_practices": [
        "使用渐进式灰度策略，先发布1%流量验证核心功能",
        "建立完善的监控告警体系，实时观察关键指标变化",
        "灰度发布期间保持回滚能力，确保问题快速恢复",
        "A/B测试需要足够的样本量和统计显著性",
        "使用功能开关控制发布节奏，支持热部署",
        "版本号遵循语义化版本规范(SemVer)",
        "发布前执行冒烟测试，确保基本功能可用",
        "记录发布过程和变更内容，便于问题追溯",
        "建立发布窗口制度，控制非工作时间发布",
        "发布后进行健康检查，确认服务正常"
    ],
    "concepts": [
        "灰度发布(Canary Release)",
        "蓝绿部署(Blue-Green Deployment)",
        "A/B测试",
        "功能开关(Feature Flag)",
        "回滚策略",
        "滚动更新(Rolling Update)",
        "流量镜像(Traffic Mirroring)",
        "金丝雀分析(Canary Analysis)",
        "渐进式发布",
        "发布窗口(Release Window)"
    ],
    "templates": [
        "发布检查清单",
        "回滚预案模板",
        "灰度发布方案",
        "A/B测试方案"
    ]
}

SECURITY_ENHANCEMENTS = {
    "best_practices": [
        "使用OWASP Top 10作为安全开发基线",
        "对所有用户输入进行严格的验证和过滤",
        "实施最小权限原则，控制访问范围",
        "敏感数据加密存储，传输使用HTTPS",
        "定期进行安全漏洞扫描和渗透测试",
        "建立安全事件响应流程",
        "使用安全的认证和授权机制",
        "记录安全日志，便于审计追踪",
        "依赖库保持更新，修复已知漏洞",
        "代码审查包含安全检查项"
    ],
    "concepts": [
        "OWASP Top 10",
        "SQL注入防护",
        "XSS跨站脚本攻击",
        "CSRF跨站请求伪造",
        "身份认证与授权",
        "加密算法选择",
        "安全Headers配置",
        "漏洞扫描工具",
        "渗透测试方法论",
        "安全编码规范"
    ],
    "templates": [
        "安全检查清单",
        "漏洞修复报告",
        "渗透测试方案",
        "安全评审模板"
    ]
}


def clean_skill_content(content: str) -> str:
    """清理 Skill 中的污染内容"""
    import re
    
    pollution_patterns = [
        r"The user wants.*",
        r"The user instruction.*",
        r"Extract key knowledge.*",
        r"analysis request.*",
        r"analyze request.*",
        r"JSON output.*",
        r"please extract.*",
        r"Based on the.*",
        r"here is.*",
        r"Here are.*",
        r"concepts/practices.*",
        r"types of testing.*",
        r"Arge anglais.*",
        r"Traduit.*",
        r"Traduction.*",
        r"Larousse.*",
        r"Load - Traduction.*",
        r"These are specific.*",
        r"implied I need.*",
        r"should be tested.*",
        r"in situ testing.*",
        r"ISO/verification.*",
        r"smoke tests.*",
        r"load tests.*",
        r"canary deployments.*",
        r"label: The user.*",
        r"^\.\.\.\\].*",
    ]
    
    for pattern in pollution_patterns:
        content = re.sub(pattern, '', content, flags=re.IGNORECASE | re.MULTILINE)
    
    content = re.sub(r'\n{3,}', '\n\n', content)
    return content.strip()


def enhance_skill(skill_name: str, enhancements: dict) -> str:
    """增强单个 skill"""
    import re
    
    skill_path = os.path.join(SKILLS_OUTPUT, skill_name, "SKILL.md")
    
    with open(skill_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 清理污染
    content = clean_skill_content(content)
    
    # 替换最佳实践
    best_practices_md = "\n".join(f"- {p}" for p in enhancements["best_practices"])
    
    if "## 最佳实践" in content:
        content = re.sub(
            r"## 最佳实践.*?(?=##|\Z)",
            f"\n## 最佳实践\n\n{best_practices_md}\n\n",
            content,
            flags=re.DOTALL
        )
    else:
        content += f"\n\n## 最佳实践\n\n{best_practices_md}\n"
    
    # 替换核心概念
    concepts_md = "\n".join(f"- {c}" for c in enhancements["concepts"])
    if "### 核心概念" in content:
        content = re.sub(
            r"### 核心概念.*?(?=###|\Z)",
            f"\n### 核心概念\n\n{concepts_md}\n\n",
            content,
            flags=re.DOTALL
        )
    
    # 添加模板
    templates_md = "\n".join(f"- {t}" for t in enhancements["templates"])
    if "## 模板库" in content:
        content = re.sub(
            r"## 模板库.*?(?=##|\Z)",
            f"\n## 模板库\n\n{templates_md}\n\n",
            content,
            flags=re.DOTALL
        )
    
    # 更新元信息
    content = re.sub(
        r"> 基于 \d+ 个知识主题自动生成",
        f"> 基于 13 个知识主题自动生成",
        content
    )
    content = re.sub(
        r"> 最后更新: \d{4}-\d{2}-\d{2}",
        f"> 最后更新: {datetime.now().strftime('%Y-%m-%d')}",
        content
    )
    
    with open(skill_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return skill_path


def main():
    print("="*60)
    print("Improve Low Quality Skills")
    print("="*60)
    
    print("\n[1/2] Enhance release skill...")
    try:
        path = enhance_skill("release", RELEASE_ENHANCEMENTS)
        print(f"    [OK] release skill updated")
    except Exception as e:
        print(f"    [FAIL] {e}")
    
    print("\n[2/2] Enhance security skill...")
    try:
        path = enhance_skill("security", SECURITY_ENHANCEMENTS)
        print(f"    [OK] security skill updated")
    except Exception as e:
        print(f"    [FAIL] {e}")
    
    print("\n" + "="*60)
    print("Done!")
    print("="*60)


if __name__ == "__main__":
    main()
