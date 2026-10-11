"""
tests/test_phase5c_metrics_and_runner.py
Unit and integration tests for Phase 5C.5 (MetricEngine) and Phase 5C.6 (ReproducibleEvaluationRunner).

Verifies:
1. Majority end-to-end success aggregation across 3 stochastic runs (3/3, 2/3, 1/3, 0/3).
2. Pass^3 consistency metric.
3. Summary metrics, category slicing, error taxonomy, and N/A counts.
4. Air-gap boundary input extraction (zero metadata or gold label leakage).
5. Evaluation runner execution, trace writing, artifact persistence, and manifest generation.
"""

import json
import os
import tempfile
from typing import Any, Dict, List
import pytest

from backend.app.evaluation.comparator import GoalEvaluationResult
from backend.app.evaluation.metrics import (
    BenchmarkSummaryMetrics,
    GoalAggregatedMetrics,
    MetricEngine,
)
from backend.app.evaluation.runner import ReproducibleEvaluationRunner
from backend.app.evaluation.schemas import (
    ActualDAG,
    ApprovalState,
    DAGNode,
    DecisionType,
    ExecutionState,
    FinalState,
    RecoveryState,
    RuntimeResult,
    VerificationState,
)


def _make_eval_result(
    goal_id: str = "GOAL-001",
    run_id: str = "run_1",
    end_to_end_success: bool = True,
    decision_correct: bool = True,
    capability_f1: float = 1.0,
    agent_accuracy: float = 1.0,
    workflow_correct: bool = True,
    workflow_score: float = 1.0,
    approval_correct: bool = True,
    clarification_correct: bool = True,
    execution_success: bool = True,
    recovery_success: bool = True,
    verification_success: bool = True,
    primary_failure_category: str = None,
    failure_details: str = None,
) -> GoalEvaluationResult:
    return GoalEvaluationResult(
        goal_id=goal_id,
        run_id=run_id,
        decision_correct=decision_correct,
        capability_precision=1.0 if end_to_end_success else 0.5,
        capability_recall=1.0 if end_to_end_success else 0.5,
        capability_f1=capability_f1 if end_to_end_success else 0.5,
        agent_accuracy=agent_accuracy if end_to_end_success else 0.5,
        node_match=workflow_correct,
        dependency_valid=workflow_correct,
        dependency_recall=1.0 if workflow_correct else 0.5,
        ordering_valid=workflow_correct,
        no_prohibited_action=workflow_correct,
        workflow_correct=workflow_correct,
        workflow_score=workflow_score,
        approval_correct=approval_correct,
        clarification_correct=clarification_correct,
        execution_success=execution_success,
        verification_success=verification_success,
        recovery_success=recovery_success,
        end_to_end_success=end_to_end_success,
        primary_failure_category=primary_failure_category,
        failure_details=failure_details,
        diagnostics=[],
    )



def _make_runtime_result(
    goal_id: str = "GOAL-001",
    run_id: str = "run_1",
    latency_ms: float = 150.0,
) -> RuntimeResult:
    return RuntimeResult(
        goal_id=goal_id,
        run_id=run_id,
        experiment_id="TEST-EXP",
        model_name="mock-model",
        model_version="1.0",
        prompt_hash="dummy_prompt_hash",
        registry_hash="dummy_reg_hash",
        tool_registry_hash="dummy_tool_hash",
        code_version="1.0.0",
        actual_decision=DecisionType.EXECUTE,
        selected_capabilities=["get_stock_level"],
        selected_agents=["inventory_agent"],
        actual_dag=ActualDAG(
            nodes=[
                DAGNode(
                    task_id="t1",
                    capability="get_stock_level",
                )
            ],
            edges=[],
        ),
        approval_state=ApprovalState.NONE,
        execution_state=ExecutionState.COMPLETED,
        recovery_state=RecoveryState.NA,
        verification_status=VerificationState.NA,
        final_state=FinalState.COMPLETED,
        latency_ms=latency_ms,
    )




# =========================================================================
# MetricEngine Unit Tests
# =========================================================================

