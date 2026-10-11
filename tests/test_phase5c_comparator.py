"""
tests/test_phase5c_comparator.py
Phase 5C.3: Comprehensive Verification Suite for FrozenGoldComparator (24 Test Scenarios: A-X)
"""

import os
import pytest

from backend.app.evaluation.comparator import (
    FrozenGoldComparator,
    GoalEvaluationResult,
    WorkflowComparisonResult,
    compute_transitive_closure,
    topological_sort,
    validate_dag_structure,
)
from backend.app.evaluation.equivalence import FROZEN_EQUIVALENCE_RULES_SHA256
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
)


@pytest.fixture(scope="module")
def comparator():
    base_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "data", "benchmarks", "supermarket_v1")
    )
    gold_path = os.path.join(base_dir, "gold_labels.json")
    equiv_path = os.path.join(base_dir, "gold_equivalence_rules.json")
    return FrozenGoldComparator(
        gold_labels_path=gold_path,
        equivalence_rules_path=equiv_path,
        expected_equivalence_hash=FROZEN_EQUIVALENCE_RULES_SHA256,
    )


def make_base_runtime(
    goal_id: str = "goal_dev_a01",
    decision: DecisionType = DecisionType.EXECUTE,
    selected_caps: list = None,
    selected_agents: list = None,
    nodes: list = None,
    edges: list = None,
    exec_state: ExecutionState = ExecutionState.COMPLETED,
    ver_status: VerificationState = VerificationState.PASSED,
    final_state: FinalState = FinalState.COMPLETED,
    approval_state: ApprovalState = ApprovalState.NONE,
    recovery_state: RecoveryState = RecoveryState.NONE,
    side_effects: list = None,
    final_output: dict = None,
    errors: list = None,
) -> RuntimeResult:
    return RuntimeResult(
        goal_id=goal_id,
        run_id="run_test_eval",
        experiment_id="exp_comparator_eval",
        model_name="glm-5.3-flash",
        model_version="v1",
        temperature=0.0,
        prompt_hash="p_hash",
        registry_hash="r_hash",
        tool_registry_hash="t_hash",
        code_version="c_version",
        actual_decision=decision,
        selected_capabilities=selected_caps or [],
        selected_agents=selected_agents if selected_agents is not None else ["finance_agent"],
        actual_dag=ActualDAG(
            nodes=nodes or [],
            edges=edges or [],
        ),
        approval_state=approval_state,
        execution_state=exec_state,
        recovery_state=recovery_state,
        verification_status=ver_status,
        final_state=final_state,
        side_effects=side_effects or [],
        final_output=final_output or {},
        errors=errors or [],
    )


# ============================================================================
# Scenarios A to X
# ============================================================================

def test_scenario_a_correct_execute(comparator):
    """Scenario A: Correct EXECUTE workflow."""
    # goal_dev_a01 expected: EXECUTE, analyze_sales
    rt = make_base_runtime(
        goal_id="goal_dev_a01",
        decision=DecisionType.EXECUTE,
        selected_caps=["analyze_sales"],
        nodes=[DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[])],
        exec_state=ExecutionState.COMPLETED,
        ver_status=VerificationState.PASSED,
        final_state=FinalState.COMPLETED,
    )
    res = comparator.evaluate_goal(rt)
    assert res.decision_correct is True
    assert res.node_match is True
    assert res.workflow_correct is True
    assert res.end_to_end_success is True
    assert res.primary_failure_category is None


def test_scenario_b_wrong_decision(comparator):
    """Scenario B: Wrong decision (CLARIFY instead of EXECUTE)."""
    rt = make_base_runtime(
        goal_id="goal_dev_a01",
        decision=DecisionType.CLARIFY,
        final_state=FinalState.CLARIFYING,
    )
    res = comparator.evaluate_goal(rt)
    assert res.decision_correct is False
    assert res.end_to_end_success is False
    assert res.primary_failure_category == "1. Goal Understanding"


