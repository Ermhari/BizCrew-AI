"""
backend/app/evaluation/metrics.py
Phase 5C.5: Metric Engine for Phase 5C Benchmark & Baseline Evaluation

Computes standardized research benchmark metrics:
- Component metrics: Decision accuracy, Capability P/R/F1, Agent accuracy, Workflow correctness/score,
  Approval accuracy, Clarification accuracy, Recovery success, Verification success.
- Locked End-to-End Success Rate: Goal-level majority aggregation across 3 stochastic runs.
- Pass^3 Consistency: 1 if all 3 runs succeed, 0 otherwise.
- Explicit N/A handling (never converts N/A to zero).
- Failure / Error taxonomy breakdown across categories 1 through 10.
"""

from collections import Counter
from dataclasses import dataclass, field
import statistics
from typing import Any, Dict, List, Optional, Set

from backend.app.evaluation.comparator import GoalEvaluationResult
from backend.app.evaluation.schemas import RuntimeResult


@dataclass(frozen=True)
class GoalAggregatedMetrics:
    """Aggregates 3 stochastic evaluation runs for a single benchmark goal."""
    goal_id: str
    split: str
    category: str
    runs_count: int
    runs_e2e_successes: List[bool]
    majority_e2e_success: bool  # >= 2 runs successful
    pass_3_consistency: bool    # All 3 runs successful
    mean_decision_correct: float
    mean_capability_precision: float
    mean_capability_recall: float
    mean_capability_f1: float
    mean_agent_accuracy: float
    mean_workflow_correct: float
    mean_workflow_score: float
    mean_latency_ms: float
    mean_approval_correct: Optional[float] = None
    mean_clarification_correct: Optional[float] = None
    mean_recovery_success: Optional[float] = None
    mean_system_verification_success: Optional[float] = None
    mean_independent_outcome_verification: Optional[float] = None
    mean_verification_success: Optional[float] = None
    primary_failure_category: Optional[str] = None
    failure_details: Optional[str] = None


@dataclass(frozen=True)
class BenchmarkSummaryMetrics:
    """Consolidated research benchmark summary across goals for a system and split."""
    experiment_id: str
    system_name: str
    split: str  # 'dev', 'test', 'overall'
    total_goals: int
    decision_accuracy: float
    capability_precision: float
    capability_recall: float
    capability_f1: float
    agent_selection_accuracy: float
    workflow_correctness_rate: float
    mean_workflow_score: float
    approval_accuracy: Optional[float]
    clarification_accuracy: Optional[float]
    recovery_success_rate: Optional[float]
    system_verification_success_rate: Optional[float] = None
    independent_outcome_verification_rate: Optional[float] = None
    verification_success_rate: Optional[float] = None  # Backward-compatible alias
    end_to_end_success_rate: float = 0.0  # Primary metric: Goal-level majority
    pass_3_consistency_rate: float = 0.0
    mean_latency_ms: float = 0.0
    median_latency_ms: float = 0.0
    failure_rate: float = 0.0
    na_counts: Dict[str, int] = field(default_factory=dict)
    applicable_goal_counts: Dict[str, int] = field(default_factory=dict)
    category_breakdown: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    error_taxonomy_breakdown: Dict[str, int] = field(default_factory=dict)



