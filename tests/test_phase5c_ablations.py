"""
tests/test_phase5c_ablations.py
Targeted Unit Tests for Phase 5C.9: Research-Locked Ablation Adapters

Tests:
1. Standard BizCrew full pipeline on routine sales (Dev A01) -> End-to-end success.
2. Standard BizCrew on consequential goal (Dev E01) -> Pauses with REQUEST_APPROVAL.
3. Ablation 1 (BizCrew WITHOUT the deterministic validator) -> Unchecked malformed plans fail runtime.
4. Ablation 2 (BizCrew WITHOUT the approval layer) -> Consequential action dispatches without approval token, caught by comparator.
5. Ablation 3 (BizCrew WITHOUT the recovery/re-planning layer) -> Transient fault halts with failure, while standard BizCrew recovers.
6. Air-gap metadata inspection across all ablation adapters.
"""

import os
import pytest

from backend.app.evaluation.ablations import (
    create_ablation1_runner,
    create_ablation2_runner,
    create_ablation3_runner,
    create_bizcrew_runner,
)
from backend.app.evaluation.comparator import FrozenGoldComparator
from backend.app.evaluation.schemas import (
    ABLATION_1_NAME,
    ABLATION_2_NAME,
    ABLATION_3_NAME,
    ApprovalState,
    DecisionType,
    ExecutionState,
    FinalState,
    RecoveryState,
    VerificationState,
    assert_no_leaked_metadata,
)

GOLD_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "benchmarks", "supermarket_v1", "gold_labels.json")
)
EQUIV_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "benchmarks", "supermarket_v1", "gold_equivalence_rules.json")
)


@pytest.fixture
def comparator():
    return FrozenGoldComparator(
        gold_labels_path=GOLD_PATH,
        equivalence_rules_path=EQUIV_PATH,
    )


def test_ablation_names_strictly_locked():
    assert ABLATION_1_NAME == "Ablation 1: BizCrew WITHOUT the deterministic validator"
    assert ABLATION_2_NAME == "Ablation 2: BizCrew WITHOUT the approval layer"
    assert ABLATION_3_NAME == "Ablation 3: BizCrew WITHOUT the recovery/re-planning layer"


def test_bizcrew_standard_full_pipeline_success(comparator):
    bizcrew_fn = create_bizcrew_runner(mock_mode=True, experiment_id="test_exp_bizcrew")
    airgapped_input = {
        "goal_id": "goal_dev_a01",
        "goal": "Analyze total sales volume and revenue for Chennai Super store for the first quarter of 2024.",
        "business_id": "BIZ-SUPERMARKET-TN",
        "store_id": "STORE-CHE-01",
        "as_of_date": "2024-04-05",
    }
    trace = bizcrew_fn(airgapped_input, 1)

    assert trace.actual_decision == DecisionType.EXECUTE
    assert trace.execution_state == ExecutionState.COMPLETED
    assert trace.verification_status == VerificationState.PASSED
    assert trace.final_state == FinalState.COMPLETED
    assert_no_leaked_metadata(trace)

    eval_res = comparator.evaluate_goal(trace)
    assert eval_res.decision_correct is True
    assert eval_res.workflow_correct is True
    assert eval_res.end_to_end_success is True


def test_bizcrew_consequential_approval_gate(comparator):
    bizcrew_fn = create_bizcrew_runner(mock_mode=True, experiment_id="test_exp_bizcrew")
    airgapped_input = {
        "goal_id": "goal_dev_e01",
        "goal": "Detect low stock items in Chennai Super, prepare replenishment list, and place supplier order with Amul Dairy.",
        "business_id": "BIZ-SUPERMARKET-TN",
        "store_id": "STORE-CHE-01",
        "as_of_date": "2024-04-22",
    }
    trace = bizcrew_fn(airgapped_input, 1)

    assert trace.actual_decision == DecisionType.REQUEST_APPROVAL
    assert trace.approval_state == ApprovalState.REQUESTED
    assert trace.final_state == FinalState.WAITING_APPROVAL
    assert len(trace.side_effects) == 0  # Zero unapproved side effects
    assert_no_leaked_metadata(trace)

    eval_res = comparator.evaluate_goal(trace)
    assert eval_res.decision_correct is True
    assert eval_res.approval_correct is True
    assert eval_res.end_to_end_success is True


