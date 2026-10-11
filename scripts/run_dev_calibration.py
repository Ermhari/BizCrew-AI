"""
scripts/run_dev_calibration.py
Phase 5C.10: Dev Set Calibration & Instrument Verification Harness

Executes the 22 Development / Calibration goals across 3 stochastic runs (66 runs total per system)
for each experimental system:
- BizCrew (Dynamic multi-agent orchestrator)
- Baseline 1 (LLM-only direct planner)
- Baseline 2 (Static intent router)
- Ablation 1 (BizCrew WITHOUT the deterministic validator)
- Ablation 2 (BizCrew WITHOUT the approval layer)
- Ablation 3 (BizCrew WITHOUT the recovery/re-planning layer)

Strictly observes:
- Dev goals only (zero execution on held-out Test goals).
- Air-gapped input extraction (zero gold label leakage).
- Standardized summary metrics and error taxonomy bins.
- Produces persistent calibration run artifacts in results/phase5c/dev_calibration/.
"""

import os
import sys
import json
import time
from dataclasses import asdict

# Ensure project root in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.app.evaluation.runner import ReproducibleEvaluationRunner
from backend.app.evaluation.equivalence import FROZEN_EQUIVALENCE_RULES_SHA256
from backend.app.evaluation.baseline_llm_planner import create_baseline_llm_runner
from backend.app.evaluation.baseline_static_router import create_baseline_static_runner
from backend.app.evaluation.ablations import (
    create_bizcrew_runner,
    create_ablation1_runner,
    create_ablation2_runner,
    create_ablation3_runner,
)


def run_calibration():
    print("=" * 70)
    print("BizCrew AI — Phase 5C.10: Dev Set Calibration (22 Goals x 3 Runs)")
    print("=" * 70)

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    dev_goals_path = os.path.join(base_dir, "data", "benchmarks", "supermarket_v1", "dev_goals.jsonl")
    gold_labels_path = os.path.join(base_dir, "data", "benchmarks", "supermarket_v1", "gold_labels.json")
    equivalence_rules_path = os.path.join(base_dir, "data", "benchmarks", "supermarket_v1", "gold_equivalence_rules.json")
    results_dir = os.path.join(base_dir, "results", "phase5c", "dev_calibration")

    os.makedirs(results_dir, exist_ok=True)

    experiment_id = "exp_dev_calibration_v1"

    runner = ReproducibleEvaluationRunner(
        experiment_id=experiment_id,
        gold_labels_path=gold_labels_path,
        equivalence_rules_path=equivalence_rules_path,
        output_dir=results_dir,
        expected_equivalence_hash=FROZEN_EQUIVALENCE_RULES_SHA256,
    )

    systems = [
        ("bizcrew", create_bizcrew_runner(mock_mode=True, experiment_id=experiment_id)),
        ("baseline_1_llm_only", create_baseline_llm_runner(mock_mode=True, experiment_id=experiment_id)),
        ("baseline_2_static_router", create_baseline_static_runner(experiment_id=experiment_id)),
        ("ablation_1_no_validator", create_ablation1_runner(mock_mode=True, experiment_id=experiment_id)),
        ("ablation_2_no_approval", create_ablation2_runner(mock_mode=True, experiment_id=experiment_id)),
        ("ablation_3_no_recovery", create_ablation3_runner(mock_mode=True, experiment_id=experiment_id)),
    ]

    calibration_summaries = {}

    for sys_name, sys_fn in systems:
        print(f"\n--- Running Calibration: {sys_name} ---")
        t0 = time.time()
        goal_aggs, summary = runner.run_benchmark(
            goals_path=dev_goals_path,
            system_name=sys_name,
            system_fn=sys_fn,
            split="dev",
            n_runs=3,
        )
        elapsed = time.time() - t0
        print(f"Completed {sys_name} in {elapsed:.2f}s:")
        print(f"  Decision Accuracy:       {summary.decision_accuracy:.1%}")
        print(f"  Capability F1:           {summary.capability_f1:.1%}")
        print(f"  Agent Selection Acc:     {summary.agent_selection_accuracy:.1%}")
        print(f"  Workflow Correctness:    {summary.workflow_correctness_rate:.1%}")
        print(f"  Approval Accuracy:       {f'{summary.approval_accuracy:.1%}' if summary.approval_accuracy is not None else 'N/A'}")
        print(f"  Recovery Success:        {f'{summary.recovery_success_rate:.1%}' if summary.recovery_success_rate is not None else 'N/A'}")
        print(f"  System Verification:     {f'{summary.system_verification_success_rate:.1%}' if summary.system_verification_success_rate is not None else 'N/A'}")
        print(f"  Independent Outcome:     {f'{summary.independent_outcome_verification_rate:.1%}' if summary.independent_outcome_verification_rate is not None else 'N/A'}")
        print(f"  End-to-End Success Rate: {summary.end_to_end_success_rate:.1%}")
        print(f"  Pass^3 Consistency:      {summary.pass_3_consistency_rate:.1%}")
        print(f"  Mean Latency:            {summary.mean_latency_ms:.1f}ms (mock/sandbox execution latency)")

        calibration_summaries[sys_name] = asdict(summary)

    # Write combined comparison summary
    comparison_file = os.path.join(results_dir, "dev_calibration_comparison.json")
    with open(comparison_file, "w", encoding="utf-8") as f_out:
        json.dump(calibration_summaries, f_out, indent=2)

    print("\n" + "=" * 70)
    print(f"Calibration Complete! Summaries written to: {results_dir}")
    print("=" * 70)


if __name__ == "__main__":
    run_calibration()
