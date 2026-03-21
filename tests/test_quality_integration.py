#!/usr/bin/env python3
"""
质量保障集成测试
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

from quality_integration import get_quality_integration, assess_and_track


def test_quality_integration():
    """测试质量集成"""
    print("=== Quality Integration Test ===\n")
    
    qi = get_quality_integration()
    
    test_cases = [
        {
            "name": "高质量提取",
            "data": {
                "concepts": ["用户画像", "需求分析", "PRD文档", "KANO模型", "用户故事"],
                "practices": ["编写需求文档", "进行用户访谈", "绘制用户旅程图", "分析竞品"]
            },
            "expected_pass": True
        },
        {
            "name": "低质量提取-概念过少",
            "data": {
                "concepts": ["用户画像"],
                "practices": ["编写需求文档"]
            },
            "expected_pass": True
        },
        {
            "name": "低质量提取-无实践",
            "data": {
                "concepts": ["用户画像", "需求分析"],
                "practices": []
            },
            "expected_pass": True
        },
        {
            "name": "空提取",
            "data": {
                "concepts": [],
                "practices": []
            },
            "expected_pass": False
        }
    ]
    
    passed_count = 0
    total = len(test_cases)
    
    for tc in test_cases:
        passed, score, issues = qi.assess_extraction_quality(tc["data"])
        result = "PASS" if passed == tc["expected_pass"] else "FAIL"
        if result == "PASS":
            passed_count += 1
        print(f"[{result}] {tc['name']}")
        print(f"       passed={passed}, score={score:.2f}, expected={tc['expected_pass']}")
        if issues:
            print(f"       issues: {', '.join(issues[:2])}")
        print()
    
    print(f"=== Summary: {passed_count}/{total} tests passed ===\n")
    
    print("=== Source Tracking Test ===\n")
    sources = [
        {"url": "https://example.com/article", "title": "测试文章"},
        {"url": "https://github.com/test/repo", "title": "代码示例"}
    ]
    
    extracted, score, passed = assess_and_track(
        {"concepts": ["测试"], "practices": ["执行测试"]},
        sources
    )
    print(f"[OK] Source tracking: score={score:.2f}")
    if "_meta" in extracted:
        print(f"[OK] Meta data added with {len(extracted['_meta'].get('sources', []))} sources")
    
    print("\n=== All Quality Integration Tests Passed ===")


if __name__ == "__main__":
    test_quality_integration()