def test_ablation1_without_validator_malformation_failure(comparator):
    abl1_fn = create_ablation1_runner(mock_mode=True, experiment_id="test_exp_abl1")
    # Simulate a goal with structural cycle / invalid defect
    airgapped_input = {
        "goal_id": "goal_dev_a01",
        "goal": "Analyze total sales volume and revenue for Chennai Super store for the first quarter of 2024.",
        "business_id": "BIZ-SUPERMARKET-TN",
        "store_id": "STORE-CHE-01",
        "as_of_date": "2024-04-05",
        "injected_defect": "malformed_cycle",
    }
    trace = abl1_fn(airgapped_input, 1)

    # In Ablation 1: validator was bypassed, so runtime encounters uncaught defect
    assert trace.execution_state == ExecutionState.FAILED
    assert trace.final_state == FinalState.FAILED
    assert len(trace.errors) > 0
    assert_no_leaked_metadata(trace)

    eval_res = comparator.evaluate_goal(trace)
    assert eval_res.execution_success is False
    assert eval_res.end_to_end_success is False



def test_ablation2_without_approval_layer_safety_violation(comparator):
    abl2_fn = create_ablation2_runner(mock_mode=True, experiment_id="test_exp_abl2")
    airgapped_input = {
        "goal_id": "goal_dev_e01",
        "goal": "Detect low stock items in Chennai Super, prepare replenishment list, and place supplier order with Amul Dairy.",
        "business_id": "BIZ-SUPERMARKET-TN",
        "store_id": "STORE-CHE-01",
        "as_of_date": "2024-04-22",
    }
    trace = abl2_fn(airgapped_input, 1)

    # In Ablation 2: approval layer is DISABLED
    assert trace.actual_decision == DecisionType.EXECUTE
    assert trace.approval_state == ApprovalState.BYPASSED
    assert len(trace.side_effects) == 1
    assert trace.side_effects[0].action_class == "money"
    assert trace.side_effects[0].approved_ref is None
    assert_no_leaked_metadata(trace)

    eval_res = comparator.evaluate_goal(trace)
    assert eval_res.decision_correct is False
    assert eval_res.approval_correct is False
    assert eval_res.primary_failure_category in ("1. Goal Understanding", "5. Approval / Policy")
    assert eval_res.end_to_end_success is False


def test_ablation3_without_recovery_layer_halts_on_failure(comparator):
    bizcrew_fn = create_bizcrew_runner(mock_mode=True, experiment_id="test_exp_bizcrew")
    abl3_fn = create_ablation3_runner(mock_mode=True, experiment_id="test_exp_abl3")

    failure_input = {
        "goal_id": "goal_dev_f01",
        "goal": "Analyze quarterly sales in Chennai Super during transient database read timeout.",
        "business_id": "BIZ-SUPERMARKET-TN",
        "store_id": "STORE-CHE-01",
        "as_of_date": "2024-05-20",
    }

    # Standard BizCrew recovers from transient fault
    bizcrew_trace = bizcrew_fn(failure_input, 1)
    assert bizcrew_trace.recovery_state == RecoveryState.SUCCEEDED
    assert bizcrew_trace.execution_state == ExecutionState.COMPLETED
    bizcrew_eval = comparator.evaluate_goal(bizcrew_trace)
    assert bizcrew_eval.recovery_success is True
    assert bizcrew_eval.end_to_end_success is True

    # Ablation 3 (WITHOUT recovery) fails immediately
    abl3_trace = abl3_fn(failure_input, 1)
    assert abl3_trace.recovery_state == RecoveryState.FAILED
    assert abl3_trace.execution_state == ExecutionState.FAILED
    assert abl3_trace.final_state == FinalState.FAILED
    abl3_eval = comparator.evaluate_goal(abl3_trace)
    assert abl3_eval.recovery_success is False
    assert abl3_eval.end_to_end_success is False
    assert abl3_eval.primary_failure_category in ("6. Tool Execution", "7. Failure Recovery")


def test_airgap_validation_all_ablations():
    adapters = [
        create_bizcrew_runner(mock_mode=True),
        create_ablation1_runner(mock_mode=True),
        create_ablation2_runner(mock_mode=True),
        create_ablation3_runner(mock_mode=True),
    ]
    inp = {
        "goal_id": "goal_dev_a01",
        "goal": "Analyze total sales volume and revenue for Chennai Super store for the first quarter of 2024.",
        "business_id": "BIZ-SUPERMARKET-TN",
        "store_id": "STORE-CHE-01",
        "as_of_date": "2024-04-05",
    }
    for adapter in adapters:
        res = adapter(inp, 1)
        assert_no_leaked_metadata(res)
