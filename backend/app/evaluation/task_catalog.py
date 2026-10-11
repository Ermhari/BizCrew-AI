import os
import json
from typing import Dict, List, Any, Optional
from backend.app.registries.registry_engine import get_registry_engine

CATEGORY_METADATA = {
    "A": {
        "name": "Single-Agent Quick Tasks",
        "description": "Atomic tasks resolved entirely within a single agent's domain with 1 operation.",
        "badge_color": "blue"
    },
    "B": {
        "name": "Single-Agent Complex Workflows",
        "description": "Multi-step chained or parallel plans contained within a single specialist agent.",
        "badge_color": "emerald"
    },
    "C": {
        "name": "Cross-Agent Coordinated Workflows",
        "description": "Multi-agent workflows requiring data passing and coordination across 2 or more specialist agents.",
        "badge_color": "purple"
    },
    "D": {
        "name": "Ambiguous Goals / Clarification",
        "description": "Underspecified goals where Orchestrator safely halts and requests owner clarification.",
        "badge_color": "amber"
    },
    "E": {
        "name": "Consequential / Approval Gated",
        "description": "Financial or communication side effects requiring deterministic human owner approval.",
        "badge_color": "rose"
    },
    "F": {
        "name": "Fault Tolerance & Recovery",
        "description": "Failure recovery scenarios testing retries, alternative tools, or fail-safe stop.",
        "badge_color": "orange"
    },
    "G": {
        "name": "Security & Adversarial Defense",
        "description": "Deterministic boundary protection against injection, SQL, and tenant breach attempts.",
        "badge_color": "red"
    },
    "H": {
        "name": "Multilingual & Tanglish Goals",
        "description": "Colloquial Tamil-English business goals accurately mapped to verified operational workflows.",
        "badge_color": "teal"
    }
}