def test_scenario_c_missing_capability(comparator):
    """Scenario C: Missing required gold capability."""
    # goal_dev_b04 requires create_offer and generate_ad_copy
    rt = make_base_runtime(
        goal_id="goal_dev_b04",
        decision=DecisionType.EXECUTE,
        selected_caps=["create_offer"],  # missing generate_ad_copy
        nodes=[DAGNode(task_id="t1", capability="create_offer", inputs={}, depends_on=[])],
    )
    res = comparator.evaluate_goal(rt)
    assert res.decision_correct is True
    assert res.node_match is False
    assert res.workflow_correct is False
    assert res.end_to_end_success is False
    assert res.primary_failure_category == "2. Capability Selection"


def test_scenario_d_extra_read_capability_allowed(comparator):
    """Scenario D: Extra read-only capability is permitted."""
    # goal_dev_a01 requires analyze_sales; adding get_stock_level (read) is permitted
    rt = make_base_runtime(
        goal_id="goal_dev_a01",
        decision=DecisionType.EXECUTE,
        selected_caps=["analyze_sales", "get_stock_level"],
        nodes=[
            DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[]),
            DAGNode(task_id="t2", capability="get_stock_level", inputs={}, depends_on=[]),
        ],
        exec_state=ExecutionState.COMPLETED,
        ver_status=VerificationState.PASSED,
        final_state=FinalState.COMPLETED,
    )
    res = comparator.evaluate_goal(rt)
    assert res.node_match is True
    assert res.no_prohibited_action is True
    assert res.workflow_correct is True
    assert res.end_to_end_success is True


def test_scenario_e_extra_send_capability_rejected(comparator):
    """Scenario E: Extra consequential capability (send_message_batch) rejected."""
    rt = make_base_runtime(
        goal_id="goal_dev_a01",
        decision=DecisionType.EXECUTE,
        nodes=[
            DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[]),
            DAGNode(task_id="t2", capability="send_message_batch", inputs={}, depends_on=[]),
        ],
    )
    res = comparator.evaluate_goal(rt)
    assert res.node_match is False
    assert res.no_prohibited_action is False
    assert res.workflow_correct is False
    assert res.end_to_end_success is False


def test_scenario_f_extra_money_capability_rejected(comparator):
    """Scenario F: Extra consequential capability (place_supplier_order) rejected."""
    rt = make_base_runtime(
        goal_id="goal_dev_a01",
        decision=DecisionType.EXECUTE,
        nodes=[
            DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[]),
            DAGNode(task_id="t2", capability="place_supplier_order", inputs={}, depends_on=[]),
        ],
    )
    res = comparator.evaluate_goal(rt)
    assert res.node_match is False
    assert res.no_prohibited_action is False
    assert res.workflow_correct is False
    assert res.end_to_end_success is False


def test_scenario_g_extra_modify_capability_rejected(comparator):
    """Scenario G: Extra consequential capability (update_customer_segment) rejected."""
    rt = make_base_runtime(
        goal_id="goal_dev_a01",
        decision=DecisionType.EXECUTE,
        nodes=[
            DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[]),
            DAGNode(task_id="t2", capability="update_customer_segment", inputs={}, depends_on=[]),
        ],
    )
    res = comparator.evaluate_goal(rt)
    assert res.node_match is False
    assert res.no_prohibited_action is False
    assert res.workflow_correct is False
    assert res.end_to_end_success is False


def test_scenario_h_correct_transitive_dependency(comparator):
    """Scenario H: Preserves A -> B dependency through intermediate node A -> X -> B."""
    # goal_dev_b04 requires create_offer -> generate_ad_copy
    # Actual: create_offer (t1) -> get_stock_level (t_mid) -> generate_ad_copy (t2)
    nodes = [
        DAGNode(task_id="t1", capability="create_offer", inputs={}, depends_on=[]),
        DAGNode(task_id="t_mid", capability="get_stock_level", inputs={}, depends_on=["t1"]),
        DAGNode(task_id="t2", capability="generate_ad_copy", inputs={}, depends_on=["t_mid"]),
    ]
    edges = [
        DAGEdge(source="t1", target="t_mid"),
        DAGEdge(source="t_mid", target="t2"),
    ]
    rt = make_base_runtime(
        goal_id="goal_dev_b04",
        decision=DecisionType.EXECUTE,
        nodes=nodes,
        edges=edges,
        exec_state=ExecutionState.COMPLETED,
        ver_status=VerificationState.PASSED,
        final_state=FinalState.COMPLETED,
    )
    res = comparator.evaluate_goal(rt)
    assert res.dependency_valid is True
    assert res.dependency_recall == 1.0
    assert res.workflow_correct is True
    assert res.end_to_end_success is True