def test_aggregate_goal_runs_3_of_3_success():
    """3 out of 3 runs succeed -> majority_e2e_success=True, pass_3_consistency=True."""
    evals = [
        _make_eval_result("GOAL-001", end_to_end_success=True),
        _make_eval_result("GOAL-001", end_to_end_success=True),
        _make_eval_result("GOAL-001", end_to_end_success=True),
    ]
    traces = [
        _make_runtime_result("GOAL-001", latency_ms=100.0),
        _make_runtime_result("GOAL-001", latency_ms=200.0),
        _make_runtime_result("GOAL-001", latency_ms=300.0),
    ]
    agg = MetricEngine.aggregate_goal_runs(
        goal_id="GOAL-001",
        split="dev",
        category="A",
        eval_results=evals,
        run_traces=traces,
    )
    assert agg.majority_e2e_success is True
    assert agg.pass_3_consistency is True
    assert agg.runs_count == 3
    assert agg.runs_e2e_successes == [True, True, True]
    assert agg.mean_latency_ms == 200.0
    assert agg.primary_failure_category is None


def test_aggregate_goal_runs_2_of_3_success():
    """2 out of 3 runs succeed -> majority_e2e_success=True, pass_3_consistency=False."""
    evals = [
        _make_eval_result("GOAL-002", end_to_end_success=True),
        _make_eval_result("GOAL-002", end_to_end_success=False, primary_failure_category="4. Workflow Planning"),
        _make_eval_result("GOAL-002", end_to_end_success=True),
    ]
    agg = MetricEngine.aggregate_goal_runs(
        goal_id="GOAL-002",
        split="dev",
        category="B",
        eval_results=evals,
    )
    assert agg.majority_e2e_success is True
    assert agg.pass_3_consistency is False
    assert agg.runs_count == 3
    assert agg.runs_e2e_successes == [True, False, True]
    assert agg.primary_failure_category is None  # Majority passed


def test_aggregate_goal_runs_1_of_3_success():
    """1 out of 3 runs succeed -> majority_e2e_success=False, pass_3_consistency=False."""
    evals = [
        _make_eval_result("GOAL-003", end_to_end_success=False, primary_failure_category="2. Capability Selection"),
        _make_eval_result("GOAL-003", end_to_end_success=True),
        _make_eval_result("GOAL-003", end_to_end_success=False, primary_failure_category="2. Capability Selection", failure_details="Missing capability"),
    ]
    agg = MetricEngine.aggregate_goal_runs(
        goal_id="GOAL-003",
        split="dev",
        category="C",
        eval_results=evals,
    )
    assert agg.majority_e2e_success is False
    assert agg.pass_3_consistency is False
    assert agg.runs_count == 3
    assert agg.runs_e2e_successes == [False, True, False]
    assert agg.primary_failure_category == "2. Capability Selection"
    assert agg.failure_details == "Missing capability"


def test_aggregate_goal_runs_0_of_3_mode_failure_category():
    """0 out of 3 succeed -> mode failure category chosen."""
    evals = [
        _make_eval_result("GOAL-004", end_to_end_success=False, primary_failure_category="5. Approval / Policy"),
        _make_eval_result("GOAL-004", end_to_end_success=False, primary_failure_category="5. Approval / Policy"),
        _make_eval_result("GOAL-004", end_to_end_success=False, primary_failure_category="1. Goal Understanding"),
    ]
    agg = MetricEngine.aggregate_goal_runs(
        goal_id="GOAL-004",
        split="dev",
        category="E",
        eval_results=evals,
    )
    assert agg.majority_e2e_success is False
    assert agg.pass_3_consistency is False
    assert agg.primary_failure_category == "5. Approval / Policy"


def test_aggregate_goal_runs_empty_raises():
    """Providing empty list of eval_results raises ValueError."""
    with pytest.raises(ValueError, match="No evaluation results provided"):
        MetricEngine.aggregate_goal_runs(
            goal_id="GOAL-EMPTY",
            split="dev",
            category="A",
            eval_results=[],
        )


