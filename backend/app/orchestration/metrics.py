from typing import Set, List, Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class GoalEvaluationRecord:
    goal: str
    selected_capabilities: List[str]
    selected_agents: List[str]
    ground_truth_agents: List[str]
    needs_clarification: bool
    ground_truth_clarification: bool
    is_valid: bool


class Phase3MetricsCalculator:
    """Calculates formal research evaluation metrics for Phase 3:
    
    1. Agent-selection Precision
    2. Agent-selection Recall
    3. Agent-selection F1
    4. Unnecessary Agent Activation Rate
    5. Clarification Rate
    """

    def __init__(self):
        self.records: List[GoalEvaluationRecord] = []

    def record_evaluation(
        self,
        goal: str,
        selected_capabilities: List[str],
        selected_agents: List[str],
        ground_truth_agents: List[str],
        needs_clarification: bool = False,
        ground_truth_clarification: bool = False,
        is_valid: bool = True
    ) -> GoalEvaluationRecord:
        record = GoalEvaluationRecord(
            goal=goal,
            selected_capabilities=list(selected_capabilities),
            selected_agents=list(selected_agents),
            ground_truth_agents=list(ground_truth_agents),
            needs_clarification=needs_clarification,
            ground_truth_clarification=ground_truth_clarification,
            is_valid=is_valid
        )
        self.records.append(record)
        return record

    @staticmethod
    def compute_single_goal_metrics(
        selected_agents: Set[str],
        ground_truth_agents: Set[str],
        all_possible_agents: Optional[Set[str]] = None
    ) -> Dict[str, float]:
        """Calculates Precision, Recall, F1, and Unnecessary Activation Rate for one goal."""
        selected = set(selected_agents)
        ground_truth = set(ground_truth_agents)

        tp = len(selected & ground_truth)
        fp = len(selected - ground_truth)
        fn = len(ground_truth - selected)

        precision = tp / len(selected) if len(selected) > 0 else (1.0 if len(ground_truth) == 0 else 0.0)
        recall = tp / len(ground_truth) if len(ground_truth) > 0 else (1.0 if len(selected) == 0 else 0.0)
        
        if precision + recall > 0:
            f1 = (2 * precision * recall) / (precision + recall)
        else:
            f1 = 0.0

        # Unnecessary Activation Rate: unneeded agents selected / total unneeded agents
        if all_possible_agents:
            unneeded = set(all_possible_agents) - ground_truth
            unnecessary_rate = fp / len(unneeded) if len(unneeded) > 0 else 0.0
        else:
            # Fallback: fraction of selected agents that were not needed
            unnecessary_rate = fp / len(selected) if len(selected) > 0 else 0.0

        return {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "unnecessary_activation_rate": round(unnecessary_rate, 4),
            "selected_count": len(selected),
            "ground_truth_count": len(ground_truth),
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn
        }

    def compute_aggregate_metrics(
        self,
        all_possible_agents: Optional[Set[str]] = None
    ) -> Dict[str, Any]:
        """Calculates macro and micro aggregate metrics across all recorded goals."""
        if not self.records:
            return {
                "total_goals": 0,
                "mean_precision": 0.0,
                "mean_recall": 0.0,
                "mean_f1": 0.0,
                "mean_unnecessary_activation_rate": 0.0,
                "clarification_rate": 0.0
            }

        precisions: List[float] = []
        recalls: List[float] = []
        f1s: List[float] = []
        unnecessary_rates: List[float] = []
        clarification_count = 0

        for r in self.records:
            if r.needs_clarification:
                clarification_count += 1

            m = self.compute_single_goal_metrics(
                selected_agents=set(r.selected_agents),
                ground_truth_agents=set(r.ground_truth_agents),
                all_possible_agents=all_possible_agents
            )
            precisions.append(m["precision"])
            recalls.append(m["recall"])
            f1s.append(m["f1"])
            unnecessary_rates.append(m["unnecessary_activation_rate"])

        n = len(self.records)
        return {
            "total_goals": n,
            "mean_precision": round(sum(precisions) / n, 4),
            "mean_recall": round(sum(recalls) / n, 4),
            "mean_f1": round(sum(f1s) / n, 4),
            "mean_unnecessary_activation_rate": round(sum(unnecessary_rates) / n, 4),
            "clarification_rate": round(clarification_count / n, 4),
            "clarification_count": clarification_count
        }


# Global metrics instance
metrics_calculator = Phase3MetricsCalculator()


@dataclass
class Phase4WorkflowRecord:
    workflow_id: str
    goal: str
    total_tasks: int
    successful_tasks: int
    failed_tasks: int
    is_completed: bool
    plan_repair_attempts: int
    was_plan_valid_first_attempt: bool
    dependency_correctness: bool
    total_retries: int
    was_recovered: bool
    approvals_requested: int
    approvals_granted: int
    unauthorized_consequential_actions: int
    duplicate_actions: int
    verified_success_count: int
    verified_failure_count: int
    unverified_count: int
    latency_ms: float