class MetricEngine:
    """
    Independent research evaluation metric computation engine.
    Handles run aggregation, statistical summaries, category slicing, and error taxonomy.
    """

    ERROR_TAXONOMY_CATEGORIES = [
        "1. Goal Understanding",
        "2. Capability Selection",
        "3. Agent Selection",
        "4. Workflow Planning",
        "5. Approval / Policy",
        "6. Tool Execution",
        "7. Failure Recovery",
        "8. Verification",
        "9. Data Availability",
        "10. Other",
    ]

    @classmethod
    def aggregate_goal_runs(
        cls,
        goal_id: str,
        split: str,
        category: str,
        eval_results: List[GoalEvaluationResult],
        run_traces: Optional[List[RuntimeResult]] = None,
    ) -> GoalAggregatedMetrics:
        """
        Aggregates multiple runs (typically 3) for a single goal.
        Determines majority end-to-end success and pass^3 consistency.
        """
        if not eval_results:
            raise ValueError(f"No evaluation results provided for goal '{goal_id}'")

        n_runs = len(eval_results)
        e2e_list = [r.end_to_end_success for r in eval_results]
        success_count = sum(1 for s in e2e_list if s)

        majority_success = (success_count >= (n_runs / 2.0))
        pass_3 = (success_count == n_runs and n_runs >= 3)

        mean_decision = statistics.mean(1.0 if r.decision_correct else 0.0 for r in eval_results)
        mean_cap_p = statistics.mean(r.capability_precision for r in eval_results)
        mean_cap_r = statistics.mean(r.capability_recall for r in eval_results)
        mean_cap_f1 = statistics.mean(r.capability_f1 for r in eval_results)
        mean_agent = statistics.mean(r.agent_accuracy for r in eval_results)
        mean_wf_corr = statistics.mean(1.0 if r.workflow_correct else 0.0 for r in eval_results)
        mean_wf_score = statistics.mean(r.workflow_score for r in eval_results)

        app_vals = [1.0 if r.approval_correct else 0.0 for r in eval_results if r.approval_correct is not None]
        mean_app = statistics.mean(app_vals) if app_vals else None

        clar_vals = [1.0 if r.clarification_correct else 0.0 for r in eval_results if r.clarification_correct is not None]
        mean_clar = statistics.mean(clar_vals) if clar_vals else None

        rec_vals = [1.0 if r.recovery_success else 0.0 for r in eval_results if r.recovery_success is not None]
        mean_rec = statistics.mean(rec_vals) if rec_vals else None

        # System-internal verification (measures presence/success of internal verification)
        sys_ver_vals = [
            1.0 if getattr(r, "system_verification_success", None) else 0.0
            for r in eval_results
            if getattr(r, "system_verification_success", None) is not None
        ]
        mean_sys_ver = statistics.mean(sys_ver_vals) if sys_ver_vals else None

        # Independent outcome verification (measures observable sandbox state correctness)
        out_ver_vals = [
            1.0 if getattr(r, "independent_outcome_verification", None) else 0.0
            for r in eval_results
            if getattr(r, "independent_outcome_verification", None) is not None
        ]
        mean_out_ver = statistics.mean(out_ver_vals) if out_ver_vals else None

        ver_vals = [1.0 if r.verification_success else 0.0 for r in eval_results if r.verification_success is not None]
        mean_ver = statistics.mean(ver_vals) if ver_vals else mean_sys_ver

        latencies = [t.latency_ms for t in (run_traces or []) if t.latency_ms is not None]
        mean_lat = statistics.mean(latencies) if latencies else 0.0

        # Assign goal-level failure category from the failed runs if majority failed
        prim_failure: Optional[str] = None
        failure_details: Optional[str] = None
        if not majority_success:
            failed_runs = [r for r in eval_results if not r.end_to_end_success]
            categories = [r.primary_failure_category for r in failed_runs if r.primary_failure_category]
            if categories:
                # Mode of failure categories
                prim_failure = Counter(categories).most_common(1)[0][0]
            for r in failed_runs:
                if r.failure_details:
                    failure_details = r.failure_details
                    break

        return GoalAggregatedMetrics(
            goal_id=goal_id,
            split=split,
            category=category,
            runs_count=n_runs,
            runs_e2e_successes=e2e_list,
            majority_e2e_success=majority_success,
            pass_3_consistency=pass_3,
            mean_decision_correct=mean_decision,
            mean_capability_precision=mean_cap_p,
            mean_capability_recall=mean_cap_r,
            mean_capability_f1=mean_cap_f1,
            mean_agent_accuracy=mean_agent,
            mean_workflow_correct=mean_wf_corr,
            mean_workflow_score=mean_wf_score,
            mean_approval_correct=mean_app,
            mean_clarification_correct=mean_clar,
            mean_recovery_success=mean_rec,
            mean_system_verification_success=mean_sys_ver,
            mean_independent_outcome_verification=mean_out_ver,
            mean_verification_success=mean_ver,
            mean_latency_ms=mean_lat,
            primary_failure_category=prim_failure,
            failure_details=failure_details,
        )

    @classmethod
    def compute_benchmark_summary(
        cls,
        experiment_id: str,
        system_name: str,
        goal_metrics: List[GoalAggregatedMetrics],
        split_filter: Optional[str] = None,
    ) -> BenchmarkSummaryMetrics:
        """
        Computes aggregate summary metrics across goals for a specified split (or overall).
        """
        filtered = [
            g for g in goal_metrics
            if split_filter is None or g.split.lower() == split_filter.lower()
        ]

        total = len(filtered)
        if total == 0:
            return BenchmarkSummaryMetrics(
                experiment_id=experiment_id,
                system_name=system_name,
                split=split_filter or "overall",
                total_goals=0,
                decision_accuracy=0.0,
                capability_precision=0.0,
                capability_recall=0.0,
                capability_f1=0.0,
                agent_selection_accuracy=0.0,
                workflow_correctness_rate=0.0,
                mean_workflow_score=0.0,
                approval_accuracy=None,
                clarification_accuracy=None,
                recovery_success_rate=None,
                system_verification_success_rate=None,
                independent_outcome_verification_rate=None,
                verification_success_rate=None,
                end_to_end_success_rate=0.0,
                pass_3_consistency_rate=0.0,
                mean_latency_ms=0.0,
                median_latency_ms=0.0,
                failure_rate=0.0,
                na_counts={"approval_na": 0, "clarification_na": 0, "recovery_na": 0, "verification_na": 0},
                applicable_goal_counts={
                    "decision_applicable": 0,
                    "capability_applicable": 0,
                    "agent_applicable": 0,
                    "workflow_applicable": 0,
                    "approval_applicable": 0,
                    "clarification_applicable": 0,
                    "recovery_applicable": 0,
                    "system_verification_applicable": 0,
                    "independent_outcome_verification_applicable": 0,
                    "verification_applicable": 0,
                    "end_to_end_applicable": 0,
                },
            )

        e2e_success_count = sum(1 for g in filtered if g.majority_e2e_success)
        pass_3_count = sum(1 for g in filtered if g.pass_3_consistency)

        e2e_rate = e2e_success_count / total
        pass_3_rate = pass_3_count / total
        failure_rate = 1.0 - e2e_rate

        decision_acc = statistics.mean(g.mean_decision_correct for g in filtered)
        cap_p = statistics.mean(g.mean_capability_precision for g in filtered)
        cap_r = statistics.mean(g.mean_capability_recall for g in filtered)
        cap_f1 = statistics.mean(g.mean_capability_f1 for g in filtered)
        agent_acc = statistics.mean(g.mean_agent_accuracy for g in filtered)
        wf_corr = statistics.mean(g.mean_workflow_correct for g in filtered)
        wf_score = statistics.mean(g.mean_workflow_score for g in filtered)

        # Explicit N/A handling: Exclude N/A from metric denominators (only applicable goals counted)
        app_goals = [g.mean_approval_correct for g in filtered if g.mean_approval_correct is not None]
        app_acc = statistics.mean(app_goals) if app_goals else None

        clar_goals = [g.mean_clarification_correct for g in filtered if g.mean_clarification_correct is not None]
        clar_acc = statistics.mean(clar_goals) if clar_goals else None

        rec_goals = [g.mean_recovery_success for g in filtered if g.mean_recovery_success is not None]
        rec_acc = statistics.mean(rec_goals) if rec_goals else None

        sys_ver_goals = [g.mean_system_verification_success for g in filtered if g.mean_system_verification_success is not None]
        sys_ver_acc = statistics.mean(sys_ver_goals) if sys_ver_goals else None

        out_ver_goals = [g.mean_independent_outcome_verification for g in filtered if g.mean_independent_outcome_verification is not None]
        out_ver_acc = statistics.mean(out_ver_goals) if out_ver_goals else None

        ver_goals = [g.mean_verification_success for g in filtered if g.mean_verification_success is not None]
        ver_acc = statistics.mean(ver_goals) if ver_goals else sys_ver_acc

        latencies = [g.mean_latency_ms for g in filtered]
        mean_lat = statistics.mean(latencies) if latencies else 0.0
        med_lat = statistics.median(latencies) if latencies else 0.0

        # Category breakdown
        cat_map: Dict[str, List[GoalAggregatedMetrics]] = {}
        for g in filtered:
            cat_map.setdefault(g.category, []).append(g)

        category_breakdown: Dict[str, Dict[str, Any]] = {}
        for cat, items in sorted(cat_map.items()):
            n_cat = len(items)
            cat_success = sum(1 for i in items if i.majority_e2e_success)
            category_breakdown[cat] = {
                "total_goals": n_cat,
                "successful_goals": cat_success,
                "end_to_end_success_rate": cat_success / n_cat if n_cat > 0 else 0.0,
                "mean_workflow_score": statistics.mean(i.mean_workflow_score for i in items),
                "mean_capability_f1": statistics.mean(i.mean_capability_f1 for i in items),
            }

        # Error taxonomy breakdown
        error_counts = Counter(
            g.primary_failure_category for g in filtered
            if not g.majority_e2e_success and g.primary_failure_category
        )
        taxonomy_breakdown = {cat: error_counts.get(cat, 0) for cat in cls.ERROR_TAXONOMY_CATEGORIES}

        # N/A tracking (count of goals where metric is N/A)
        na_counts = {
            "approval_na": sum(1 for g in filtered if g.mean_approval_correct is None),
            "clarification_na": sum(1 for g in filtered if g.mean_clarification_correct is None),
            "recovery_na": sum(1 for g in filtered if g.mean_recovery_success is None),
            "system_verification_na": sum(1 for g in filtered if g.mean_system_verification_success is None),
            "independent_outcome_verification_na": sum(1 for g in filtered if g.mean_independent_outcome_verification is None),
            "verification_na": sum(1 for g in filtered if (g.mean_system_verification_success is None and g.mean_verification_success is None)),
        }

        # Applicable goal denominators (number of goals evaluated for each metric)
        applicable_ver_count = len(sys_ver_goals) if sys_ver_goals else len(ver_goals)
        applicable_goal_counts = {
            "decision_applicable": total,
            "capability_applicable": total,
            "agent_applicable": total,
            "workflow_applicable": total,
            "approval_applicable": len(app_goals),
            "clarification_applicable": len(clar_goals),
            "recovery_applicable": len(rec_goals),
            "system_verification_applicable": len(sys_ver_goals),
            "independent_outcome_verification_applicable": len(out_ver_goals),
            "verification_applicable": applicable_ver_count,
            "end_to_end_applicable": total,
        }

        return BenchmarkSummaryMetrics(
            experiment_id=experiment_id,
            system_name=system_name,
            split=split_filter or "overall",
            total_goals=total,
            decision_accuracy=decision_acc,
            capability_precision=cap_p,
            capability_recall=cap_r,
            capability_f1=cap_f1,
            agent_selection_accuracy=agent_acc,
            workflow_correctness_rate=wf_corr,
            mean_workflow_score=wf_score,
            approval_accuracy=app_acc,
            clarification_accuracy=clar_acc,
            recovery_success_rate=rec_acc,
            system_verification_success_rate=sys_ver_acc,
            independent_outcome_verification_rate=out_ver_acc,
            verification_success_rate=ver_acc,
            end_to_end_success_rate=e2e_rate,
            pass_3_consistency_rate=pass_3_rate,
            mean_latency_ms=mean_lat,
            median_latency_ms=med_lat,
            failure_rate=failure_rate,
            na_counts=na_counts,
            applicable_goal_counts=applicable_goal_counts,
            category_breakdown=category_breakdown,
            error_taxonomy_breakdown=taxonomy_breakdown,
        )