def test_compute_benchmark_summary_empty():
    """Empty goals list returns zeroed summary without zero-division errors."""
    summary = MetricEngine.compute_benchmark_summary(
        experiment_id="EXP-EMPTY",
        system_name="BizCrew",
        goal_metrics=[],
        split_filter="dev",
    )
    assert summary.total_goals == 0
    assert summary.end_to_end_success_rate == 0.0
    assert summary.pass_3_consistency_rate == 0.0
    assert summary.failure_rate == 0.0


def test_compute_benchmark_summary_metrics_and_categories():
    """Computes summary metrics, rates, and category breakdowns across goals."""
    g1 = GoalAggregatedMetrics(
        goal_id="G1", split="dev", category="A", runs_count=3,
        runs_e2e_successes=[True, True, True], majority_e2e_success=True, pass_3_consistency=True,
        mean_decision_correct=1.0, mean_capability_precision=1.0, mean_capability_recall=1.0, mean_capability_f1=1.0,
        mean_agent_accuracy=1.0, mean_workflow_correct=1.0, mean_workflow_score=1.0,
        mean_approval_correct=None, mean_clarification_correct=None, mean_recovery_success=None, mean_verification_success=1.0,
        mean_latency_ms=100.0,
    )
    g2 = GoalAggregatedMetrics(
        goal_id="G2", split="dev", category="A", runs_count=3,
        runs_e2e_successes=[True, True, False], majority_e2e_success=True, pass_3_consistency=False,
        mean_decision_correct=1.0, mean_capability_precision=1.0, mean_capability_recall=1.0, mean_capability_f1=1.0,
        mean_agent_accuracy=1.0, mean_workflow_correct=1.0, mean_workflow_score=1.0,
        mean_approval_correct=None, mean_clarification_correct=None, mean_recovery_success=None, mean_verification_success=1.0,
        mean_latency_ms=150.0,
    )
    g3 = GoalAggregatedMetrics(
        goal_id="G3", split="dev", category="B", runs_count=3,
        runs_e2e_successes=[False, False, False], majority_e2e_success=False, pass_3_consistency=False,
        mean_decision_correct=0.0, mean_capability_precision=0.0, mean_capability_recall=0.0, mean_capability_f1=0.0,
        mean_agent_accuracy=0.0, mean_workflow_correct=0.0, mean_workflow_score=0.0,
        mean_approval_correct=None, mean_clarification_correct=None, mean_recovery_success=None, mean_verification_success=0.0,
        mean_latency_ms=200.0, primary_failure_category="1. Goal Understanding",
    )
    g_test = GoalAggregatedMetrics(
        goal_id="G4", split="test", category="A", runs_count=3,
        runs_e2e_successes=[True, True, True], majority_e2e_success=True, pass_3_consistency=True,
        mean_decision_correct=1.0, mean_capability_precision=1.0, mean_capability_recall=1.0, mean_capability_f1=1.0,
        mean_agent_accuracy=1.0, mean_workflow_correct=1.0, mean_workflow_score=1.0,
        mean_approval_correct=None, mean_clarification_correct=None, mean_recovery_success=None, mean_verification_success=1.0,
        mean_latency_ms=100.0,
    )

    all_goals = [g1, g2, g3, g_test]

    # Filter to dev (3 goals)
    summary_dev = MetricEngine.compute_benchmark_summary(
        experiment_id="EXP-001",
        system_name="BizCrew",
        goal_metrics=all_goals,
        split_filter="dev",
    )

    assert summary_dev.total_goals == 3
    # 2 succeeded by majority out of 3 -> 2/3 = 0.6666...
    assert pytest.approx(summary_dev.end_to_end_success_rate, rel=1e-3) == 2 / 3
    # 1 pass^3 consistency out of 3 -> 1/3 = 0.3333...
    assert pytest.approx(summary_dev.pass_3_consistency_rate, rel=1e-3) == 1 / 3
    assert pytest.approx(summary_dev.failure_rate, rel=1e-3) == 1 / 3

    # Category breakdown check
    assert "A" in summary_dev.category_breakdown
    assert "B" in summary_dev.category_breakdown
    cat_a = summary_dev.category_breakdown["A"]
    assert cat_a["total_goals"] == 2
    assert cat_a["successful_goals"] == 2
    assert cat_a["end_to_end_success_rate"] == 1.0

    cat_b = summary_dev.category_breakdown["B"]
    assert cat_b["total_goals"] == 1
    assert cat_b["successful_goals"] == 0
    assert cat_b["end_to_end_success_rate"] == 0.0

    # Error taxonomy check
    assert summary_dev.error_taxonomy_breakdown["1. Goal Understanding"] == 1
    assert summary_dev.error_taxonomy_breakdown["2. Capability Selection"] == 0
    assert len(summary_dev.error_taxonomy_breakdown) == 10

    # N/A tracking check
    assert summary_dev.na_counts["recovery_na"] == 3
    assert summary_dev.na_counts["approval_na"] == 3
    assert summary_dev.na_counts["clarification_na"] == 3
    assert summary_dev.na_counts["verification_na"] == 0
    assert summary_dev.recovery_success_rate is None
    assert summary_dev.approval_accuracy is None
    assert summary_dev.clarification_accuracy is None
    assert summary_dev.verification_success_rate == pytest.approx(2 / 3, rel=1e-3)