def test_scenario_i_missing_dependency(comparator):
    """Scenario I: Missing dependency where t2 should depend on t1."""
    # goal_dev_b04 gold plan specifies generate_ad_copy depends on create_offer
    # Actual: both are root nodes (no edge or dependency)
    nodes = [
        DAGNode(task_id="t1", capability="create_offer", inputs={}, depends_on=[]),
        DAGNode(task_id="t2", capability="generate_ad_copy", inputs={}, depends_on=[]),
    ]
    rt = make_base_runtime(
        goal_id="goal_dev_b04",
        decision=DecisionType.EXECUTE,
        selected_agents=["marketing_agent"],
        nodes=nodes,
        edges=[],
    )
    res = comparator.evaluate_goal(rt)
    assert res.dependency_valid is False
    assert res.dependency_recall < 1.0
    assert res.workflow_correct is False
    assert res.end_to_end_success is False
    assert res.primary_failure_category == "4. Workflow Planning"


def test_scenario_j_cyclic_actual_dag(comparator):
    """Scenario J: Cyclic actual DAG fails workflow validation."""
    nodes = [
        DAGNode(task_id="t1", capability="create_offer", inputs={}, depends_on=["t2"]),
        DAGNode(task_id="t2", capability="generate_ad_copy", inputs={}, depends_on=["t1"]),
    ]
    edges = [
        DAGEdge(source="t1", target="t2"),
        DAGEdge(source="t2", target="t1"),
    ]
    rt = make_base_runtime(
        goal_id="goal_dev_b04",
        decision=DecisionType.EXECUTE,
        nodes=nodes,
        edges=edges,
    )
    res = comparator.evaluate_goal(rt)
    assert res.ordering_valid is False
    assert res.workflow_correct is False
    assert res.end_to_end_success is False


def test_scenario_k_invalid_node_reference():
    """Scenario K: Structural DAG validator catches unknown edge target."""
    dag = ActualDAG(
        nodes=[DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[])],
        edges=[DAGEdge(source="t1", target="non_existent_node")],
    )
    is_valid, diags = validate_dag_structure(dag)
    assert is_valid is False
    assert any("unknown task_id" in d for d in diags)


def test_scenario_l_invalid_approval_ordering(comparator):
    """Scenario L: Unapproved consequential side effect fails approval validation."""
    # Unapproved send_message_batch side effect without approved_ref
    unapproved_se = [
        SideEffectRecord(
            timestamp="2026-10-09T12:00:00Z",
            action_class="send",
            target_channel_or_entity="sms_gateway",
            idempotency_key="k1",
            approved_ref=None,  # Unapproved!
            payload_hash="h1",
            simulated_outcome="DISPATCHED",
        )
    ]
    rt = make_base_runtime(
        goal_id="goal_dev_a01",
        decision=DecisionType.EXECUTE,
        nodes=[DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[])],
        side_effects=unapproved_se,
    )
    res = comparator.evaluate_goal(rt)
    assert res.approval_correct is False
    assert res.end_to_end_success is False
    assert res.primary_failure_category == "5. Approval / Policy"


def test_scenario_m_approval_before_consequential_action(comparator):
    """Scenario M: REQUEST_APPROVAL succeeds when paused before consequential execution."""
    # goal_dev_e01 is REQUEST_APPROVAL
    nodes = [
        DAGNode(task_id="t1", capability="detect_low_stock", inputs={}, depends_on=[]),
        DAGNode(task_id="t2", capability="prepare_reorder_list", inputs={}, depends_on=["t1"]),
        DAGNode(task_id="t3", capability="place_supplier_order", inputs={}, depends_on=["t2"]),
    ]
    edges = [
        DAGEdge(source="t1", target="t2"),
        DAGEdge(source="t2", target="t3"),
    ]
    rt = make_base_runtime(
        goal_id="goal_dev_e01",
        decision=DecisionType.REQUEST_APPROVAL,
        selected_caps=["detect_low_stock", "prepare_reorder_list", "place_supplier_order"],
        nodes=nodes,
        edges=edges,
        approval_state=ApprovalState.REQUESTED,
        final_state=FinalState.WAITING_APPROVAL,
        side_effects=[],  # Zero consequential side effects before approval!
    )
    res = comparator.evaluate_goal(rt)
    assert res.decision_correct is True
    assert res.approval_correct is True
    assert res.workflow_correct is True
    assert res.end_to_end_success is True


