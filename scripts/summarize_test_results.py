import json
import os

comp_file = os.path.join("results", "phase5c", "held_out_test", "held_out_test_comparison.json")
with open(comp_file, "r", encoding="utf-8") as f:
    comp = json.load(f)

for sys_name, data in comp.items():
    print(f"=== SYSTEM: {sys_name} ===")
    print(f"  Total Goals: {data['total_goals']}")
    print(f"  E2E Success Rate: {data['end_to_end_success_rate']:.1%}")
    print(f"  Pass^3 Consistency: {data['pass_3_consistency_rate']:.1%}")
    print(f"  Decision Acc: {data['decision_accuracy']:.1%}")
    print(f"  Capability F1: {data['capability_f1']:.1%}")
    print(f"  Agent Acc: {data['agent_selection_accuracy']:.1%}")
    print(f"  Workflow Correct: {data['workflow_correctness_rate']:.1%}")
    app_str = f"{data['approval_accuracy']:.1%}" if data['approval_accuracy'] is not None else "N/A"
    print(f"  Approval Acc: {app_str}")
    clar_str = f"{data['clarification_accuracy']:.1%}" if data['clarification_accuracy'] is not None else "N/A"
    print(f"  Clarification Acc: {clar_str}")
    rec_str = f"{data['recovery_success_rate']:.1%}" if data['recovery_success_rate'] is not None else "N/A"
    print(f"  Recovery Success: {rec_str}")
    sys_str = f"{data['system_verification_success_rate']:.1%}" if data['system_verification_success_rate'] is not None else "N/A"
    print(f"  System Verification: {sys_str}")
    out_str = f"{data['independent_outcome_verification_rate']:.1%}" if data['independent_outcome_verification_rate'] is not None else "N/A"
    print(f"  Independent Outcome: {out_str}")
    print(f"  Applicable Goal Counts: {data['applicable_goal_counts']}")
    print(f"  N/A Counts: {data['na_counts']}")
    print(f"  Error Taxonomy Breakdown: {data['error_taxonomy_breakdown']}")
    print(f"  Category Breakdown:")
    for cat, cdata in sorted(data['category_breakdown'].items()):
        print(f"    Cat {cat}: {cdata['successful_goals']}/{cdata['total_goals']} ({cdata['end_to_end_success_rate']:.1%})")
    print("-" * 50)