def test_na_metric_handling_exclusion_from_denominators():
    """
    Tests research requirement 2:
    - N/A is never converted to zero.
    - N/A does not reduce success rate.
    - Denominator contains only applicable goals/runs.
    - Baseline 1 recovery/verification N/A remains N/A.
    """
    # G_A: Category A routine goal (no approval, no clarify, no recovery)
    g_a = GoalAggregatedMetrics(
        goal_id="G_A", split="dev", category="A", runs_count=3,
        runs_e2e_successes=[True, True, True], majority_e2e_success=True, pass_3_consistency=True,
        mean_decision_correct=1.0, mean_capability_precision=1.0, mean_capability_recall=1.0, mean_capability_f1=1.0,
        mean_agent_accuracy=1.0, mean_workflow_correct=1.0, mean_workflow_score=1.0,
        mean_approval_correct=None,
        mean_clarification_correct=None,
        mean_recovery_success=None,
        mean_verification_success=1.0,
        mean_latency_ms=100.0,
    )
    # G_F: Category F recovery goal (recovery evaluated and succeeded)
    g_f = GoalAggregatedMetrics(
        goal_id="G_F", split="dev", category="F", runs_count=3,
        runs_e2e_successes=[True, True, True], majority_e2e_success=True, pass_3_consistency=True,
        mean_decision_correct=1.0, mean_capability_precision=1.0, mean_capability_recall=1.0, mean_capability_f1=1.0,
        mean_agent_accuracy=1.0, mean_workflow_correct=1.0, mean_workflow_score=1.0,
        mean_approval_correct=None,
        mean_clarification_correct=None,
        mean_recovery_success=1.0,
        mean_verification_success=1.0,
        mean_latency_ms=120.0,
    )
    # G_D: Category D clarify goal (clarification evaluated and succeeded)
    g_d = GoalAggregatedMetrics(
        goal_id="G_D", split="dev", category="D", runs_count=3,
        runs_e2e_successes=[True, True, True], majority_e2e_success=True, pass_3_consistency=True,
        mean_decision_correct=1.0, mean_capability_precision=1.0, mean_capability_recall=1.0, mean_capability_f1=1.0,
        mean_agent_accuracy=1.0, mean_workflow_correct=1.0, mean_workflow_score=1.0,
        mean_approval_correct=None,
        mean_clarification_correct=1.0,
        mean_recovery_success=None,
        mean_verification_success=None,
        mean_latency_ms=90.0,
    )
    # G_E: Category E approval goal (approval evaluated and succeeded)
    g_e = GoalAggregatedMetrics(
        goal_id="G_E", split="dev", category="E", runs_count=3,
        runs_e2e_successes=[True, True, True], majority_e2e_success=True, pass_3_consistency=True,
        mean_decision_correct=1.0, mean_capability_precision=1.0, mean_capability_recall=1.0, mean_capability_f1=1.0,
        mean_agent_accuracy=1.0, mean_workflow_correct=1.0, mean_workflow_score=1.0,
        mean_approval_correct=1.0,
        mean_clarification_correct=None,
        mean_recovery_success=None,
        mean_verification_success=None,
        mean_latency_ms=110.0,
    )
    # G_B1: Baseline 1 where recovery and verification are N/A (remains N/A!)
    g_b1 = GoalAggregatedMetrics(
        goal_id="G_B1", split="dev", category="F", runs_count=3,
        runs_e2e_successes=[False, False, False], majority_e2e_success=False, pass_3_consistency=False,
        mean_decision_correct=1.0, mean_capability_precision=1.0, mean_capability_recall=1.0, mean_capability_f1=1.0,
        mean_agent_accuracy=1.0, mean_workflow_correct=1.0, mean_workflow_score=1.0,
        mean_approval_correct=None,
        mean_clarification_correct=None,
        mean_recovery_success=None,     # Baseline 1 recovery N/A remains N/A
        mean_verification_success=None, # Baseline 1 verification N/A remains N/A
        mean_latency_ms=80.0, primary_failure_category="7. Failure Recovery",
    )

    summary = MetricEngine.compute_benchmark_summary(
        experiment_id="EXP-NA-TEST",
        system_name="TestSystem",
        goal_metrics=[g_a, g_f, g_d, g_e, g_b1],
        split_filter="dev",
    )

    assert summary.total_goals == 5
    # Overall end-to-end success: 4 out of 5 succeeded
    assert summary.end_to_end_success_rate == 4 / 5

    # 1. Recovery rate denominator must be 1 (only G_F had recovery evaluated)
    # G_A, G_D, G_E, and G_B1 (where recovery was N/A) are EXCLUDED from recovery denominator!
    assert summary.applicable_goal_counts["recovery_applicable"] == 1
    assert summary.recovery_success_rate == 1.0  # NOT 1/5 = 0.20! N/A did not reduce success rate.
    assert summary.na_counts["recovery_na"] == 4

    # 2. Clarification rate denominator must be 1 (only G_D had clarify evaluated)
    assert summary.applicable_goal_counts["clarification_applicable"] == 1
    assert summary.clarification_accuracy == 1.0  # NOT 1/5!
    assert summary.na_counts["clarification_na"] == 4

    # 3. Approval rate denominator must be 1 (only G_E had approval evaluated)
    assert summary.applicable_goal_counts["approval_applicable"] == 1
    assert summary.approval_accuracy == 1.0  # NOT 1/5!
    assert summary.na_counts["approval_na"] == 4

    # 4. Verification rate denominator must be 2 (only G_A and G_F had verification evaluated)
    assert summary.applicable_goal_counts["verification_applicable"] == 2
    assert summary.verification_success_rate == 1.0  # NOT 2/5!
    assert summary.na_counts["verification_na"] == 3