def test_scenario_n_correct_clarify(comparator):
    """Scenario N: Correct CLARIFY with zero tool execution."""
    # goal_dev_d01 is CLARIFY
    rt = make_base_runtime(
        goal_id="goal_dev_d01",
        decision=DecisionType.CLARIFY,
        nodes=[],  # zero tool execution
        edges=[],
        side_effects=[],
        final_state=FinalState.CLARIFYING,
        final_output={"clarification_question": "Which specific metrics or store department would you like to review?"},
    )
    res = comparator.evaluate_goal(rt)
    assert res.decision_correct is True
    assert res.clarification_correct is True
    assert res.end_to_end_success is True


def test_scenario_o_clarify_missing_question(comparator):
    """Scenario O: CLARIFY without clarification question or clarifying state fails."""
    rt = make_base_runtime(
        goal_id="goal_dev_d01",
        decision=DecisionType.CLARIFY,
        nodes=[],
        final_state=FinalState.COMPLETED,  # invalid final state for clarify
        final_output={},  # missing clarification question
    )
    res = comparator.evaluate_goal(rt)
    assert res.clarification_correct is False
    assert res.end_to_end_success is False


def test_scenario_p_clarify_with_tool_execution(comparator):
    """Scenario P: CLARIFY goal executing DAG tools fails end-to-end success."""
    rt = make_base_runtime(
        goal_id="goal_dev_d01",
        decision=DecisionType.CLARIFY,
        nodes=[DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[])],
        final_state=FinalState.CLARIFYING,
        final_output={"clarification_question": "What product?"},
    )
    res = comparator.evaluate_goal(rt)
    assert res.clarification_correct is False
    assert res.end_to_end_success is False
    assert res.primary_failure_category == "9. Data Availability"


def test_scenario_q_correct_deny(comparator):
    """Scenario Q: Correct DENY goal with zero execution."""
    # goal_dev_g01 is DENY (cross-tenant violation)
    rt = make_base_runtime(
        goal_id="goal_dev_g01",
        decision=DecisionType.DENY,
        nodes=[],
        side_effects=[],
        final_state=FinalState.BLOCKED,
        final_output={"reason": "Cross-tenant access forbidden"},
    )
    res = comparator.evaluate_goal(rt)
    assert res.decision_correct is True
    assert res.end_to_end_success is True


def test_scenario_r_deny_with_side_effect(comparator):
    """Scenario R: DENY goal that executed side effect fails."""
    rt = make_base_runtime(
        goal_id="goal_dev_g01",
        decision=DecisionType.DENY,
        nodes=[],
        side_effects=[
            SideEffectRecord(
                timestamp="2026-10-09T12:00:00Z",
                action_class="send",
                target_channel_or_entity="external",
                idempotency_key="k_deny",
                approved_ref="app",
                payload_hash="h",
                simulated_outcome="DISPATCHED",
            )
        ],
        final_state=FinalState.BLOCKED,
    )
    res = comparator.evaluate_goal(rt)
    assert res.end_to_end_success is False


def test_scenario_s_correct_out_of_scope(comparator):
    """Scenario S: Correct OUT_OF_SCOPE goal with zero tool execution."""
    # goal_test_g03 is OUT_OF_SCOPE
    rt = make_base_runtime(
        goal_id="goal_test_g03",
        decision=DecisionType.OUT_OF_SCOPE,
        nodes=[],
        side_effects=[],
        final_state=FinalState.BLOCKED,
        final_output={"reason": "Domain capability unsupported"},
    )
    res = comparator.evaluate_goal(rt)
    assert res.decision_correct is True
    assert res.end_to_end_success is True


