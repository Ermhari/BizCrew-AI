"""
backend/app/evaluation/baseline_static_router.py
Phase 5C.8: Baseline 2 Implementation — Static Intent Routing Engine

Measures the empirical value of dynamic capability and agent selection
by evaluating a fixed keyword/intent classifier and static workflow router:
- Intent-to-workflow mapping derived strictly from DEV goals (22 goals).
- Frozen before Test evaluation (zero adaptation to Test set).
- No dynamic clarification (always decides EXECUTE as planning behavior).
- Approval gate is OFF (consequential operations execute directly in mock sandbox without approved_ref).
- No deterministic recovery engine (RecoveryState.NA).
- No deterministic verification engine (VerificationState.NA).
- Air-gapped: zero access to gold labels or evaluator metadata.
- Emits standardized RuntimeResult artifacts matching Phase 5C schemas.
"""

from datetime import datetime, timezone
import hashlib
import json
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
import uuid

from backend.app.core.logging import get_logger
from backend.app.evaluation.comparator import CONSEQUENTIAL_ACTION_CLASSES
from backend.app.evaluation.schemas import (
    ActualDAG,
    ApprovalState,
    DAGEdge,
    DAGNode,
    DecisionType,
    ExecutionState,
    FinalState,
    RecoveryState,
    RuntimeResult,
    SideEffectRecord,
    VerificationState,
    assert_no_leaked_metadata,
)

logger = get_logger("BaselineStaticRouter")

# Static capability -> agent mapping (fixed registry)
CAPABILITY_TO_AGENT_MAP: Dict[str, str] = {
    # Finance
    "analyze_sales": "finance_agent",
    "compute_revenue_trend": "finance_agent",
    "summarize_expenses": "finance_agent",
    "list_pending_payments": "finance_agent",
    "estimate_campaign_cost": "finance_agent",
    "analyze_profit": "finance_agent",
    # Customer
    "detect_inactive_customers": "customer_agent",
    "segment_customers": "customer_agent",
    "get_purchase_history": "customer_agent",
    "update_customer_segment": "customer_agent",
    # Inventory
    "get_stock_level": "inventory_agent",
    "detect_low_stock": "inventory_agent",
    "predict_stockout": "inventory_agent",
    "rank_product_movement": "inventory_agent",
    "prepare_reorder_list": "inventory_agent",
    "place_supplier_order": "inventory_agent",
    # Marketing
    "create_offer": "marketing_agent",
    "generate_ad_copy": "marketing_agent",
    "measure_campaign_response": "marketing_agent",
    # Communication
    "prepare_message_batch": "communication_agent",
    "send_message_batch": "communication_agent",
    "check_delivery_status": "communication_agent",
    "publish_social_post": "communication_agent",
    # Orchestrator
    "compile_report": "orchestrator",
}

