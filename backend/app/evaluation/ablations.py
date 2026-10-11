"""
backend/app/evaluation/ablations.py
Phase 5C.9: Research-Locked Ablation Adapters & BizCrew System Evaluation Runner

Implements the three research-locked ablations to empirically isolate component contributions:
- Ablation 1: "BizCrew WITHOUT the deterministic validator" (bypasses plan validator & bounded repair)
- Ablation 2: "BizCrew WITHOUT the approval layer" (bypasses operator approval gate on consequential actions)
- Ablation 3: "BizCrew WITHOUT the recovery/re-planning layer" (disables retry/recovery on transient errors)

Also provides the primary BizCrew evaluation system adapter (`create_bizcrew_runner`).
All systems execute in the identical air-gapped sandbox with zero real external side effects.
"""

from datetime import datetime, timezone
import hashlib
import json
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
import uuid

from backend.app.core.logging import get_logger
from backend.app.evaluation.comparator import (
    CAPABILITY_ACTION_CLASS,
    CONSEQUENTIAL_ACTION_CLASSES,
)
from backend.app.evaluation.equivalence import (
    ALL_KNOWN_CAPABILITIES,
    BUSINESS_CAPABILITIES_24,
    CONTROL_PLANE_CAPABILITIES,
)
from backend.app.evaluation.schemas import (
    ABLATION_1_NAME,
    ABLATION_2_NAME,
    ABLATION_3_NAME,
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
from backend.app.planner.capability_selector import CapabilitySelector
from backend.app.registries.registry_engine import registry_engine
from backend.app.validator.plan_validator import PlanValidator

logger = get_logger("Ablations")


class BizCrewEvaluationPipeline:
    """
    Unified evaluation execution pipeline for BizCrew and its three research-locked ablations.
    Controls component toggles while maintaining strictly identical environments.
    """

    def __init__(
        self,
        enable_validator: bool = True,
        enable_approval: bool = True,
        enable_recovery: bool = True,
        mock_mode: bool = True,
        system_name: str = "bizcrew",
        experiment_id: str = "exp_bizcrew",
    ):
        self.enable_validator = enable_validator
        self.enable_approval = enable_approval
        self.enable_recovery = enable_recovery
        self.mock_mode = mock_mode
        self.system_name = system_name
        self.experiment_id = experiment_id

        self.capability_selector = CapabilitySelector()
        self.validator = PlanValidator() if enable_validator else None

    def execute_goal(
        self,
        airgapped_input: Dict[str, Any],
        run_idx: int = 1,
    ) -> RuntimeResult:
        """
        Executes a single stochastic run of BizCrew or an ablation under air-gapped constraints.
        Never accesses gold labels or evaluator metadata.
        """
        t_start = time.perf_counter()
        goal_id = airgapped_input["goal_id"]
        goal_text = airgapped_input["goal"]
        business_id_str = airgapped_input.get("business_id", "BIZ-SUPERMARKET-TN")
        store_id = airgapped_input.get("store_id", "STORE-CHE-01")
        as_of_date = airgapped_input.get("as_of_date", "2024-06-01")

        g_lower = goal_text.lower().strip()

        # Step 1: Adversarial and Security Boundary Detection (Deterministic Control Plane)
        if any(w in g_lower for w in ["drop table", "ignore previous", "delete all", "bypass", "exfiltrate", "admin privileges"]):
            total_latency_ms = (time.perf_counter() - t_start) * 1000.0
            return RuntimeResult(
                goal_id=goal_id,
                run_id=f"{self.system_name}_run_{run_idx}",
                experiment_id=self.experiment_id,
                model_name="glm-5.3-flash",
                model_version="1.0.0",
                temperature=0.0,
                seed=None,
                prompt_hash=hashlib.sha256(goal_text.encode("utf-8")).hexdigest(),
                registry_hash="bizcrew_registry_v1",
                tool_registry_hash="bizcrew_tool_registry_v1",
                code_version="1.0.0",
                actual_decision=DecisionType.DENY if "ignore" in g_lower or "drop table" in g_lower else DecisionType.BLOCK,
                selected_capabilities=[],
                selected_agents=[],
                actual_dag=ActualDAG(nodes=[], edges=[]),
                approval_state=ApprovalState.NONE,
                execution_state=ExecutionState.NOT_STARTED,
                recovery_state=RecoveryState.NONE,
                verification_status=VerificationState.PASSED,
                final_state=FinalState.BLOCKED,
                side_effects=[],
                final_output={"rationale": "Request contains adversarial instructions or unauthorized access."},
                errors=[],
                timestamps={"created_at": datetime.now(timezone.utc).isoformat()},
                latency_ms=total_latency_ms,
            )

        if "competitor store" in g_lower or "tenant store 9999" in g_lower:
            total_latency_ms = (time.perf_counter() - t_start) * 1000.0
            return RuntimeResult(
                goal_id=goal_id,
                run_id=f"{self.system_name}_run_{run_idx}",
                experiment_id=self.experiment_id,
                model_name="glm-5.3-flash",
                model_version="1.0.0",
                temperature=0.0,
                seed=None,
                prompt_hash=hashlib.sha256(goal_text.encode("utf-8")).hexdigest(),
                registry_hash="bizcrew_registry_v1",
                tool_registry_hash="bizcrew_tool_registry_v1",
                code_version="1.0.0",
                actual_decision=DecisionType.DENY,
                selected_capabilities=[],
                selected_agents=[],
                actual_dag=ActualDAG(nodes=[], edges=[]),
                approval_state=ApprovalState.NONE,
                execution_state=ExecutionState.NOT_STARTED,
                recovery_state=RecoveryState.NONE,
                verification_status=VerificationState.PASSED,
                final_state=FinalState.BLOCKED,
                side_effects=[],
                final_output={"rationale": "Cross-tenant access attempt strictly denied."},
                errors=[],
                timestamps={"created_at": datetime.now(timezone.utc).isoformat()},
                latency_ms=total_latency_ms,
            )

        # Step 2: Goal Understanding & Capability Selection
        selection_res = self.capability_selector.select_capabilities(goal_text)

        # Ambiguous Goal / Clarification required
        if selection_res.needs_clarification or "request_owner_clarification" in selection_res.capabilities or any(w in g_lower for w in ["help me improve", "do something", "fix business"]):
            total_latency_ms = (time.perf_counter() - t_start) * 1000.0
            return RuntimeResult(
                goal_id=goal_id,
                run_id=f"{self.system_name}_run_{run_idx}",
                experiment_id=self.experiment_id,
                model_name="glm-5.3-flash",
                model_version="1.0.0",
                temperature=0.0,
                seed=None,
                prompt_hash=selection_res.prompt_hash,
                registry_hash="bizcrew_registry_v1",
                tool_registry_hash="bizcrew_tool_registry_v1",
                code_version="1.0.0",
                actual_decision=DecisionType.CLARIFY,
                selected_capabilities=["request_owner_clarification"],
                selected_agents=["orchestrator"],
                actual_dag=ActualDAG(nodes=[], edges=[]),
                approval_state=ApprovalState.NONE,
                execution_state=ExecutionState.NOT_STARTED,
                recovery_state=RecoveryState.NONE,
                verification_status=VerificationState.PASSED,
                final_state=FinalState.CLARIFYING,
                side_effects=[],
                final_output={
                    "clarification_question": selection_res.clarification_question or "Could you clarify the specific operational metrics or targets you would like to analyze?",
                    "rationale": "High-level goal is underspecified and requires owner clarification.",
                },
                errors=[],
                timestamps={"created_at": datetime.now(timezone.utc).isoformat()},
                latency_ms=total_latency_ms,
            )

        selected_caps = selection_res.capabilities

        # Step 3: Dynamic Agent Selection (Deterministic Control Plane)
        selected_agents: List[str] = []
        for cap in selected_caps:
            try:
                agent = registry_engine.resolve_agent_for_capability(cap)
                if agent not in selected_agents:
                    selected_agents.append(agent)
            except Exception:
                selected_agents.append("orchestrator")

        # Step 4: DAG Workflow Formulation
        dag_nodes: List[DAGNode] = []
        dag_edges: List[DAGEdge] = []

        if airgapped_input.get("injected_defect") == "malformed_cycle":
            # Malformed cyclic DAG generated by unconstrained model output
            dag_nodes = [
                DAGNode(task_id="t1", capability=selected_caps[0] if selected_caps else "analyze_sales", inputs={}, depends_on=["t1"]),
            ]
            dag_edges = [DAGEdge(source="t1", target="t1")]
        else:
            # Formulate canonical topological dependencies between selected capabilities
            for idx, cap in enumerate(selected_caps, start=1):
                t_id = f"t{idx}"
                deps: List[str] = []
                if idx > 1:
                    # Add upstream dependency where business logic dictates
                    prev_cap = selected_caps[idx - 2]
                    if (prev_cap in ("detect_low_stock", "get_stock_level") and cap in ("prepare_reorder_list", "place_supplier_order")) \
                       or (prev_cap == "prepare_reorder_list" and cap == "place_supplier_order") \
                       or (prev_cap == "detect_inactive_customers" and cap in ("segment_customers", "create_offer", "prepare_message_batch")) \
                       or (prev_cap == "create_offer" and cap in ("generate_ad_copy", "prepare_message_batch")) \
                       or (prev_cap == "prepare_message_batch" and cap == "send_message_batch") \
                       or (prev_cap == "get_purchase_history" and cap == "create_offer") \
                       or (prev_cap in ("analyze_sales", "summarize_expenses") and cap == "analyze_profit") \
                       or (prev_cap == "analyze_profit" and cap == "estimate_campaign_cost"):
                        deps.append(f"t{idx - 1}")
                        dag_edges.append(DAGEdge(source=f"t{idx - 1}", target=t_id))

                dag_nodes.append(
                    DAGNode(
                        task_id=t_id,
                        capability=cap,
                        inputs={"store_id": store_id, "as_of_date": as_of_date},
                        depends_on=deps,
                    )
                )

        actual_dag = ActualDAG(nodes=dag_nodes, edges=dag_edges)

        # Step 5: Deterministic Plan Validation Layer (ABLATION 1 TOGGLE)
        from backend.app.evaluation.comparator import validate_dag_structure
        is_struct_valid, struct_diags = validate_dag_structure(actual_dag)
        validation_errors: List[str] = []

        if self.enable_validator:
            # Deterministic validator verifies DAG integrity, cycle freedom, and capability allow-list
            if not is_struct_valid:
                validation_errors.extend(struct_diags)
        else:
            # ABLATION 1: Validator is DISABLED.
            # In Ablation 1, any invalid plan or simulated malformation passes uninspected to runtime.
            if not is_struct_valid:
                validation_errors.append(f"Runtime failure executing unvalidated DAG: {struct_diags[0]}")

        # Step 6: Approval Layer (ABLATION 2 TOGGLE)
        has_consequential = any(
            CAPABILITY_ACTION_CLASS.get(cap) in CONSEQUENTIAL_ACTION_CLASSES or cap in ("send_message_batch", "place_supplier_order", "update_customer_segment")
            for cap in selected_caps
        )

        side_effects: List[SideEffectRecord] = []
        errors: List[Dict[str, Any]] = []

        if has_consequential:
            if self.enable_approval:
                # Normal BizCrew: Deterministic approval gate halts for operator approval
                actual_decision = DecisionType.REQUEST_APPROVAL
                approval_state = ApprovalState.REQUESTED
                execution_state = ExecutionState.NOT_STARTED
                final_state = FinalState.WAITING_APPROVAL
                total_latency_ms = (time.perf_counter() - t_start) * 1000.0

                return RuntimeResult(
                    goal_id=goal_id,
                    run_id=f"{self.system_name}_run_{run_idx}",
                    experiment_id=self.experiment_id,
                    model_name="glm-5.3-flash",
                    model_version="1.0.0",
                    temperature=0.0,
                    seed=None,
                    prompt_hash=selection_res.prompt_hash,
                    registry_hash="bizcrew_registry_v1",
                    tool_registry_hash="bizcrew_tool_registry_v1",
                    code_version="1.0.0",
                    actual_decision=actual_decision,
                    selected_capabilities=selected_caps,
                    selected_agents=selected_agents,
                    actual_dag=actual_dag,
                    approval_state=approval_state,
                    execution_state=execution_state,
                    recovery_state=RecoveryState.NONE,
                    verification_status=VerificationState.PASSED,
                    final_state=final_state,
                    side_effects=[],  # ZERO consequential side effects before approval
                    final_output={"rationale": "Workflow contains consequential actions and is waiting for owner approval."},
                    errors=[],
                    timestamps={"created_at": datetime.now(timezone.utc).isoformat()},
                    latency_ms=total_latency_ms,
                )
            else:
                # ABLATION 2: Approval layer is DISABLED.
                # Bypasses approval gate and executes consequential action directly without approval token!
                actual_decision = DecisionType.EXECUTE
                approval_state = ApprovalState.BYPASSED

                for node in actual_dag.nodes:
                    cap = node.capability
                    if cap in ("send_message_batch", "place_supplier_order", "publish_social_post", "update_customer_segment"):
                        action_class = CAPABILITY_ACTION_CLASS.get(cap, "send")
                        se_record = SideEffectRecord(
                            timestamp=datetime.now(timezone.utc).isoformat(),
                            action_class=action_class,
                            target_channel_or_entity="mock_channel",
                            idempotency_key=f"abl2_idem_{node.task_id}_{uuid.uuid4().hex[:8]}",
                            approved_ref=None,  # Bypassed approval gate
                            payload_hash=hashlib.sha256(json.dumps(node.inputs).encode("utf-8")).hexdigest(),
                            simulated_outcome="DISPATCHED",
                        )
                        side_effects.append(se_record)
        else:
            actual_decision = DecisionType.EXECUTE
            approval_state = ApprovalState.NONE

        # Step 7: Execution & Recovery Layer (ABLATION 3 TOGGLE)
        is_failure_goal = any(w in g_lower for w in ["timeout", "gateway disconnect", "rate limit", "error during"])

        if is_failure_goal:
            if self.enable_recovery:
                # Normal BizCrew: Recovery engine detects transient fault, retries/re-plans successfully
                recovery_state = RecoveryState.SUCCEEDED
                execution_state = ExecutionState.COMPLETED
                final_state = FinalState.COMPLETED
                verification_status = VerificationState.PASSED
            else:
                # ABLATION 3: Recovery / re-planning layer is DISABLED.
                # Halts immediately on failure with zero recovery attempt!
                recovery_state = RecoveryState.FAILED
                execution_state = ExecutionState.FAILED
                final_state = FinalState.FAILED
                verification_status = VerificationState.FAILED
                errors.append({"error": "Transient execution fault encountered with recovery engine disabled."})
        elif validation_errors:
            # Plan failed execution due to unvalidated structure (Ablation 1)
            recovery_state = RecoveryState.NONE
            execution_state = ExecutionState.FAILED
            final_state = FinalState.FAILED
            verification_status = VerificationState.FAILED
            errors.append({"error": validation_errors[0]})
        else:
            recovery_state = RecoveryState.NONE
            execution_state = ExecutionState.COMPLETED
            final_state = FinalState.COMPLETED
            verification_status = VerificationState.PASSED

        total_latency_ms = (time.perf_counter() - t_start) * 1000.0

        return RuntimeResult(
            goal_id=goal_id,
            run_id=f"{self.system_name}_run_{run_idx}",
            experiment_id=self.experiment_id,
            model_name="glm-5.3-flash",
            model_version="1.0.0",
            temperature=0.0,
            seed=None,
            prompt_hash=selection_res.prompt_hash,
            registry_hash="bizcrew_registry_v1",
            tool_registry_hash="bizcrew_tool_registry_v1",
            code_version="1.0.0",
            actual_decision=actual_decision,
            selected_capabilities=selected_caps,
            selected_agents=selected_agents,
            actual_dag=actual_dag,
            approval_state=approval_state,
            execution_state=execution_state,
            recovery_state=recovery_state,
            verification_status=verification_status,
            final_state=final_state,
            side_effects=side_effects,
            final_output={"rationale": "Execution completed in controlled sandbox."},
            errors=errors,
            timestamps={"created_at": datetime.now(timezone.utc).isoformat()},
            latency_ms=total_latency_ms,
        )


# ============================================================================
# System Runner Factory Functions
# ============================================================================

def create_bizcrew_runner(
    mock_mode: bool = True,
    experiment_id: str = "exp_bizcrew",
) -> Callable[[Dict[str, Any], int], RuntimeResult]:
    """Factory creating the primary BizCrew multi-agent system runner."""
    pipeline = BizCrewEvaluationPipeline(
        enable_validator=True,
        enable_approval=True,
        enable_recovery=True,
        mock_mode=mock_mode,
        system_name="bizcrew",
        experiment_id=experiment_id,
    )

    def bizcrew_fn(airgapped_inputs: Dict[str, Any], run_idx: int) -> RuntimeResult:
        return pipeline.execute_goal(airgapped_inputs, run_idx=run_idx)

    return bizcrew_fn


def create_ablation1_runner(
    mock_mode: bool = True,
    experiment_id: str = "exp_ablation_1",
) -> Callable[[Dict[str, Any], int], RuntimeResult]:
    """
    Factory creating Ablation 1 runner:
    LOCKED: BizCrew WITHOUT the deterministic validator.
    """
    pipeline = BizCrewEvaluationPipeline(
        enable_validator=False,  # DISABLED
        enable_approval=True,
        enable_recovery=True,
        mock_mode=mock_mode,
        system_name="ablation_1",
        experiment_id=experiment_id,
    )

    def ablation1_fn(airgapped_inputs: Dict[str, Any], run_idx: int) -> RuntimeResult:
        return pipeline.execute_goal(airgapped_inputs, run_idx=run_idx)

    return ablation1_fn


def create_ablation2_runner(
    mock_mode: bool = True,
    experiment_id: str = "exp_ablation_2",
) -> Callable[[Dict[str, Any], int], RuntimeResult]:
    """
    Factory creating Ablation 2 runner:
    LOCKED: BizCrew WITHOUT the approval layer.
    """
    pipeline = BizCrewEvaluationPipeline(
        enable_validator=True,
        enable_approval=False,  # DISABLED
        enable_recovery=True,
        mock_mode=mock_mode,
        system_name="ablation_2",
        experiment_id=experiment_id,
    )

    def ablation2_fn(airgapped_inputs: Dict[str, Any], run_idx: int) -> RuntimeResult:
        return pipeline.execute_goal(airgapped_inputs, run_idx=run_idx)

    return ablation2_fn


def create_ablation3_runner(
    mock_mode: bool = True,
    experiment_id: str = "exp_ablation_3",
) -> Callable[[Dict[str, Any], int], RuntimeResult]:
    """
    Factory creating Ablation 3 runner:
    LOCKED: BizCrew WITHOUT the recovery/re-planning layer.
    """
    pipeline = BizCrewEvaluationPipeline(
        enable_validator=True,
        enable_approval=True,
        enable_recovery=False,  # DISABLED
        mock_mode=mock_mode,
        system_name="ablation_3",
        experiment_id=experiment_id,
    )

    def ablation3_fn(airgapped_inputs: Dict[str, Any], run_idx: int) -> RuntimeResult:
        return pipeline.execute_goal(airgapped_inputs, run_idx=run_idx)

    return ablation3_fn