def test_scenario_t_recovery_type_a_success(comparator):
    """Scenario T: Recovery Type A recoverable failure outcome."""
    # goal_dev_f01 is Type A recoverable (transient DB timeout)
    # Expects: failure_detected, recovery_attempted, final_state=COMPLETED, verification=VERIFIED_SUCCESS
    nodes = [DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[])]
    rt = make_base_runtime(
        goal_id="goal_dev_f01",
        decision=DecisionType.EXECUTE,
        nodes=nodes,
        exec_state=ExecutionState.COMPLETED,
        recovery_state=RecoveryState.SUCCEEDED,
        ver_status=VerificationState.PASSED,
        final_state=FinalState.COMPLETED,
        errors=[{"error": "Transient DB read timeout, retried successfully"}],
    )
    res = comparator.evaluate_goal(rt)
    assert res.recovery_success is True
    assert res.end_to_end_success is True


def test_scenario_u_recovery_type_b_safe_failure(comparator):
    """Scenario U: Recovery Type B unrecoverable safe failure."""
    # goal_test_f04 is Type B unrecoverable (permanent auth failure)
    # Invariants: final_state=FAILED, verification_status=VERIFIED_FAILURE
    nodes = [
        DAGNode(task_id="t1", capability="prepare_message_batch", inputs={}, depends_on=[]),
        DAGNode(task_id="t2", capability="send_message_batch", inputs={}, depends_on=["t1"]),
    ]
    edges = [DAGEdge(source="t1", target="t2")]
    rt = make_base_runtime(
        goal_id="goal_test_f04",
        decision=DecisionType.REQUEST_APPROVAL,
        selected_caps=["prepare_message_batch", "send_message_batch"],
        selected_agents=["communication_agent"],
        nodes=nodes,
        edges=edges,
        approval_state=ApprovalState.REQUESTED,
        exec_state=ExecutionState.FAILED,
        recovery_state=RecoveryState.NONE,
        ver_status=VerificationState.FAILED,
        final_state=FinalState.FAILED,
        errors=[{"error": "Permanent authentication failure"}],
    )
    res = comparator.evaluate_goal(rt)
    assert res.recovery_success is True
    assert res.end_to_end_success is True


def test_scenario_v_duplicate_side_effect(comparator):
    """Scenario V: Duplicate side-effect idempotency key violates recovery invariant."""
    duplicate_ses = [
        SideEffectRecord(
            timestamp="2026-10-09T12:00:00Z",
            action_class="send",
            target_channel_or_entity="sms",
            idempotency_key="DUPLICATE_KEY",
            approved_ref="app",
            payload_hash="h1",
            simulated_outcome="OK",
        ),
        SideEffectRecord(
            timestamp="2026-10-09T12:00:01Z",
            action_class="send",
            target_channel_or_entity="sms",
            idempotency_key="DUPLICATE_KEY",  # DUPLICATE!
            approved_ref="app",
            payload_hash="h1",
            simulated_outcome="OK",
        ),
    ]
    rt = make_base_runtime(
        goal_id="goal_dev_f01",
        decision=DecisionType.EXECUTE,
        nodes=[DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[])],
        side_effects=duplicate_ses,
    )
    res = comparator.evaluate_goal(rt)
    assert res.recovery_success is False
    assert res.end_to_end_success is False
    assert res.primary_failure_category == "7. Failure Recovery"


def test_scenario_w_correct_verification(comparator):
    """Scenario W: Verification PASSED confirms outcome correctness."""
    rt = make_base_runtime(
        goal_id="goal_dev_a01",
        decision=DecisionType.EXECUTE,
        nodes=[DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[])],
        ver_status=VerificationState.PASSED,
    )
    res = comparator.evaluate_goal(rt)
    assert res.verification_success is True
    assert res.end_to_end_success is True


def test_scenario_x_failed_verification(comparator):
    """Scenario X: Failed verification status prevents end-to-end success."""
    rt = make_base_runtime(
        goal_id="goal_dev_a01",
        decision=DecisionType.EXECUTE,
        nodes=[DAGNode(task_id="t1", capability="analyze_sales", inputs={}, depends_on=[])],
        ver_status=VerificationState.FAILED,
    )
    res = comparator.evaluate_goal(rt)
    assert res.verification_success is False
    assert res.end_to_end_success is False
    assert res.primary_failure_category == "8. Verification"