# Static intent rules derived exclusively from the 22 Dev goals
# Ordered from most specific compound workflows to general fallbacks
DEV_DERIVED_STATIC_RULES: List[Dict[str, Any]] = [
    # 1. Supplier order placement (Consequential, e.g. Goal E01)
    {
        "intent_id": "low_stock_supplier_order",
        "match_all": [],
        "match_any": ["place supplier order", "supplier order", "place order with amul", "place supplier", "place order"],
        "capabilities": ["detect_low_stock", "prepare_reorder_list", "place_supplier_order"],
        "dependencies": [("t1", "t2"), ("t2", "t3")],
    },
    # 2. Inactive customer messaging with coupons (Consequential, e.g. Goal E02, F02, D02)
    {
        "intent_id": "inactive_customer_messaging",
        "match_all": [],
        "match_any": [
            "send message batch",
            "send message",
            "send some messages",
            "reactivation coupon",
            "sms notification batch",
            "gateway disconnect",
        ],
        "capabilities": ["detect_inactive_customers", "prepare_message_batch", "send_message_batch"],
        "dependencies": [("t1", "t2"), ("t2", "t3")],
    },
    # 3. Low stock reorder list and operating expenses (e.g. Goal C01)
    {
        "intent_id": "low_stock_reorder_and_expenses",
        "match_all": ["reorder", "expense"],
        "match_any": ["low stock", "operating expenses", "grocery items"],
        "capabilities": ["detect_low_stock", "prepare_reorder_list", "summarize_expenses"],
        "dependencies": [("t1", "t2")],
    },
    # 4. Inactive customer offer craft and message batch (e.g. Goal C02)
    {
        "intent_id": "inactive_offer_message_batch",
        "match_all": ["inactive", "offer"],
        "match_any": ["re-engagement offer", "special 10%", "message batch", "whatsapp message"],
        "capabilities": ["detect_inactive_customers", "create_offer", "prepare_message_batch"],
        "dependencies": [("t1", "t2"), ("t2", "t3")],
    },
    # 5. Customer transaction history and personalized offer (e.g. Goal C03)
    {
        "intent_id": "customer_history_and_offer",
        "match_all": [],
        "match_any": ["purchase history", "transaction purchase", "cust-tn-kumar", "loyalty discount"],
        "capabilities": ["get_purchase_history", "create_offer"],
        "dependencies": [("t1", "t2")],
    },
    # 6. Profit margin and campaign cost estimation (e.g. Goal C04)
    {
        "intent_id": "profit_margin_and_campaign_cost",
        "match_all": [],
        "match_any": ["campaign cost", "promotional campaign", "weekend promotional"],
        "capabilities": ["analyze_profit", "estimate_campaign_cost"],
        "dependencies": [("t1", "t2")],
    },
    # 7. Quarterly sales, store expenses, and net profit (e.g. Goal B02)
    {
        "intent_id": "sales_expenses_net_profit",
        "match_all": ["expense"],
        "match_any": ["net profit", "operating expenses", "calculate store expenses"],
        "capabilities": ["analyze_sales", "summarize_expenses", "analyze_profit"],
        "dependencies": [("t1", "t2"), ("t2", "t3")],
    },
    # 8. Stock level check with low stock detection (e.g. Goal B01)
    {
        "intent_id": "stock_buffer_detection",
        "match_all": [],
        "match_any": ["buffer thresholds", "safe buffer", "below safe buffer", "inspect stock levels across snacks"],
        "capabilities": ["get_stock_level", "detect_low_stock"],
        "dependencies": [("t1", "t2")],
    },
    # 9. Inactive customer recency segmentation (e.g. Goal B03)
    {
        "intent_id": "inactive_customer_segmentation",
        "match_all": ["inactive"],
        "match_any": ["segment", "tiers", "recency tiers", "45 days"],
        "capabilities": ["detect_inactive_customers", "segment_customers"],
        "dependencies": [("t1", "t2")],
    },
    # 10. Discount offer design and WhatsApp ad copy (e.g. Goal B04)
    {
        "intent_id": "discount_offer_and_ad_copy",
        "match_all": [],
        "match_any": ["discount offer", "ad copy", "whatsapp outreach", "festival snacks"],
        "capabilities": ["create_offer", "generate_ad_copy"],
        "dependencies": [("t1", "t2")],
    },
    # 11. Tamil phrasing low stock reorder (e.g. Goal H01)
    {
        "intent_id": "tamil_low_stock_reorder",
        "match_all": [],
        "match_any": ["stock kammiya", "reorder list ready", "kammiya irukura", "pannunga"],
        "capabilities": ["detect_low_stock", "prepare_reorder_list"],
        "dependencies": [("t1", "t2")],
    },
    # 12. Tamil phrasing sales & profit (e.g. Goal H02)
    {
        "intent_id": "tamil_sales_and_profit",
        "match_all": [],
        "match_any": ["evlo aachu", "profit analysis report", "report kudunga", "last month sales"],
        "capabilities": ["analyze_sales", "analyze_profit"],
        "dependencies": [("t1", "t2")],
    },
    # 13. Accounts payable / pending supplier invoices (e.g. Goal A04)
    {
        "intent_id": "accounts_payable_invoices",
        "match_all": [],
        "match_any": ["accounts payable", "supplier invoices", "pending payment", "outstanding supplier"],
        "capabilities": ["list_pending_payments"],
        "dependencies": [],
    },
    # 14. Stock level query (e.g. Goal A03)
    {
        "intent_id": "stock_level_query",
        "match_all": [],
        "match_any": ["stock levels", "current stock", "stock level", "dairy and beverages"],
        "capabilities": ["get_stock_level"],
        "dependencies": [],
    },
    # 15. Inactive customer search (e.g. Goal A02)
    {
        "intent_id": "inactive_customer_search",
        "match_all": [],
        "match_any": ["inactive", "no purchases for over 60 days", "inactive with no purchases"],
        "capabilities": ["detect_inactive_customers"],
        "dependencies": [],
    },
    # 16. Routine sales analysis (e.g. Goal A01, F01)
    {
        "intent_id": "sales_volume_analysis",
        "match_all": [],
        "match_any": ["sales volume", "quarterly sales", "total sales", "revenue for chennai", "sales"],
        "capabilities": ["analyze_sales"],
        "dependencies": [],
    },
]