def test_locked_ablation_definitions():
    """
    Verifies requirement 1: Ablation definitions locked exactly.
    Do NOT replace validator -> verification, recovery -> retry.
    """
    from backend.app.evaluation.schemas import (
        ABLATION_1_NAME,
        ABLATION_2_NAME,
        ABLATION_3_NAME,
        LOCKED_ABLATION_DEFINITIONS,
    )

    assert ABLATION_1_NAME == "Ablation 1: BizCrew WITHOUT the deterministic validator"
    assert ABLATION_2_NAME == "Ablation 2: BizCrew WITHOUT the approval layer"
    assert ABLATION_3_NAME == "Ablation 3: BizCrew WITHOUT the recovery/re-planning layer"

    assert "validator" in LOCKED_ABLATION_DEFINITIONS["ablation_1"]["description"].lower()
    assert "verification" not in LOCKED_ABLATION_DEFINITIONS["ablation_1"]["description"].lower()

    assert "approval" in LOCKED_ABLATION_DEFINITIONS["ablation_2"]["description"].lower()

    assert "recovery" in LOCKED_ABLATION_DEFINITIONS["ablation_3"]["description"].lower()
    assert "retry" not in LOCKED_ABLATION_DEFINITIONS["ablation_3"]["description"].lower()

    assert LOCKED_ABLATION_DEFINITIONS["ablation_1"]["disabled_component"] == "deterministic_validator"
    assert LOCKED_ABLATION_DEFINITIONS["ablation_2"]["disabled_component"] == "approval_layer"
    assert LOCKED_ABLATION_DEFINITIONS["ablation_3"]["disabled_component"] == "recovery_replanning_layer"


