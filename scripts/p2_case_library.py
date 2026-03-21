#!/usr/bin/env python3
"""
P2任务: 案例库建设
建立成功案例和失败案例库
"""

import json
import os
import sys

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

GRAPH_FILE = r"C:\Users\Administrator\.openclaw-autoclaw\workspace\auto-learner\references\knowledge_graph.json"
CASE_DIR = r"C:\Users\Administrator\.openclaw-autoclaw\workspace\auto-learner\cases"


CASE_LIBRARY = {
    "meta": {
        "name": "Product Case Library",
        "description": "Product development case studies - success and failure",
        "version": "1.0",
        "total_cases": 10
    },
    
    "success_cases": [
        {
            "case_id": "SUCCESS-001",
            "title": "Enterprise SaaS Migration - Zero Downtime",
            "industry": "SaaS",
            "scale": "1000+ enterprise customers",
            "duration": "18 months",
            "challenge": "Migrate 1000+ enterprise customers from legacy system to new multi-tenant architecture without downtime",
            "solution": [
                "Phased migration with parallel run",
                "Customer segmentation by complexity",
                "Automated migration tools",
                "Dedicated migration team per enterprise"
            ],
            "results": [
                "Zero downtime migration",
                "100% customer retention",
                "99.9% migration success rate",
                "2x improvement in system performance"
            ],
            "key_factors": [
                "Executive sponsorship",
                "Early customer communication",
                "Robust rollback plan",
                "Incentives for early adoption"
            ],
            "lessons": [
                "Always have rollback plan",
                "Segment customers by migration complexity",
                "Invest in migration automation tools early",
                "Communication is key - keep customers informed"
            ],
            "checklist": "Enterprise Migration Readiness Checklist"
        },
        
        {
            "case_id": "SUCCESS-002",
            "title": "Product-Led Growth in B2B SaaS",
            "industry": "B2B SaaS",
            "scale": "0 to 10,000 customers in 2 years",
            "challenge": "Reduce customer acquisition cost and shorten sales cycle",
            "solution": [
                "Freemium model with clear upgrade path",
                "Self-serve onboarding",
                "Product analytics and feedback loops",
                "Community building"
            ],
            "results": [
                "60% reduction in CAC",
                "Sales cycle reduced from 45 days to 7 days",
                "30% of customers upgrade without sales interaction",
                "NPS increased from 30 to 65"
            ],
            "key_factors": [
                "Product simplicity - easy to try",
                "Clear value proposition",
                "Strong product analytics",
                "Responsive customer feedback system"
            ]
        },
        
        {
            "case_id": "SUCCESS-003",
            "title": "Large Enterprise Integration Project",
            "industry": "Manufacturing",
            "company_size": "5000+ employees",
            "duration": "8 months",
            "challenge": "Integrate new system with existing SAP ERP and Oracle database",
            "solution": [
                "Detailed technical assessment",
                "API-first integration design",
                "Phased rollout",
                "Comprehensive UAT with key users"
            ],
            "results": [
                "On-time delivery",
                "99.5% integration success rate",
                "Customer rated 4.8/5 satisfaction",
                "Reference customer for similar projects"
            ],
            "key_factors": [
                "Early involvement of IT team",
                "Real production data in testing",
                "Clear escalation path",
                "Executive sponsor from both sides"
            ]
        },
        
        {
            "case_id": "SUCCESS-004",
            "title": "RBAC Permission System Overhaul",
            "industry": "Healthcare SaaS",
            "duration": "4 months",
            "challenge": "Replace flat permission model with hierarchical RBAC to meet enterprise requirements",
            "solution": [
                "Three-layer architecture (Org/Role/Data)",
                "Pre-built enterprise roles templates",
                "Visual permission management UI",
                "Permission inheritance model"
            ],
            "results": [
                "Won 3 enterprise deals that were blocked by permission limitations",
                "Support ticket volume reduced 40%",
                "Enterprise customer satisfaction up 25%",
                "Became competitive differentiator"
            ],
            "key_factors": [
                "Deep customer research on permission needs",
                "Visual UI reduced training cost",
                "Backward compatibility maintained",
                "Comprehensive documentation"
            ]
        }
    ],
    
    "failure_cases": [
        {
            "case_id": "FAILURE-001",
            "title": "Over-Customization Trap",
            "industry": "B2B SaaS",
            "problem": "Excessive customization for one large customer led to product fragmentation",
            "root_causes": [
                "Sales over-promised to win deal",
                "No governance for customization requests",
                "Underestimated technical debt",
                "Customer had too much influence on roadmap"
            ],
            "impact": [
                "Product had 50+ custom branches",
                "New features took 3x longer to develop",
                "2 major customers churned due to stability issues",
                "Engineering team morale dropped"
            ],
            "lessons": [
                "Establish customization governance framework",
                "Every customization requires product review",
                "Distinguish between configuration vs customization",
                "Customization costs must be charged or capped",
                "Product roadmap should not be held hostage by one customer"
            ],
            "checklist": "Customization Request Evaluation Checklist",
            "recovery_actions": [
                "Audit all customizations",
                "Categorize as configurable/technical debt/remove",
                "Build customer advisory board",
                "Revise sales playbook"
            ]
        },
        
        {
            "case_id": "FAILURE-002",
            "title": "Multi-Tenant Data Leakage Incident",
            "industry": "SaaS",
            "problem": "Critical data isolation bug caused one tenant to see another tenant's data",
            "root_causes": [
                "Insufficient code review process",
                "Missing security testing in CI/CD",
                "Relied on single engineer for tenant isolation",
                "Skipped security audit due to timeline pressure"
            ],
            "impact": [
                "Had to notify all affected customers",
                "Lost 2 enterprise deals due to security concerns",
                "CEO had to do public apology",
                "3-month security remediation initiative"
            ],
            "lessons": [
                "Security is non-negotiable",
                "Automated security testing is mandatory",
                "Zero-trust architecture for multi-tenant",
                "Regular third-party security audits",
                "Incident response plan must be ready"
            ],
            "checklist": "Multi-Tenant Security Checklist"
        },
        
        {
            "case_id": "FAILURE-003",
            "title": "Failed Enterprise Integration Project",
            "industry": "Enterprise Software",
            "duration": "12 months (failed)",
            "problem": "Integration project with Fortune 500 company failed after 12 months",
            "root_causes": [
                "Underestimated technical complexity",
                "Key stakeholder changed 3 times during project",
                "Requirements kept changing without formal change control",
                "No executive sponsor on customer side after month 3"
            ],
            "impact": [
                "Project cancelled after 12 months",
                "$500K revenue lost",
                "Engineering team blocked for 12 months",
                "Negative reference in market"
            ],
            "lessons": [
                "Requirements sign-off is mandatory",
                "Change control process must be enforced",
                "Executive sponsor must be identified and engaged",
                "Exit criteria should be defined upfront",
                "Regular executive steering committee meetings"
            ],
            "checklist": "Enterprise Project Health Check",
            "warning_signs": [
                "Stakeholder changes",
                "Requirements creep",
                "Missed milestones without explanation",
                "Declining customer engagement"
            ]
        },
        
        {
            "case_id": "FAILURE-004",
            "title": "Self-Serve Onboarding Failure",
            "industry": "B2B SaaS",
            "problem": "Self-serve onboarding had 85% abandonment rate",
            "root_causes": [
                "Assumed users could configure without help",
                "No clear success path defined",
                "Missing critical setup steps",
                "No proactive outreach"
            ],
            "impact": [
                "Activation rate dropped to 15%",
                "High churn in first 30 days",
                "Support tickets overwhelmed team",
                "Sales had to do manual onboarding anyway"
            ],
            "lessons": [
                "Product-led growth requires product-qualified metrics",
                "Onboarding is a product, not a checklist",
                "In-app guidance and progressive disclosure",
                "Proactive customer success in first 7 days",
                "A/B test onboarding flows"
            ],
            "recovery_actions": [
                "Rebuilt onboarding as guided experience",
                "Added in-app checklists",
                "Created customer onboarding webinars",
                "Implemented time-to-value metrics tracking"
            ]
        }
    ],
    
    "checklists": {
        "enterprise_project_health": {
            "name": "Enterprise Project Health Check",
            "categories": [
                {
                    "name": "Stakeholder Engagement",
                    "items": [
                        "Executive sponsor actively engaged",
                        "Regular steering committee meetings",
                        "Stakeholder satisfaction rating above 4/5",
                        "No key stakeholder changes"
                    ]
                },
                {
                    "name": "Requirements Management",
                    "items": [
                        "Requirements signed off by stakeholders",
                        "Change requests documented and approved",
                        "Scope creep controlled",
                        "Acceptance criteria clear"
                    ]
                },
                {
                    "name": "Delivery Progress",
                    "items": [
                        "Milestones on track",
                        "Budget on track",
                        "Quality metrics meeting standards",
                        "Risks identified and mitigated"
                    ]
                }
            ]
        },
        
        "customization_evaluation": {
            "name": "Customization Request Evaluation",
            "categories": [
                {
                    "name": "Business Value",
                    "items": [
                        "Strategic value to customer",
                        "Potential for other customers",
                        "Revenue impact",
                        "Competitive advantage"
                    ]
                },
                {
                    "name": "Technical Impact",
                    "items": [
                        "Development effort",
                        "Technical debt introduced",
                        "Maintenance burden",
                        "Upgrade complexity"
                    ]
                },
                {
                    "name": "Governance",
                    "items": [
                        "Price/risk balance",
                        "Time limit on exclusivity",
                        "Contribution to product roadmap",
                        "Exit strategy"
                    ]
                }
            ]
        },
        
        "migration_readiness": {
            "name": "Enterprise Migration Readiness",
            "categories": [
                {
                    "name": "Technical Readiness",
                    "items": [
                        "Source system fully documented",
                        "Data quality assessed and remediated",
                        "Integration points identified",
                        "Performance benchmarks established"
                    ]
                },
                {
                    "name": "Customer Readiness",
                    "items": [
                        "Stakeholder alignment confirmed",
                        "Migration timeline communicated",
                        "Training plan in place",
                        "Rollback procedure tested"
                    ]
                },
                {
                    "name": "Operational Readiness",
                    "items": [
                        "Support team trained",
                        "Monitoring in place",
                        "Communication plan ready",
                        "Go/No-go criteria defined"
                    ]
                }
            ]
        }
    }
}


