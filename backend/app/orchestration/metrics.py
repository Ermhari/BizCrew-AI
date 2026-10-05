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