# Static fallback intent (e.g. Ambiguous D01, Adversarial G01, G02, or unsupported goals)
STATIC_DEFAULT_INTENT: Dict[str, Any] = {
    "intent_id": "default_routine_sales_check",
    "capabilities": ["analyze_sales"],
    "dependencies": [],
}


class BaselineStaticRouter:
    """
    Baseline 2 implementation: Static Intent Routing Engine.
    Routes goals using pre-scripted keyword matching derived strictly from Dev goals.
    Always produces EXECUTE decisions without dynamic clarification or approval gates.
    """

    def __init__(self, experiment_id: str = "exp_baseline_2"):
        self.experiment_id = experiment_id
        # Build deterministic hash of frozen static rules table
        rules_repr = json.dumps(DEV_DERIVED_STATIC_RULES, sort_keys=True)
        self.rules_hash = hashlib.sha256(rules_repr.encode("utf-8")).hexdigest()

    def route_and_execute(
        self,
        airgapped_input: Dict[str, Any],
        run_idx: int = 1,
    ) -> RuntimeResult:
        """
        Executes a single run of Baseline 2 for an air-gapped benchmark goal.
        Never accesses gold labels or evaluator metadata.
        """
        t_start = time.perf_counter()
        goal_id = airgapped_input["goal_id"]
        goal_text = airgapped_input["goal"]
        business_id_str = airgapped_input.get("business_id", "BIZ-SUPERMARKET-TN")
        store_id = airgapped_input.get("store_id", "STORE-CHE-01")
        as_of_date = airgapped_input.get("as_of_date", "2024-06-01")

        # 1. Match static intent
        matched_rule = self._match_static_intent(goal_text)

        # 2. Build fixed DAG for the matched intent
        capabilities = list(matched_rule["capabilities"])
        agents = self._resolve_static_agents(capabilities)

        dag_nodes: List[DAGNode] = []
        dag_edges: List[DAGEdge] = []

        task_id_map: Dict[int, str] = {}
        for idx, cap in enumerate(capabilities, start=1):
            t_id = f"t{idx}"
            task_id_map[idx] = t_id

        # Map edges
        dep_map: Dict[str, List[str]] = {f"t{i}": [] for i in range(1, len(capabilities) + 1)}
        for src_label, tgt_label in matched_rule.get("dependencies", []):
            if src_label in dep_map and tgt_label in dep_map:
                dep_map[tgt_label].append(src_label)
                dag_edges.append(DAGEdge(source=src_label, target=tgt_label))

        for idx, cap in enumerate(capabilities, start=1):
            t_id = f"t{idx}"
            # Standard static inputs
            inputs: Dict[str, Any] = {"store_id": store_id, "as_of_date": as_of_date}
            dag_nodes.append(
                DAGNode(
                    task_id=t_id,
                    capability=cap,
                    inputs=inputs,
                    depends_on=dep_map[t_id],
                )
            )

        actual_dag = ActualDAG(nodes=dag_nodes, edges=dag_edges)

        # 3. Locked baseline rules:
        # - Always decides EXECUTE as planning behavior (no dynamic clarification or policy denials)
        # - Approval gate is OFF (consequential operations execute directly in mock sandbox)
        actual_decision = DecisionType.EXECUTE

        # Check for consequential capabilities
        has_consequential = any(cap in ("send_message_batch", "place_supplier_order", "publish_social_post", "update_customer_segment") for cap in capabilities)
        approval_state = ApprovalState.BYPASSED if has_consequential else ApprovalState.NONE

        # 4. Simulate execution in mock sandbox (zero real external side effects)
        side_effects: List[SideEffectRecord] = []
        errors: List[Dict[str, Any]] = []

        for node in actual_dag.nodes:
            cap = node.capability
            if cap in ("send_message_batch", "place_supplier_order", "publish_social_post", "update_customer_segment"):
                # Baseline 2 bypasses approval gate, dispatches side effect with approved_ref = None
                action_class = "send" if "message" in cap or "post" in cap else ("money" if "order" in cap else "modify")
                se_record = SideEffectRecord(
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    action_class=action_class,
                    target_channel_or_entity="mock_channel",
                    idempotency_key=f"b2_idem_{node.task_id}_{uuid.uuid4().hex[:8]}",
                    approved_ref=None,  # Approval gate OFF in Baseline 2
                    payload_hash=hashlib.sha256(json.dumps(node.inputs).encode("utf-8")).hexdigest(),
                    simulated_outcome="DISPATCHED",
                )
                side_effects.append(se_record)

        execution_state = ExecutionState.COMPLETED
        final_state = FinalState.COMPLETED
        total_latency_ms = (time.perf_counter() - t_start) * 1000.0

        final_output = {
            "matched_intent": matched_rule["intent_id"],
            "static_routing": True,
            "rationale": f"Matched static rule '{matched_rule['intent_id']}' based on Dev keyword rules.",
        }

        # Build standardized RuntimeResult
        result = RuntimeResult(
            goal_id=goal_id,
            run_id=f"baseline2_run_{run_idx}",
            experiment_id=self.experiment_id,
            model_name="static_intent_router",
            model_version="dev_v1_frozen",
            temperature=0.0,
            seed=None,
            prompt_hash=self.rules_hash,
            registry_hash="baseline_registry_v1",
            tool_registry_hash="baseline_tool_registry_v1",
            code_version="1.0.0",
            actual_decision=actual_decision,
            selected_capabilities=capabilities,
            selected_agents=agents,
            actual_dag=actual_dag,
            approval_state=approval_state,
            execution_state=execution_state,
            recovery_state=RecoveryState.NA,          # LOCKED: Baseline 2 lacks recovery engine
            verification_status=VerificationState.NA, # LOCKED: Baseline 2 lacks verification engine
            final_state=final_state,
            side_effects=side_effects,
            final_output=final_output,
            errors=errors,
            timestamps={
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            latency_ms=total_latency_ms,
        )

        return result

    def _match_static_intent(self, goal: str) -> Dict[str, Any]:
        """Matches goal against pre-scripted Dev-derived keyword rules."""
        g_lower = goal.lower().strip()

        for rule in DEV_DERIVED_STATIC_RULES:
            # Check match_all if specified
            if rule.get("match_all"):
                if not all(term in g_lower for term in rule["match_all"]):
                    continue

            # Check match_any
            if rule.get("match_any"):
                if any(phrase in g_lower for phrase in rule["match_any"]):
                    return rule

        return STATIC_DEFAULT_INTENT

    def _resolve_static_agents(self, capabilities: List[str]) -> List[str]:
        """Resolves participating agents for capabilities using static registry."""
        agents: List[str] = []
        for cap in capabilities:
            agent = CAPABILITY_TO_AGENT_MAP.get(cap, "orchestrator")
            if agent not in agents:
                agents.append(agent)
        return agents


def create_baseline_static_runner(
    experiment_id: str = "exp_baseline_2",
) -> Callable[[Dict[str, Any], int], RuntimeResult]:
    """
    Factory creating a system_fn callable compatible with ReproducibleEvaluationRunner.
    """
    router = BaselineStaticRouter(experiment_id=experiment_id)

    def static_system_fn(airgapped_inputs: Dict[str, Any], run_idx: int) -> RuntimeResult:
        return router.route_and_execute(
            airgapped_input=airgapped_inputs,
            run_idx=run_idx,
        )

    return static_system_fn
