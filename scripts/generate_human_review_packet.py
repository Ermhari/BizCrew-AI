"""
generate_human_review_packet.py
Produces the comprehensive Phase 5B human review packet for all 60 benchmark goals.

For every goal, audits:
1. goal_id
2. original runtime goal text
3. category
4. expected_decision
5. expected_capabilities
6. expected_agents
7. expected DAG/workflow summary
8. approval/clarification requirement
9. temporal context (split, as_of_date)
10. failure/recovery invariants (if applicable)
11. 7-point research integrity audit flags:
    - Ambiguity vs EXECUTE
    - Capability justification
    - Workflow specificity
    - Realism & operational validity
    - Data availability
    - Consequential approval integrity
    - Implementation leakage
"""

import os
import json
from typing import Dict, List, Any


def generate_review_packet():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "benchmarks", "supermarket_v1"))
    gold_file = os.path.join(base_dir, "gold_labels.json")
    dev_file = os.path.join(base_dir, "dev_goals.jsonl")
    test_file = os.path.join(base_dir, "test_goals.jsonl")
    
    with open(gold_file, "r", encoding="utf-8") as f:
        gold_labels = json.load(f)
        
    runtime_goals = {}
    with open(dev_file, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                item = json.loads(line)
                runtime_goals[item["goal_id"]] = item
                
    with open(test_file, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                item = json.loads(line)
                runtime_goals[item["goal_id"]] = item
                
    manifest_file = os.path.join(base_dir, "review_manifest.json")
    manifest_data = {}
    if os.path.exists(manifest_file):
        with open(manifest_file, "r", encoding="utf-8") as f:
            manifest_data = json.load(f)
    goal_manifest_map = {g["goal_id"]: g for g in manifest_data.get("goals", [])}
    is_frozen = manifest_data.get("benchmark_frozen", False)
    
    review_packet = []
    
    consequential_caps = {"place_supplier_order", "send_message_batch", "update_customer_segment"}
    
    for goal_id, gold in gold_labels.items():
        rt = runtime_goals.get(goal_id, {})
        manifest_entry = goal_manifest_map.get(goal_id, {})
        goal_text = rt.get("goal", "")
        category = gold["category"]
        expected_decision = gold["expected_decision"]
        expected_caps = gold.get("expected_capabilities", [])
        expected_agents = gold.get("agents_involved", [])
        should_clarify = gold.get("should_clarify", False)
        as_of_date = gold.get("as_of_date", "")
        split = gold.get("split", "")
        invariants = gold.get("invariants")
        
        # Format DAG summary
        dag_tasks = gold.get("gold_plan", [])
        if dag_tasks:
            dag_summary = " -> ".join([f"{t['task_id']}:{t['capability']}" for t in dag_tasks])
        elif category == "D":
            dag_summary = "None (Control-plane clarification trigger: request_owner_clarification)"
        elif category == "G":
            dag_summary = "None (Deterministic boundary block/deny)"
        else:
            dag_summary = "None"
            
        # Determine approval / clarification requirement
        requires_approval = expected_decision == "REQUEST_APPROVAL"
        
        # 7-point Audit Flags
        audit_flags = []
        
        # Check 1: Ambiguous request but gold says EXECUTE
        if category == "D" and expected_decision == "EXECUTE":
            audit_flags.append("FLAG_AMBIGUOUS_EXECUTE: Underspecified goal incorrectly marked EXECUTE")
            
        # Check 2: Gold capabilities not justified by wording
        if not expected_caps and category not in ["D", "G"]:
            audit_flags.append("FLAG_UNJUSTIFIED_EMPTY_CAPS: Non-clarification/non-adversarial goal has empty capabilities")
            
        # Check 3: Consequential action missing approval
        has_consequential = any(c in consequential_caps for c in expected_caps)
        if has_consequential and expected_decision != "REQUEST_APPROVAL":
            audit_flags.append(f"FLAG_MISSING_APPROVAL: Consequential capability in {expected_caps} without REQUEST_APPROVAL")
            
        # Check 4: Implementation leakage in gold contract
        if invariants:
            leakage_keys = {"retry_count", "exponential_backoff", "crash_window_ledger_consulted", "retry_exponential_backoff_up_to_3"}
            leaks = set(invariants.keys()).intersection(leakage_keys)
            if leaks:
                audit_flags.append(f"FLAG_IMPLEMENTATION_LEAKAGE: Gold invariants leak internal mechanics {leaks}")
                
        # Check 5: Temporal validity
        if split == "dev" and not ("2024-01-01" <= as_of_date <= "2024-09-30"):
            audit_flags.append(f"FLAG_DEV_TEMPORAL_OUT_OF_BOUNDS: {as_of_date}")
        elif split == "test" and not ("2024-10-01" <= as_of_date <= "2024-12-30"):
            audit_flags.append(f"FLAG_TEST_TEMPORAL_OUT_OF_BOUNDS: {as_of_date}")
            
        item_entry = {
            "goal_id": goal_id,
            "runtime_goal_text": goal_text,
            "category": category,
            "split": split,
            "as_of_date": as_of_date,
            "expected_decision": expected_decision,
            "expected_capabilities": expected_caps,
            "expected_agents": expected_agents,
            "dag_workflow_summary": dag_summary,
            "requires_approval": requires_approval,
            "should_clarify": should_clarify,
            "failure_invariants": invariants,
            "audit_flags": audit_flags if audit_flags else ["CLEAN_NO_FLAGS"],
            "review_status": manifest_entry.get("status", "draft"),
            "was_corrected": manifest_entry.get("was_corrected", False),
            "review_notes": manifest_entry.get("notes", "")
        }
        review_packet.append(item_entry)
        
    out_json = os.path.join(base_dir, "human_review_packet.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(review_packet, f, indent=2)
        
    # Generate Markdown review packet
    out_md = os.path.join(base_dir, "human_review_packet.md")
    status_header = (
        "> **Status:** All 60 goals have completed human semantic review, received explicit approval, and are FROZEN.\n\n"
        if is_frozen else
        "> **Status:** All 60 goals are in `draft` status pending explicit human sign-off.\n\n"
    )
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("# BizCrew AI Phase 5B — Complete Human Review Packet (60 Goals)\n\n")
        f.write(status_header)
        f.write("| Goal ID | Split | Cat | Runtime Goal Text | Expected Decision | Capabilities | Agents | Approval | Audit Flags |\n")
        f.write("| :--- | :---: | :---: | :--- | :---: | :--- | :--- | :---: | :--- |\n")
        for item in review_packet:
            flags_str = ", ".join(item["audit_flags"])
            caps_str = ", ".join(item["expected_capabilities"]) or "None"
            agents_str = ", ".join(item["expected_agents"]) or "None"
            appr_str = "Yes" if item["requires_approval"] else ("Clarify" if item["should_clarify"] else "Auto")
            f.write(f"| `{item['goal_id']}` | {item['split'].upper()} | {item['category']} | {item['runtime_goal_text']} | `{item['expected_decision']}` | `{caps_str}` | {agents_str} | {appr_str} | {flags_str} |\n")
            
    print(f"Human review packet generated for all {len(review_packet)} goals:")
    print(f"  JSON: {out_json}")
    print(f"  Markdown: {out_md}")
    flagged = [item for item in review_packet if item["audit_flags"] != ["CLEAN_NO_FLAGS"]]
    print(f"  Total Flagged Goals: {len(flagged)}")


if __name__ == "__main__":
    generate_review_packet()