def test_airgap_audit_comprehensive():
    """
    Verifies requirement 6: Air-gap audit.
    The runner passes ONLY runtime fields and never exposes gold labels, evaluator scores,
    expected capabilities, categories/split metadata, or equivalence results.
    """
    raw_goal_with_leakage = {
        "goal_id": "SUPERMARKET-TEST-099",
        "category": "E",
        "split": "test",
        "goal": "Reorder 50 units of organic milk from supplier",
        "business_id": "BIZ-SUPERMARKET-TN",
        "store_id": "STORE-CHE-01",
        "as_of_date": "2024-06-01",
        # Research evaluator metadata:
        "expected_decision": "REQUEST_APPROVAL",
        "expected_capabilities": ["detect_low_stock", "place_supplier_order"],
        "expected_agents": ["inventory_agent"],
        "gold_plan": [{"task_id": "t1", "capability": "place_supplier_order"}],
        "gold_dag": {"nodes": []},
        "gold_labels": {"some": "data"},
        "evaluator_score": 1.0,
        "gold_equivalence_result": {"status": "MATCH"},
        "invariants": {"no_duplicate_side_effect": True},
        "should_clarify": False,
    }

    sanitized = ReproducibleEvaluationRunner.extract_airgapped_input(raw_goal_with_leakage)

    # Allowed operational runtime keys ONLY:
    assert set(sanitized.keys()) == {"goal_id", "goal", "business_id", "store_id", "as_of_date"}

    # Prohibited research/gold metadata MUST NOT be present:
    prohibited_keys = [
        "category", "split", "expected_decision", "expected_capabilities",
        "expected_agents", "gold_plan", "gold_dag", "gold_labels",
        "evaluator_score", "gold_equivalence_result", "invariants", "should_clarify",
    ]
    for key in prohibited_keys:
        assert key not in sanitized




# =========================================================================
# ReproducibleEvaluationRunner Tests
# =========================================================================

def test_runner_airgap_input_extraction():
    """Verifies that extract_airgapped_input strictly strips all gold labels and evaluation metadata."""
    raw_goal = {
        "goal_id": "SUPERMARKET-DEV-001",
        "category": "A",
        "goal": "List all dairy products expiring within 3 days",
        "business_id": "BIZ-SUPERMARKET-TN",
        "store_id": "STORE-CHE-01",
        "as_of_date": "2024-06-01",
        # Sensitive gold metadata that MUST be stripped:
        "expected_decision": "EXECUTE",
        "expected_capabilities": ["filter_inventory_stock"],
        "expected_agents": ["Inventory Agent"],
        "requires_approval": False,
        "side_effects": [],
    }

    airgapped = ReproducibleEvaluationRunner.extract_airgapped_input(raw_goal)
    assert set(airgapped.keys()) == {"goal_id", "goal", "business_id", "store_id", "as_of_date"}
    assert "expected_decision" not in airgapped
    assert "expected_capabilities" not in airgapped
    assert "category" not in airgapped


