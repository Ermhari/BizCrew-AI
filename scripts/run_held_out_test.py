"""
scripts/run_held_out_test.py
Phase 5C.12: Held-Out Test Set Execution (38 Goals x 3 Runs x 6 Systems = 684 Logical Runs)

Executes the frozen 38-goal held-out benchmark across 3 stochastic runs for all 6 systems:
1. BizCrew (Dynamic multi-agent orchestrator)
2. Baseline 1 (LLM-only direct planner)
3. Baseline 2 (Static intent router)
4. Ablation 1 (BizCrew WITHOUT the deterministic validator)
5. Ablation 2 (BizCrew WITHOUT the approval layer)
6. Ablation 3 (BizCrew WITHOUT the recovery/re-planning layer)

Strictly observes:
- Gate 6 pre-flight cryptographic verification before Goal 1.
- Complete air-gap isolation (zero leakage of gold labels or evaluator scores).
- Controlled mock sandbox execution (zero real-world external side effects).
- Persistent raw trace and evaluation logging for statistical analysis.
- Standardized error taxonomy (1-10) and separate verification models.
"""

from dataclasses import asdict
import hashlib
import json
import os
import sys
import time
from typing import Any, Dict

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


def run_preflight_checks(base_dir: str):
    """
    SECTION 1 PRE-FLIGHT INTEGRITY CHECKS.
    Must verify that all benchmark files, freeze manifests, and comparator/metrics code
    match frozen SHA-256 hashes before Goal 1 executes.
    """
    print("\n" + "=" * 70)
    print("PHASE 5C.12 PRE-FLIGHT INTEGRITY CHECKS")
    print("=" * 70)

    # 1. Load checksums.sha256
    chk_file = os.path.join(base_dir, "data", "benchmarks", "supermarket_v1", "checksums.sha256")
    if not os.path.exists(chk_file):
        raise FileNotFoundError(f"Missing checksums file: {chk_file}")

    expected_checksums = {}
    with open(chk_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                parts = line.split(maxsplit=1)
                if len(parts) == 2:
                    expected_checksums[parts[1]] = parts[0]

    # Verify test_goals.jsonl
    test_path = os.path.join(base_dir, "data", "benchmarks", "supermarket_v1", "test_goals.jsonl")
    with open(test_path, "rb") as f:
        test_hash = hashlib.sha256(f.read()).hexdigest()
    if test_hash != expected_checksums.get("test_goals.jsonl"):
        raise ValueError(f"Pre-flight failed: test_goals.jsonl hash {test_hash} != {expected_checksums.get('test_goals.jsonl')}")
    print(f" [PASS] test_goals.jsonl SHA-256 matches frozen Phase 5B checksum: {test_hash}")

    # Verify gold_labels.json
    gold_path = os.path.join(base_dir, "data", "benchmarks", "supermarket_v1", "gold_labels.json")
    with open(gold_path, "rb") as f:
        gold_hash = hashlib.sha256(f.read()).hexdigest()
    if gold_hash != expected_checksums.get("gold_labels.json"):
        raise ValueError(f"Pre-flight failed: gold_labels.json hash {gold_hash} != {expected_checksums.get('gold_labels.json')}")
    print(f" [PASS] gold_labels.json SHA-256 matches frozen Phase 5B checksum: {gold_hash}")

    # Verify gold_equivalence_rules.json
    equiv_path = os.path.join(base_dir, "data", "benchmarks", "supermarket_v1", "gold_equivalence_rules.json")
    with open(equiv_path, "rb") as f:
        equiv_hash = hashlib.sha256(f.read()).hexdigest()
    if equiv_hash != FROZEN_EQUIVALENCE_RULES_SHA256:
        raise ValueError(f"Pre-flight failed: gold_equivalence_rules.json hash {equiv_hash} != {FROZEN_EQUIVALENCE_RULES_SHA256}")
    print(f" [PASS] gold_equivalence_rules.json SHA-256 matches frozen hash: {equiv_hash}")

    # Verify experiment_freeze_manifest.json
    manifest_path = os.path.join(base_dir, "results", "phase5c", "dev_calibration", "experiment_freeze_manifest.json")
    if not os.path.exists(manifest_path):
        raise FileNotFoundError(f"Missing experiment freeze manifest: {manifest_path}")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    for rel_path, expected_h in manifest.items():
        full_p = os.path.join(base_dir, rel_path.replace("/", os.sep))
        if not os.path.exists(full_p):
            raise FileNotFoundError(f"Manifest file missing on disk: {full_p}")
        with open(full_p, "rb") as f_in:
            actual_h = hashlib.sha256(f_in.read()).hexdigest()
        if actual_h != expected_h:
            raise ValueError(f"Pre-flight failed: Hash mismatch for '{rel_path}': actual {actual_h} != expected {expected_h}")
        print(f" [PASS] Manifest verified on disk: {rel_path}")

    # Verify zero prior test execution artifacts
    test_results_dir = os.path.join(base_dir, "results", "phase5c", "held_out_test")
    if os.path.exists(test_results_dir) and os.listdir(test_results_dir):
        raise RuntimeError(f"Pre-flight failed: Test directory already contains artifacts: {os.listdir(test_results_dir)}")
    print(" [PASS] Zero test goals previously executed in results/phase5c/held_out_test")

    print("\nALL PRE-FLIGHT INTEGRITY CHECKS PASSED SUCCESSFULLY!\n")


def run_held_out_test():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    # Step 1: Pre-flight checks
    run_preflight_checks(base_dir)

    print("=" * 70)
    print("BizCrew AI — Phase 5C.12: Held-Out Test Set Execution")
    print("38 Goals x 3 Runs x 6 Systems = 684 Logical Runs")
    print("=" * 70)

    test_goals_path = os.path.join(base_dir, "data", "benchmarks", "supermarket_v1", "test_goals.jsonl")
    gold_labels_path = os.path.join(base_dir, "data", "benchmarks", "supermarket_v1", "gold_labels.json")
    equivalence_rules_path = os.path.join(base_dir, "data", "benchmarks", "supermarket_v1", "gold_equivalence_rules.json")
    results_dir = os.path.join(base_dir, "results", "phase5c", "held_out_test")

    os.makedirs(results_dir, exist_ok=True)

    experiment_id = "exp_held_out_test_v1"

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
        ("baseline_2_static_router", create_baseline_static_router_system(experiment_id=experiment_id)),
        ("ablation_1_no_validator", create_ablation1_runner(mock_mode=True, experiment_id=experiment_id)),
        ("ablation_2_no_approval", create_ablation2_runner(mock_mode=True, experiment_id=experiment_id)),
        ("ablation_3_no_recovery", create_ablation3_runner(mock_mode=True, experiment_id=experiment_id)),
    ]

    test_summaries: Dict[str, Any] = {}
    total_logical_runs = 0

    for sys_name, sys_fn in systems:
        print(f"\n--- Running Evaluation: {sys_name} (38 goals x 3 runs = 114 runs) ---")
        t0 = time.time()
        goal_aggs, summary = runner.run_benchmark(
            goals_path=test_goals_path,
            system_name=sys_name,
            system_fn=sys_fn,
            split="test",
            n_runs=3,
        )
        elapsed = time.time() - t0
        runs_count = len(goal_aggs) * 3
        total_logical_runs += runs_count

        print(f"Completed {sys_name} in {elapsed:.2f}s ({runs_count} runs):")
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

        test_summaries[sys_name] = asdict(summary)

    # Write combined comparison summary
    comparison_file = os.path.join(results_dir, "held_out_test_comparison.json")
    with open(comparison_file, "w", encoding="utf-8") as f_out:
        json.dump(test_summaries, f_out, indent=2)

    print("\n" + "=" * 70)
    print(f"Gate 6 Execution Complete!")
    print(f"Total Logical Runs Executed: {total_logical_runs} / 684")
    print(f"Artifacts successfully written to: {results_dir}")
    print("=" * 70)


def create_baseline_static_router_system(experiment_id: str):
    """Adapter for baseline 2 static router."""
    return create_baseline_static_runner(experiment_id=experiment_id)


if __name__ == "__main__":
    run_held_out_test()