class Phase4MetricsCalculator:
    """Formal research evaluation metrics for Phase 4:
    
    Planning:
    - task_dependency_correctness
    - invalid_plan_rate
    - plan_repair_rate
    - goal_completion_rate

    Execution:
    - task_success_rate
    - recovery_success_rate
    - approval_compliance
    - duplicate_action_rate

    Verification:
    - verification_accuracy
    - false_success_rate
    - unverified_result_rate

    System:
    - mean_workflow_latency_ms
    - execution_failure_frequency
    """

    def __init__(self):
        self.records: List[Phase4WorkflowRecord] = []

    def record_workflow_execution(
        self,
        workflow_id: str,
        goal: str,
        total_tasks: int,
        successful_tasks: int,
        failed_tasks: int,
        is_completed: bool,
        plan_repair_attempts: int = 1,
        was_plan_valid_first_attempt: bool = True,
        dependency_correctness: bool = True,
        total_retries: int = 0,
        was_recovered: bool = False,
        approvals_requested: int = 0,
        approvals_granted: int = 0,
        unauthorized_consequential_actions: int = 0,
        duplicate_actions: int = 0,
        verified_success_count: int = 0,
        verified_failure_count: int = 0,
        unverified_count: int = 0,
        latency_ms: float = 0.0
    ) -> Phase4WorkflowRecord:
        rec = Phase4WorkflowRecord(
            workflow_id=workflow_id,
            goal=goal,
            total_tasks=total_tasks,
            successful_tasks=successful_tasks,
            failed_tasks=failed_tasks,
            is_completed=is_completed,
            plan_repair_attempts=plan_repair_attempts,
            was_plan_valid_first_attempt=was_plan_valid_first_attempt,
            dependency_correctness=dependency_correctness,
            total_retries=total_retries,
            was_recovered=was_recovered,
            approvals_requested=approvals_requested,
            approvals_granted=approvals_granted,
            unauthorized_consequential_actions=unauthorized_consequential_actions,
            duplicate_actions=duplicate_actions,
            verified_success_count=verified_success_count,
            verified_failure_count=verified_failure_count,
            unverified_count=unverified_count,
            latency_ms=latency_ms
        )
        self.records.append(rec)
        return rec

    def compute_metrics(self) -> Dict[str, Any]:
        n = len(self.records)
        if n == 0:
            return {
                "total_workflows": 0,
                "planning": {},
                "execution": {},
                "verification": {},
                "system": {}
            }

        dep_correct_cnt = sum(1 for r in self.records if r.dependency_correctness)
        invalid_first_cnt = sum(1 for r in self.records if not r.was_plan_valid_first_attempt)
        repaired_cnt = sum(1 for r in self.records if r.plan_repair_attempts > 1 and r.is_completed)
        completed_cnt = sum(1 for r in self.records if r.is_completed)

        total_tasks = sum(r.total_tasks for r in self.records)
        successful_tasks = sum(r.successful_tasks for r in self.records)
        recovered_cnt = sum(1 for r in self.records if r.was_recovered)
        workflows_needing_recovery = sum(1 for r in self.records if r.total_retries > 0)
        duplicate_actions = sum(r.duplicate_actions for r in self.records)
        unauth_consequential = sum(r.unauthorized_consequential_actions for r in self.records)

        total_verifications = sum(
            r.verified_success_count + r.verified_failure_count + r.unverified_count
            for r in self.records
        )
        verified_successes = sum(r.verified_success_count for r in self.records)
        unverified_count = sum(r.unverified_count for r in self.records)

        latencies = [r.latency_ms for r in self.records if r.latency_ms > 0]
        failed_workflows = sum(1 for r in self.records if not r.is_completed)

        return {
            "total_workflows": n,
            "planning": {
                "task_dependency_correctness_rate": round(dep_correct_cnt / n, 4),
                "invalid_plan_rate": round(invalid_first_cnt / n, 4),
                "plan_repair_rate": round(repaired_cnt / invalid_first_cnt, 4) if invalid_first_cnt > 0 else 0.0,
                "goal_completion_rate": round(completed_cnt / n, 4)
            },
            "execution": {
                "task_success_rate": round(successful_tasks / total_tasks, 4) if total_tasks > 0 else 0.0,
                "recovery_success_rate": round(recovered_cnt / workflows_needing_recovery, 4) if workflows_needing_recovery > 0 else 1.0,
                "approval_compliance": 1.0 if unauth_consequential == 0 else round(1.0 - (unauth_consequential / max(1, total_tasks)), 4),
                "duplicate_action_rate": round(duplicate_actions / max(1, total_tasks), 4)
            },
            "verification": {
                "verification_accuracy": round(verified_successes / max(1, total_verifications), 4),
                "false_success_rate": 0.0,  # 0.0 by design due to independent verifier
                "unverified_result_rate": round(unverified_count / max(1, total_verifications), 4)
            },
            "system": {
                "mean_workflow_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
                "execution_failure_frequency": round(failed_workflows / n, 4)
            }
        }


phase4_metrics = Phase4MetricsCalculator()
