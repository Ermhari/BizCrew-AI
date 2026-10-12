import re
import os
import json
from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass
from jsonschema import Draft7Validator
from backend.app.registries.registry_engine import registry_engine, CapabilityDefinition
from backend.app.core.logging import get_logger

logger = get_logger("PlanValidator")

TASK_ID_REGEX = re.compile(r"^t[1-9][0-9]*$")
REF_REGEX = re.compile(r"^\$(t[1-9][0-9]*)\.([A-Za-z_][A-Za-z0-9_]*)$")
ANY_REF_REGEX = re.compile(r"\$(t[1-9][0-9]*)\.([A-Za-z_][A-Za-z0-9_]*)")
MALFORMED_REF_REGEX = re.compile(r"\$([A-Za-z0-9_]+)")

FORBIDDEN_FIELDS = {
    "business_id", "workflow_id", "agent", "agent_id", "tool", "tool_id",
    "action_class", "requires_approval", "approved_ref", "permission",
    "permissions", "tenant", "tenant_id", "verification_status", "execution_status"
}


@dataclass
class ValidationResult:
    is_valid: bool
    errors: List[str]
    enriched_tasks: Optional[List[Dict[str, Any]]] = None
    topological_order: Optional[List[str]] = None


class PlanValidator:
    """Enforces the 28 deterministic validation rules (V001–V028).
    
    Validates structural syntax, graph topology, cycle freedom, security boundaries,
    registry consistency, and tenant budgets. Injects authoritative execution metadata.
    """

    def __init__(self):
        # Load root contract schema
        schema_path = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__), "..", "..", "..", "schemas", "plans", "llm_plan_contract.schema.json"
            )
        )
        with open(schema_path, "r", encoding="utf-8") as f:
            self.root_schema = json.load(f)
        self.root_validator = Draft7Validator(self.root_schema)

    def validate_plan(
        self,
        raw_plan: Dict[str, Any],
        tenant_context: Optional[Any] = None,
        allowed_capabilities: Optional[List[str]] = None
    ) -> ValidationResult:
        perms = None
        if tenant_context is not None:
            if hasattr(tenant_context, "get_permissions"):
                perms = tenant_context.get_permissions()
            elif hasattr(tenant_context, "permissions"):
                perms = tenant_context.permissions
        return self.validate(raw_plan, tenant_permissions=perms, allowed_capabilities=allowed_capabilities)

    def validate(
        self,
        raw_plan: Dict[str, Any],
        tenant_permissions: Optional[List[str]] = None,
        allowed_capabilities: Optional[List[str]] = None
    ) -> ValidationResult:
        errors: List[str] = []


        # ----------------------------------------------------------------------
        # V001: Root Schema Validation & V015 Reserved Field Protection
        # ----------------------------------------------------------------------
        tasks = raw_plan.get("tasks", []) if isinstance(raw_plan, dict) else []

        # Check for reserved fields immediately
        if isinstance(raw_plan, dict):
            for field in FORBIDDEN_FIELDS:
                if field in raw_plan:
                    errors.append(f"[V015] Forbidden reserved field '{field}' injected at root level.")

        for idx, t in enumerate(tasks):
            if isinstance(t, dict):
                for field in FORBIDDEN_FIELDS:
                    if field in t:
                        errors.append(f"[V015] Forbidden reserved field '{field}' injected in task '{t.get('task_id', idx)}'.")
                    if "inputs" in t and isinstance(t["inputs"], dict) and field in t["inputs"]:
                        errors.append(f"[V015] Forbidden reserved parameter '{field}' injected in task '{t.get('task_id', idx)}.inputs'.")

        schema_errors = sorted(self.root_validator.iter_errors(raw_plan), key=lambda e: e.path)
        if schema_errors:
            for err in schema_errors:
                errors.append(f"[V001] Schema validation failed at {'/'.join(str(p) for p in err.path)}: {err.message}")
            if not any("[V015]" in e for e in errors):
                return ValidationResult(is_valid=False, errors=errors)

        # ----------------------------------------------------------------------
        # V022: Non-Empty Workflow
        # ----------------------------------------------------------------------
        if len(tasks) < 1:
            errors.append("[V022] Plan contains zero tasks; non-empty workflow required.")
            return ValidationResult(is_valid=False, errors=errors)

        # ----------------------------------------------------------------------
        # V021: Maximum 25 Tasks
        # ----------------------------------------------------------------------
        if len(tasks) > 25:
            errors.append(f"[V021] Plan contains {len(tasks)} tasks; exceeds maximum limit of 25.")

        task_id_set: Set[str] = set()
        task_map: Dict[str, Dict[str, Any]] = {}

        # ----------------------------------------------------------------------
        # Individual Task Checks (V004, V005, V015, V023)
        # ----------------------------------------------------------------------
        for idx, t in enumerate(tasks):
            t_id = t.get("task_id", "")

            # V005: Task ID Format
            if not TASK_ID_REGEX.match(t_id):
                errors.append(f"[V005] Task ID '{t_id}' at index {idx} does not match required format '^t[1-9][0-9]*$'.")

            # V004: Task ID Uniqueness
            if t_id in task_id_set:
                errors.append(f"[V004] Duplicate task_id '{t_id}' found in plan.")
            task_id_set.add(t_id)
            task_map[t_id] = t

            # V015 & V016: Reserved-Field Protection & Tenant Integrity
            for field in FORBIDDEN_FIELDS:
                if field in t:
                    errors.append(f"[V015] Forbidden reserved field '{field}' injected in task '{t_id}'.")
                if "inputs" in t and isinstance(t["inputs"], dict) and field in t["inputs"]:
                    errors.append(f"[V015] Forbidden reserved parameter '{field}' injected in task '{t_id}.inputs'.")

            # V023: Duplicate Dependencies Check
            deps = t.get("depends_on", [])
            if len(deps) != len(set(deps)):
                errors.append(f"[V023] Task '{t_id}' declares duplicate dependency edges in depends_on.")

        # ----------------------------------------------------------------------
        # Capability & Input Validation (V002, V003, V006, V007, V008, V024, V027)
        # ----------------------------------------------------------------------
        enriched_tasks: List[Dict[str, Any]] = []

        # V027: Capability Mismatch against Allowed Capabilities (Section 11)
        if allowed_capabilities is not None:
            for t in tasks:
                t_id = t.get("task_id", "")
                cap_id = t.get("capability", "")
                if cap_id and cap_id not in allowed_capabilities:
                    errors.append(
                        f"[V027] Capability mismatch: Task '{t_id}' uses capability '{cap_id}' "
                        f"which is not in the authorized capability allow-list: {allowed_capabilities}."
                    )

        for t in tasks:
            t_id = t.get("task_id", "")
            cap_id = t.get("capability", "")

            # V002 & V003: Capability Exists & Exact Name
            try:
                cap_def = registry_engine.resolve_capability(cap_id)
            except KeyError:
                errors.append(f"[V002] Unknown capability '{cap_id}' in task '{t_id}'. Must belong to 25 taxonomy.")
                continue

            inputs = t.get("inputs", {})
            declared_inputs = cap_def.input_schema.get("properties", {})
            required_inputs = cap_def.input_schema.get("required", [])

            # V006: Exact Input Names
            for k in inputs.keys():
                if k not in declared_inputs:
                    errors.append(f"[V006] Task '{t_id}' specifies unrecognized input key '{k}' for capability '{cap_id}'.")

            # Check missing required inputs
            for req in required_inputs:
                if req not in inputs:
                    errors.append(f"[V006] Task '{t_id}' missing required input '{req}' for capability '{cap_id}'.")

            # Helper function for recursive reference extraction
            def extract_refs(val: Any) -> List[Tuple[str, str]]:
                found = []
                if isinstance(val, str) and "$" in val:
                    # Find all matches of $tX.field in the string
                    for match in ANY_REF_REGEX.finditer(val):
                        found.append((match.group(1), match.group(2)))
                    if val.strip().startswith("$") and not found:
                        errors.append(f"[V008] Task '{t_id}' input has invalid reference syntax: '{val}'.")
                elif isinstance(val, dict):
                    for sub_v in val.values():
                        found.extend(extract_refs(sub_v))
                elif isinstance(val, list):
                    for item in val:
                        found.extend(extract_refs(item))
                return found

            all_refs = extract_refs(inputs)
            for src_tid, src_field in all_refs:
                # V009: Reference target existence
                if src_tid not in task_map:
                    errors.append(f"[V009] Task '{t_id}' references non-existent task '{src_tid}'.")
                else:
                    # V024: Target output field existence
                    try:
                        src_cap = registry_engine.resolve_capability(task_map[src_tid]["capability"])
                        src_outputs = src_cap.output_schema.get("properties", {})
                        if src_field not in src_outputs:
                            errors.append(f"[V024] Task '{t_id}' references non-existent output field '{src_field}' on capability '{src_cap.capability_id}'.")
                    except Exception:
                        pass
                    
                    # V010 & V014: Reference must be declared dependency
                    if src_tid not in t.get("depends_on", []):
                        errors.append(f"[V014] Task '{t_id}' references ${src_tid}.{src_field} but does not declare '{src_tid}' in depends_on.")

            # ------------------------------------------------------------------
            # V017, V018, V019, V020, V025: Deterministic Code Enrichment
            # ------------------------------------------------------------------
            agent_id = registry_engine.resolve_agent_for_capability(cap_id)
            try:
                active_tools = registry_engine.resolve_active_tools_for_capability(cap_id)
                tool_id = active_tools[0]
            except Exception as e:
                errors.append(f"[V025] Active tool unavailable for capability '{cap_id}': {e}")
                tool_id = "unavailable"

            action_class = registry_engine.get_action_class(cap_id)
            req_approval = registry_engine.requires_approval(cap_id)
            verif_rule = registry_engine.get_verification_rule(cap_id)

            enriched_tasks.append({
                "task_id": t_id,
                "capability_id": cap_id,
                "agent_id": agent_id,
                "tool_id": tool_id,
                "action_class": action_class,
                "requires_approval": req_approval,
                "verification_rule": verif_rule,
                "input_parameters": inputs,
                "depends_on": t.get("depends_on", []),
                "status": "PENDING"
            })

            # V026: Tenant Permission Validation
            if tenant_permissions is not None:
                for scope in cap_def.data_scopes:
                    if scope not in tenant_permissions and "*" not in tenant_permissions:
                        errors.append(f"[V026] Tenant lacks required permission scope '{scope}' for capability '{cap_id}'.")

        # ----------------------------------------------------------------------
        # Graph Topology & Cycle Checks (V009, V011, V012, V013)
        # ----------------------------------------------------------------------
        # V011: No Self-Dependency & V009: Dependency Existence
        for t in tasks:
            t_id = t["task_id"]
            deps = t.get("depends_on", [])
            if t_id in deps:
                errors.append(f"[V011] Task '{t_id}' declares a self-dependency.")
            for d in deps:
                if d not in task_id_set:
                    errors.append(f"[V009] Task '{t_id}' depends on non-existent task '{d}'.")

        # V012: Cycle Detection & V013: DAG Validity via Kahn's Algorithm
        in_degree: Dict[str, int] = {tid: 0 for tid in task_id_set}
        adj_list: Dict[str, List[str]] = {tid: [] for tid in task_id_set}

        for t in tasks:
            t_id = t["task_id"]
            for d in t.get("depends_on", []):
                if d in adj_list:
                    adj_list[d].append(t_id)
                    in_degree[t_id] += 1

        zero_in_degree = [tid for tid, deg in in_degree.items() if deg == 0]

        if not zero_in_degree and task_id_set:
            errors.append("[V013] DAG has no root task nodes with 0 incoming dependencies.")

        topo_order: List[str] = []
        queue = list(zero_in_degree)

        while queue:
            curr = queue.pop(0)
            topo_order.append(curr)
            for neighbor in adj_list[curr]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(topo_order) != len(task_id_set):
            cycle_tasks = [tid for tid, deg in in_degree.items() if deg > 0]
            errors.append(f"[V012] Cycle detected in task dependency graph involving tasks: {cycle_tasks}.")

        # ----------------------------------------------------------------------
        # V028: Workflow Budgets
        # ----------------------------------------------------------------------
        # Check max depth or resource budget
        if len(tasks) > 25:
            errors.append("[V028] Workflow budget exceeded: max task count is 25.")

        # ----------------------------------------------------------------------
        # V029: Causal Dependency Ordering Check
        # ----------------------------------------------------------------------
        from backend.app.validator.dependency_rules import infer_missing_dependency_edges
        missing_causal_edges = infer_missing_dependency_edges(tasks)
        for missing in missing_causal_edges:
            errors.append(
                f"[V029] Missing causal dependency edge: Task '{missing['dependent_task_id']}' "
                f"('{missing['dependent_capability']}') must declare prerequisite task '{missing['prerequisite_task_id']}' "
                f"('{missing['prerequisite_capability']}') in depends_on: {missing['reason']}."
            )

        if errors:
            return ValidationResult(is_valid=False, errors=errors)

        return ValidationResult(
            is_valid=True,
            errors=[],
            enriched_tasks=enriched_tasks,
            topological_order=topo_order
        )


plan_validator = PlanValidator()