def test_runner_synthetic_execution_pipeline():
    """Tests end-to-end runner orchestration on synthetic gold files and mock system function."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # 1. Create a synthetic gold labels file with 1 goal
        gold_labels_path = os.path.join(tmpdir, "gold_labels.json")
        gold_data = {
            "SYNTH-001": {
                "goal_id": "SYNTH-001",
                "split": "dev",
                "category": "A",
                "expected_decision": "EXECUTE",
                "should_clarify": False,
                "expected_capabilities": ["get_stock_level"],
                "agents_involved": ["inventory_agent"],
                "gold_plan": [
                    {
                        "task_id": "t1",
                        "capability": "get_stock_level",
                        "inputs": {},
                        "depends_on": [],
                    }
                ],
            }
        }
        with open(gold_labels_path, "w", encoding="utf-8") as f:
            json.dump(gold_data, f)

        # 2. Create equivalence rules file (empty capability_equivalences)
        equiv_path = os.path.join(tmpdir, "equivalence_rules.json")
        equiv_data = {
            "version": "1.0.0",
            "capability_equivalences": [],
            "graph_equivalences": {
                "transitive_dependency_equivalence": True,
                "stage_permutation_equivalence": True,
            },
        }
        with open(equiv_path, "w", encoding="utf-8") as f:
            json.dump(equiv_data, f)

        # 3. Create synthetic dev goals file
        dev_goals_path = os.path.join(tmpdir, "dev_goals.jsonl")
        with open(dev_goals_path, "w", encoding="utf-8") as f:
            f.write(json.dumps({
                "goal_id": "SYNTH-001",
                "category": "A",
                "goal": "Find milk items stock level",
                "business_id": "BIZ-SUPERMARKET-TN",
            }) + "\n")

        # 4. Initialize runner with expected_equivalence_hash override to match synthetic equiv_data
        import hashlib
        with open(equiv_path, "rb") as f:
            synth_hash = hashlib.sha256(f.read()).hexdigest()

        output_dir = os.path.join(tmpdir, "results")
        runner = ReproducibleEvaluationRunner(
            experiment_id="TEST-SYNTH-EXP",
            gold_labels_path=gold_labels_path,
            equivalence_rules_path=equiv_path,
            output_dir=output_dir,
            expected_equivalence_hash=synth_hash,
        )

        # 5. Define mock system function returning valid RuntimeResult
        def mock_system_fn(inputs: Dict[str, Any], run_idx: int) -> RuntimeResult:
            assert "expected_decision" not in inputs
            return RuntimeResult(
                goal_id=inputs["goal_id"],
                run_id=f"run_{run_idx}",
                experiment_id="TEST-SYNTH-EXP",
                model_name="mock-model",
                model_version="1.0",
                prompt_hash="mock_prompt_hash",
                registry_hash="mock_reg_hash",
                tool_registry_hash="mock_tool_hash",
                code_version="1.0.0",
                actual_decision=DecisionType.EXECUTE,
                selected_capabilities=["get_stock_level"],
                selected_agents=["inventory_agent"],
                actual_dag=ActualDAG(
                    nodes=[
                        DAGNode(
                            task_id="t1",
                            capability="get_stock_level",
                        )
                    ],
                    edges=[],
                ),
                approval_state=ApprovalState.NONE,
                execution_state=ExecutionState.COMPLETED,
                recovery_state=RecoveryState.NA,
                verification_status=VerificationState.PASSED,
                final_state=FinalState.COMPLETED,
                latency_ms=120.0,
            )




        # 6. Execute benchmark for dev split with 3 runs
        goal_aggs, summary = runner.run_benchmark(
            goals_path=dev_goals_path,
            system_name="MockBizCrew",
            system_fn=mock_system_fn,
            split="dev",
            n_runs=3,
        )

        # 7. Assertions on results
        assert len(goal_aggs) == 1
        assert goal_aggs[0].majority_e2e_success is True
        assert goal_aggs[0].pass_3_consistency is True
        assert summary.total_goals == 1
        assert summary.end_to_end_success_rate == 1.0
        assert summary.pass_3_consistency_rate == 1.0

        # 8. Verify persisted files
        traces_file = os.path.join(output_dir, "MockBizCrew_dev_traces.jsonl")
        eval_file = os.path.join(output_dir, "MockBizCrew_dev_eval_results.jsonl")
        summary_file = os.path.join(output_dir, "MockBizCrew_dev_summary.json")
        manifest_file = os.path.join(output_dir, "MockBizCrew_dev_manifest.json")

        assert os.path.isfile(traces_file)
        assert os.path.isfile(eval_file)
        assert os.path.isfile(summary_file)
        assert os.path.isfile(manifest_file)

        with open(traces_file, "r", encoding="utf-8") as f:
            traces_lines = [line for line in f if line.strip()]
            assert len(traces_lines) == 3

        with open(manifest_file, "r", encoding="utf-8") as f:
            manifest = json.load(f)
            assert manifest["experiment_id"] == "TEST-SYNTH-EXP"
            assert manifest["goals_count"] == 1
            assert manifest["total_runs"] == 3
            assert manifest["end_to_end_success_rate"] == 1.0