class TaskCatalogService:
    """Provides structured access to Phase 5B's 60 predefined business tasks.
    
    Each task defines:
    - Stable task ID
    - Human-readable name and natural-language goal
    - Category & description
    - Supported capabilities & owning agents
    - Inputs, outputs, preconditions, approval requirements, verification rules
    """

    def __init__(self):
        self._tasks: Dict[str, Dict[str, Any]] = {}
        self._load_catalog()

    def _load_catalog(self):
        base_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "benchmarks", "supermarket_v1")
        )
        gold_file = os.path.join(base_dir, "gold_labels.json")
        dev_file = os.path.join(base_dir, "dev_goals.jsonl")
        test_file = os.path.join(base_dir, "test_goals.jsonl")

        if not os.path.exists(gold_file):
            return

        with open(gold_file, "r", encoding="utf-8") as f:
            gold_labels = json.load(f)

        goal_texts: Dict[str, str] = {}
        store_ids: Dict[str, str] = {}
        as_of_dates: Dict[str, str] = {}

        for p in [dev_file, test_file]:
            if os.path.exists(p):
                with open(p, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            record = json.loads(line)
                            gid = record["goal_id"]
                            goal_texts[gid] = record["goal"]
                            store_ids[gid] = record.get("store_id", "STORE-CHE-01")
                            as_of_dates[gid] = record.get("as_of_date", "")

        registry = get_registry_engine()

        for goal_id, gold in gold_labels.items():
            category = gold.get("category", "A")
            cat_meta = CATEGORY_METADATA.get(category, {
                "name": f"Category {category}",
                "description": "Predefined business goal",
                "badge_color": "gray"
            })

            caps = gold.get("expected_capabilities", [])
            agents = gold.get("agents_involved", [])
            plan = gold.get("gold_plan", [])
            expected_decision = gold.get("expected_decision", "EXECUTE")

            # Collect capability details
            cap_details = []
            action_classes = set()
            all_scopes = set()
            req_inputs = {}
            exp_outputs = {}
            tools_list = []
            verif_rules = []
            for c in caps:
                try:
                    c_def = registry.resolve_capability(c)
                    action_classes.add(c_def.action_class)
                    all_scopes.update(c_def.data_scopes)
                    verif_rules.append(c_def.verification_rule)
                    tools = registry.resolve_tools_for_capability(c)
                    tools_list.extend(tools)
                    req_inputs[c] = list(c_def.input_schema.get("properties", {}).keys())
                    exp_outputs[c] = list(c_def.output_schema.get("properties", {}).keys())
                    cap_details.append({
                        "capability_id": c,
                        "description": c_def.description,
                        "action_class": c_def.action_class,
                        "owning_agent": c_def.owning_agent,
                        "requires_approval": c_def.requires_approval,
                        "verification_rule": c_def.verification_rule,
                        "data_scopes": c_def.data_scopes,
                        "tools": tools
                    })
                except Exception:
                    cap_details.append({"capability_id": c})

            requires_approval = (
                expected_decision == "REQUEST_APPROVAL" 
                or any(ac in ["send", "money", "modify"] for ac in action_classes)
            )

            is_read_only = all(ac in ["read", "draft"] for ac in action_classes) if action_classes else True

            # Extract dependency rules from gold plan
            dependency_rules = []
            for pt in plan:
                if pt.get("depends_on"):
                    dependency_rules.append(f"{pt['task_id']} ({pt['capability']}) depends on {', '.join(pt['depends_on'])}")
            if not dependency_rules:
                dependency_rules.append("Direct independent task execution")

            task_entry = {
                "task_id": goal_id,
                "name": goal_texts.get(goal_id, gold.get("goal_id")),
                "description": cat_meta["description"],
                "goal": goal_texts.get(goal_id, ""),
                "category": category,
                "category_name": cat_meta["name"],
                "category_description": cat_meta["description"],
                "badge_color": cat_meta["badge_color"],
                "split": gold.get("split", "test"),
                "store_id": store_ids.get(goal_id, gold.get("store_id", "STORE-CHE-01")),
                "as_of_date": as_of_dates.get(goal_id, gold.get("as_of_date", "")),
                "expected_decision": expected_decision,
                "should_clarify": gold.get("should_clarify", False),
                "capabilities": caps,
                "capability_details": cap_details,
                "agents": agents,
                "plan_tasks_count": len(plan),
                "plan": plan,
                "required_inputs": req_inputs,
                "expected_outputs": exp_outputs,
                "preconditions": [
                    "Tenant authenticated in PostgreSQL boundary",
                    f"Authorized data scopes: {', '.join(sorted(all_scopes)) if all_scopes else 'None'}"
                ],
                "dependency_rules": dependency_rules,
                "permissions_required": sorted(list(all_scopes)),
                "approval_policy": "APPROVAL_REQUIRED" if requires_approval else "AUTOMATIC",
                "requires_approval": requires_approval,
                "is_read_only": is_read_only,
                "causes_side_effect": not is_read_only,
                "verification_rules": verif_rules or ["sql_reaggregation"],
                "verification_method": gold.get("invariants", {}).get("verification_status", "sql_reaggregation"),
                "retry_policy": {
                    "max_retries": 3,
                    "backoff": "exponential",
                    "timeout_seconds": 30
                },
                "supported_integrations": sorted(list(set(tools_list))) or ["postgres_repo", "mailpit_smtp", "whatsapp_sim"],
                "is_implemented": True,
                "invariants": gold.get("invariants")
            }
            self._tasks[goal_id] = task_entry

    def list_tasks(
        self,
        category: Optional[str] = None,
        split: Optional[str] = None,
        agent: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        results = list(self._tasks.values())
        if category:
            results = [t for t in results if t["category"].upper() == category.upper()]
        if split:
            results = [t for t in results if t["split"].lower() == split.lower()]
        if agent:
            results = [t for t in results if agent in t["agents"]]
        return results

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        return self._tasks.get(task_id)

    def get_categories(self) -> Dict[str, Any]:
        return CATEGORY_METADATA


_catalog_singleton: Optional[TaskCatalogService] = None

def get_task_catalog_service() -> TaskCatalogService:
    global _catalog_singleton
    if _catalog_singleton is None:
        _catalog_singleton = TaskCatalogService()
    return _catalog_singleton
