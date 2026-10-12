"""
Deterministic Dependency Rules & Ordering Inference Engine.

Infers and enforces required DAG dependency edges from the capability taxonomy
and input/output schemas without LLM discretion.
"""

from typing import Dict, Any, List, Tuple, Set
from backend.app.registries.registry_engine import get_registry_engine

# Explicit canonical capability ordering pairs: (Prerequisite Capability -> Dependent Capability)
CANONICAL_CAPABILITY_ORDERINGS = {
    # Inventory workflows
    ("detect_low_stock", "prepare_reorder_list"): "Low stock detection must precede reorder list preparation",
    ("prepare_reorder_list", "place_supplier_order"): "Reorder list must be prepared before placing supplier order",
    ("get_stock_level", "predict_stockout"): "Current stock level required to predict stockout",

    # Customer & Marketing workflows
    ("detect_inactive_customers", "segment_customers"): "Inactive customer detection precedes segmentation",
    ("detect_inactive_customers", "prepare_message_batch"): "Customer targeting precedes message preparation",
    ("segment_customers", "create_offer"): "Audience segment required before crafting offer",
    ("create_offer", "prepare_message_batch"): "Offer details required for message copy preparation",
    ("create_offer", "generate_ad_copy"): "Offer details required for ad copy generation",
    ("generate_ad_copy", "publish_social_post"): "Ad copy must be generated before social publishing",

    # Finance & Payment workflows
    ("list_pending_payments", "prepare_message_batch"): "Pending payment details required before payment reminder messages",
    ("analyze_sales", "analyze_profit"): "Sales gross revenue required before net profit calculation",
    ("summarize_expenses", "analyze_profit"): "Store expense ledger required before net profit calculation",
    ("analyze_sales", "compute_revenue_trend"): "Sales metrics required for trend computation",

    # Communication & Fulfillment
    ("prepare_message_batch", "send_message_batch"): "Message batch must be prepared before transmission",
    ("send_message_batch", "check_delivery_status"): "Message batch must be dispatched before delivery check",
    ("send_message_batch", "measure_campaign_response"): "Outreach must be dispatched before measuring customer response",
}


def get_all_ancestors(t_id: str, task_map: Dict[str, Dict[str, Any]]) -> Set[str]:
    """Computes all transitive ancestors of a task in the DAG."""
    ancestors = set()
    stack = list(task_map.get(t_id, {}).get("depends_on", []))
    while stack:
        curr = stack.pop()
        if curr in task_map and curr not in ancestors:
            ancestors.add(curr)
            stack.extend(task_map[curr].get("depends_on", []))
    return ancestors


def infer_missing_dependency_edges(tasks: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Analyzes a task list and detects missing ordering edges based on
    capability ordering rules and I/O contract matching.
    
    Returns:
        List of dicts: [
            {
                "dependent_task_id": "t2",
                "prerequisite_task_id": "t1",
                "dependent_capability": "prepare_reorder_list",
                "prerequisite_capability": "detect_low_stock",
                "reason": "..."
            }
        ]
    """
    missing_edges: List[Dict[str, str]] = []
    task_map = {t.get("task_id"): t for t in tasks if isinstance(t, dict)}
    task_ids = list(task_map.keys())

    reg = get_registry_engine()

    for i, t_b_id in enumerate(task_ids):
        t_b = task_map[t_b_id]
        cap_b = t_b.get("capability", "")
        ancestors_b = get_all_ancestors(t_b_id, task_map)

        for j, t_a_id in enumerate(task_ids):
            if i == j:
                continue
            t_a = task_map[t_a_id]
            cap_a = t_a.get("capability", "")

            # 1. Check explicit canonical ordering pair
            rule_key = (cap_a, cap_b)
            if rule_key in CANONICAL_CAPABILITY_ORDERINGS:
                # If t_a is not among t_b's direct or transitive ancestors, t_b must depend on t_a
                if t_a_id not in ancestors_b:
                    missing_edges.append({
                        "dependent_task_id": t_b_id,
                        "prerequisite_task_id": t_a_id,
                        "dependent_capability": cap_b,
                        "prerequisite_capability": cap_a,
                        "reason": CANONICAL_CAPABILITY_ORDERINGS[rule_key]
                    })
                continue

            # 2. Check compile_report (must depend on any analytical upstream tasks present)
            if cap_b == "compile_report" and cap_a not in ("compile_report", "request_owner_clarification"):
                if t_a_id not in ancestors_b:
                    missing_edges.append({
                        "dependent_task_id": t_b_id,
                        "prerequisite_task_id": t_a_id,
                        "dependent_capability": cap_b,
                        "prerequisite_capability": cap_a,
                        "reason": f"Operational report compilation requires upstream output from task '{t_a_id}' ('{cap_a}')"
                    })
                continue

            # 3. Dynamic Type Matching: If cap_b has an input field named exactly like an output property of cap_a
            try:
                def_a = reg.resolve_capability(cap_a)
                def_b = reg.resolve_capability(cap_b)
                out_props_a = set(def_a.output_schema.get("properties", {}).keys())
                in_props_b = set(def_b.input_schema.get("properties", {}).keys())
                shared_contract = out_props_a.intersection(in_props_b)
                
                # Exclude trivial non-specific properties like "store_id", "status"
                meaningful_contracts = {p for p in shared_contract if p not in ("store_id", "status", "period")}
                if meaningful_contracts and t_a_id not in ancestors_b:
                    missing_edges.append({
                        "dependent_task_id": t_b_id,
                        "prerequisite_task_id": t_a_id,
                        "dependent_capability": cap_b,
                        "prerequisite_capability": cap_a,
                        "reason": f"Type contract match: '{cap_b}' consumes {meaningful_contracts} produced by '{cap_a}'"
                    })
            except Exception:
                pass

    return missing_edges
