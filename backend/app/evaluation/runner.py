"""
backend/app/evaluation/runner.py
Phase 5C.6: Reproducible Benchmark Evaluation Runner & Controlled Sandbox Harness

Coordinates air-gapped benchmark execution across Dev and Test splits.
Enforces:
- 3 stochastic runs per goal.
- Zero leakage of gold labels to the system under evaluation.
- Controlled evaluation sandbox (zero real-world side effects).
- Persistent experiment trace recording and manifest hashing.
"""

from datetime import datetime, timezone
import hashlib
import json
import os
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from backend.app.evaluation.comparator import FrozenGoldComparator, GoalEvaluationResult
from backend.app.evaluation.equivalence import FROZEN_EQUIVALENCE_RULES_SHA256
from backend.app.evaluation.metrics import BenchmarkSummaryMetrics, GoalAggregatedMetrics, MetricEngine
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


class ReproducibleEvaluationRunner:
    """
    Evaluation harness executing frozen benchmark goals against a target system.
    Supports BizCrew runtime or controlled baseline adapters.
    """

    def __init__(
        self,
        experiment_id: str,
        gold_labels_path: str,
        equivalence_rules_path: str,
        output_dir: Optional[str] = None,
        expected_equivalence_hash: Optional[str] = None,
    ):
        self.experiment_id = experiment_id
        self.comparator = FrozenGoldComparator(
            gold_labels_path=gold_labels_path,
            equivalence_rules_path=equivalence_rules_path,
            expected_equivalence_hash=expected_equivalence_hash or FROZEN_EQUIVALENCE_RULES_SHA256,
        )
        self.output_dir = output_dir or os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "..", "results", "phase5c", experiment_id)
        )
        os.makedirs(self.output_dir, exist_ok=True)

    def load_benchmark_goals(self, goals_path: str) -> List[Dict[str, Any]]:
        """Loads goals from dev_goals.jsonl or test_goals.jsonl."""
        goals: List[Dict[str, Any]] = []
        with open(goals_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    goals.append(json.loads(line))
        return goals

    @staticmethod
    def extract_airgapped_input(raw_goal: Dict[str, Any]) -> Dict[str, Any]:
        """
        AIR-GAP BOUNDARY: Extracts ONLY allowed operational runtime inputs.
        Never passes expected_decision, expected_capabilities, categories, etc.
        """
        return {
            "goal_id": raw_goal["goal_id"],
            "goal": raw_goal["goal"],
            "business_id": raw_goal.get("business_id", "BIZ-SUPERMARKET-TN"),
            "store_id": raw_goal.get("store_id", "STORE-CHE-01"),
            "as_of_date": raw_goal.get("as_of_date", "2024-06-01"),
        }

    def execute_goal_runs(
        self,
        raw_goal: Dict[str, Any],
        system_fn: Callable[[Dict[str, Any], int], RuntimeResult],
        n_runs: int = 3,
    ) -> Tuple[List[RuntimeResult], List[GoalEvaluationResult]]:
        """
        Executes reproducible multi-run dispatch with stochastic model outputs (typically 3 runs per goal) against system_fn.
        Evaluates each trace with FrozenGoldComparator.
        """
        airgapped_input = self.extract_airgapped_input(raw_goal)
        traces: List[RuntimeResult] = []
        eval_results: List[GoalEvaluationResult] = []

        for run_idx in range(1, n_runs + 1):
            t_start = time.perf_counter()
            # Invoke system under evaluation
            trace = system_fn(airgapped_input, run_idx)
            latency_ms = (time.perf_counter() - t_start) * 1000.0

            # Ensure latency and experiment context are recorded
            if trace.latency_ms == 0.0:
                trace = trace.model_copy(update={"latency_ms": latency_ms})

            # Evaluate against frozen gold contract
            eval_res = self.comparator.evaluate_goal(trace)

            traces.append(trace)
            eval_results.append(eval_res)

        return traces, eval_results

    def run_benchmark(
        self,
        goals_path: str,
        system_name: str,
        system_fn: Callable[[Dict[str, Any], int], RuntimeResult],
        split: str = "dev",
        n_runs: int = 3,
    ) -> Tuple[List[GoalAggregatedMetrics], BenchmarkSummaryMetrics]:
        """
        Runs complete benchmark evaluation over a split (e.g. 22 Dev goals).
        Aggregates runs and writes persistent research artifacts.
        """
        raw_goals = self.load_benchmark_goals(goals_path)
        all_traces: List[RuntimeResult] = []
        all_eval_results: List[GoalEvaluationResult] = []
        goal_aggregates: List[GoalAggregatedMetrics] = []

        traces_file = os.path.join(self.output_dir, f"{system_name}_{split}_traces.jsonl")
        eval_file = os.path.join(self.output_dir, f"{system_name}_{split}_eval_results.jsonl")

        with open(traces_file, "w", encoding="utf-8") as f_traces, open(eval_file, "w", encoding="utf-8") as f_eval:
            for g in raw_goals:
                goal_id = g["goal_id"]
                gold_entry = self.comparator.validate_gold_entry(goal_id)
                category = gold_entry.get("category", "A")

                traces, eval_results = self.execute_goal_runs(g, system_fn, n_runs=n_runs)

                for t, e in zip(traces, eval_results):
                    f_traces.write(t.model_dump_json() + "\n")
                    f_eval.write(json.dumps(e.__dict__) + "\n")
                    all_traces.append(t)
                    all_eval_results.append(e)

                # Aggregate 3 runs for this goal
                goal_agg = MetricEngine.aggregate_goal_runs(
                    goal_id=goal_id,
                    split=split,
                    category=category,
                    eval_results=eval_results,
                    run_traces=traces,
                )
                goal_aggregates.append(goal_agg)

        # Compute summary metrics
        summary = MetricEngine.compute_benchmark_summary(
            experiment_id=self.experiment_id,
            system_name=system_name,
            goal_metrics=goal_aggregates,
            split_filter=split,
        )

        # Write summary JSON
        summary_file = os.path.join(self.output_dir, f"{system_name}_{split}_summary.json")
        with open(summary_file, "w", encoding="utf-8") as f_sum:
            json.dump(summary.__dict__, f_sum, indent=2)

        # Write manifest
        manifest_file = os.path.join(self.output_dir, f"{system_name}_{split}_manifest.json")
        manifest_data = {
            "experiment_id": self.experiment_id,
            "system_name": system_name,
            "split": split,
            "goals_count": len(raw_goals),
            "runs_per_goal": n_runs,
            "total_runs": len(all_traces),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "traces_file": os.path.basename(traces_file),
            "eval_file": os.path.basename(eval_file),
            "summary_file": os.path.basename(summary_file),
            "end_to_end_success_rate": summary.end_to_end_success_rate,
            "pass_3_consistency_rate": summary.pass_3_consistency_rate,
        }
        with open(manifest_file, "w", encoding="utf-8") as f_man:
            json.dump(manifest_data, f_man, indent=2)

        return goal_aggregates, summary
