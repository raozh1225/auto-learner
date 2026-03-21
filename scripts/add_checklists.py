#!/usr/bin/env python3
"""
补充检查清单数据到 knowledge_graph
"""

import json
import os
from datetime import datetime

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAPH_FILE = os.path.join(SKILL_DIR, "references", "knowledge_graph.json")

DEFAULT_CHECKLISTS = {
    "req-analysis": [
        {"check": "需求文档版本号是否明确（如V1.0）", "severity": "critical"},
        {"check": "编写人、审核人、批准人是否签字", "severity": "critical"},
        {"check": "每个功能是否有对应验收标准", "severity": "high"},
        {"check": "验收标准是否可测试", "severity": "high"},
        {"check": "需求是否覆盖所有用户角色", "severity": "medium"},
        {"check": "非功能需求是否明确", "severity": "medium"},
        {"check": "需求文档是否在有效期内（3个月内）", "severity": "low"},
    ],
    "product-planning": [
        {"check": "产品路线图是否与OKR对齐", "severity": "critical"},
        {"check": "时间线是否合理可行", "severity": "critical"},
        {"check": "里程碑是否可交付", "severity": "high"},
        {"check": "资源需求是否评估", "severity": "high"},
        {"check": "风险是否有应对措施", "severity": "medium"},
        {"check": "干系人是否确认", "severity": "medium"},
    ],
    "api-design": [
        {"check": "API文档是否完整", "severity": "critical"},
        {"check": "错误码是否覆盖所有场景", "severity": "critical"},
        {"check": "版本控制策略是否明确", "severity": "high"},
        {"check": "认证授权机制是否完善", "severity": "high"},
        {"check": "限流策略是否定义", "severity": "medium"},
        {"check": "向后兼容性是否保证", "severity": "medium"},
    ],
    "frontend-dev": [
        {"check": "组件是否遵循单一职责原则", "severity": "high"},
        {"check": "状态管理是否规范", "severity": "high"},
        {"check": "性能指标是否达标", "severity": "medium"},
        {"check": "代码是否符合规范", "severity": "medium"},
        {"check": "测试覆盖率是否达标", "severity": "low"},
    ],
    "backend-dev": [
        {"check": "API接口文档是否完整", "severity": "critical"},
        {"check": "业务逻辑是否清晰", "severity": "high"},
        {"check": "异常处理是否完善", "severity": "high"},
        {"check": "日志记录是否规范", "severity": "medium"},
        {"check": "安全加固是否到位", "severity": "medium"},
    ],
    "database": [
        {"check": "表结构设计是否规范", "severity": "critical"},
        {"check": "索引是否合理", "severity": "high"},
        {"check": "SQL注入防护是否到位", "severity": "critical"},
        {"check": "数据迁移脚本是否测试", "severity": "high"},
        {"check": "备份恢复机制是否完善", "severity": "medium"},
    ],
    "devops": [
        {"check": "CI/CD流水线是否正常", "severity": "critical"},
        {"check": "自动化测试是否通过", "severity": "critical"},
        {"check": "部署回滚方案是否就绪", "severity": "high"},
        {"check": "监控告警是否配置", "severity": "high"},
        {"check": "容器镜像是否优化", "severity": "medium"},
    ],
    "testing": [
        {"check": "测试用例覆盖率是否达标", "severity": "critical"},
        {"check": "关键路径是否覆盖", "severity": "high"},
        {"check": "边界条件是否测试", "severity": "high"},
        {"check": "回归测试是否执行", "severity": "medium"},
        {"check": "缺陷修复是否验证", "severity": "medium"},
    ],
    "security": [
        {"check": "OWASP Top 10是否检查", "severity": "critical"},
        {"check": "SQL注入防护是否到位", "severity": "critical"},
        {"check": "XSS攻击防护是否到位", "severity": "critical"},
        {"check": "认证授权机制是否安全", "severity": "high"},
        {"check": "敏感数据是否加密", "severity": "high"},
    ],
    "tech-architecture": [
        {"check": "架构设计是否文档化", "severity": "high"},
        {"check": "技术选型是否评估", "severity": "high"},
        {"check": "扩展性是否考虑", "severity": "medium"},
        {"check": "技术债务是否记录", "severity": "medium"},
        {"check": "架构评审是否通过", "severity": "high"},
    ],
    "monitoring": [
        {"check": "核心指标是否监控", "severity": "critical"},
        {"check": "告警阈值是否设置", "severity": "critical"},
        {"check": "日志是否规范记录", "severity": "high"},
        {"check": "巡检机制是否建立", "severity": "medium"},
        {"check": "应急响应流程是否就绪", "severity": "high"},
    ],
    "release": [
        {"check": "灰度发布策略是否制定", "severity": "critical"},
        {"check": "回滚方案是否就绪", "severity": "critical"},
        {"check": "发布检查清单是否执行", "severity": "high"},
        {"check": "变更评审是否通过", "severity": "high"},
        {"check": "监控告警是否确认", "severity": "medium"},
    ],
    "b2b-saas": [
        {"check": "多租户隔离是否验证", "severity": "critical"},
        {"check": "RBAC权限是否正确", "severity": "critical"},
        {"check": "SSO集成是否测试", "severity": "high"},
        {"check": "SLA指标是否达标", "severity": "high"},
        {"check": "数据迁移是否验证", "severity": "medium"},
    ],
    "ui-design": [
        {"check": "原型是否通过评审", "severity": "high"},
        {"check": "交互流程是否完整", "severity": "high"},
        {"check": "可用性是否测试", "severity": "medium"},
        {"check": "设计规范是否遵循", "severity": "medium"},
        {"check": "响应式布局是否验证", "severity": "medium"},
    ],
}


def add_checklists_to_graph(graph):
    """添加检查清单到图谱"""
    entities = graph.get("entities", {})
    
    existing_checklists = entities.get("checklists", {})
    if not isinstance(existing_checklists, dict):
        existing_checklists = {}
    
    for domain, checklists in DEFAULT_CHECKLISTS.items():
        if domain not in existing_checklists:
            existing_checklists[domain] = {
                "items": checklists,
                "source": "auto-generated"
            }
    
    entities["checklists"] = existing_checklists
    
    added_count = sum(len(cl.get("items", [])) for cl in existing_checklists.values() if isinstance(cl, dict))
    return added_count


def main():
    print("=" * 60)
    print("Add Checklists to Knowledge Graph")
    print("=" * 60)
    
    with open(GRAPH_FILE, "r", encoding="utf-8") as f:
        graph = json.load(f)
    
    print("\n[1] Adding checklists...")
    added = add_checklists_to_graph(graph)
    print(f"  Added {added} checklist items to {len(DEFAULT_CHECKLISTS)} domains")
    
    for domain, checklists in DEFAULT_CHECKLISTS.items():
        print(f"    {domain}: {len(checklists)} items")
    
    print("\n[2] Saving...")
    graph["checklists_added_at"] = datetime.now().isoformat()
    
    backup_file = GRAPH_FILE + f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)
    print(f"  Backup: {backup_file}")
    
    with open(GRAPH_FILE, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)
    print(f"  Saved: {GRAPH_FILE}")
    
    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)


if __name__ == "__main__":
    main()