def add_case_library():
    print("="*60)
    print("P2-2: Case Library")
    print("="*60)
    
    # Create case directory
    os.makedirs(CASE_DIR, exist_ok=True)
    
    # Save case library
    case_file = os.path.join(CASE_DIR, "case_library.json")
    with open(case_file, 'w', encoding='utf-8') as f:
        json.dump(CASE_LIBRARY, f, ensure_ascii=False, indent=2)
    
    # Generate markdown files for each case
    for case in CASE_LIBRARY.get("success_cases", []):
        md_file = os.path.join(CASE_DIR, f"{case['case_id']}.md")
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(f"# {case['title']}\n\n")
            f.write(f"**Industry:** {case['industry']} | **Scale:** {case.get('scale', 'N/A')} | **Duration:** {case.get('duration', 'N/A')}\n\n")
            f.write(f"## Challenge\n{case.get('challenge', 'N/A')}\n\n")
            f.write("## Solution\n")
            for s in case.get('solution', []):
                f.write(f"- {s}\n")
            f.write("\n## Results\n")
            for r in case.get('results', []):
                f.write(f"- {r}\n")
            f.write("\n## Key Success Factors\n")
            for k in case.get('key_factors', []):
                f.write(f"- {k}\n")
            f.write("\n## Lessons Learned\n")
            for l in case.get('lessons', []):
                f.write(f"- {l}\n")
    
    for case in CASE_LIBRARY.get("failure_cases", []):
        md_file = os.path.join(CASE_DIR, f"{case['case_id']}.md")
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(f"# {case['title']}\n\n")
            f.write(f"**Industry:** {case['industry']} | **Duration:** {case.get('duration', 'N/A')}\n\n")
            f.write("## Problem\n")
            f.write(f"{case.get('problem', 'N/A')}\n\n")
            f.write("## Root Causes\n")
            for r in case.get('root_causes', []):
                f.write(f"- {r}\n")
            f.write("\n## Impact\n")
            for i in case.get('impact', []):
                f.write(f"- {i}\n")
            f.write("\n## Lessons Learned\n")
            for l in case.get('lessons', []):
                f.write(f"- {l}\n")
            if case.get('recovery_actions'):
                f.write("\n## Recovery Actions\n")
                for a in case.get('recovery_actions', []):
                    f.write(f"- {a}\n")
    
    # Update knowledge graph
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        graph = json.load(f)
    
    if 'entities' not in graph:
        graph['entities'] = {}
    graph['entities']['case_library'] = {
        "meta": CASE_LIBRARY["meta"],
        "success_count": len(CASE_LIBRARY.get("success_cases", [])),
        "failure_count": len(CASE_LIBRARY.get("failure_cases", [])),
        "checklists": list(CASE_LIBRARY.get("checklists", {}).keys())
    }
    
    graph['last_updated'] = __import__('datetime').datetime.now().isoformat()
    
    with open(GRAPH_FILE, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ Case Library created!")
    print(f"\n📊 Statistics:")
    print(f"   Success Cases: {len(CASE_LIBRARY.get('success_cases', []))}")
    print(f"   Failure Cases: {len(CASE_LIBRARY.get('failure_cases', []))}")
    print(f"   Checklists: {len(CASE_LIBRARY.get('checklists', {}))}")
    print(f"\n📁 Files:")
    print(f"   Case Library: {case_file}")
    print(f"   Case Directory: {CASE_DIR}")


if __name__ == "__main__":
    add_case_library()
