import uuid
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.core.tenant import TenantContext
from backend.app.planner.glm_client import GLMClient
from backend.app.planner.capability_selector import CapabilitySelector
from backend.app.validator.plan_validator import PlanValidator
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.orchestration.workflow_engine import WorkflowEngine
from backend.app.orchestration.langgraph_workflow import DynamicWorkflowGraphBuilder
from backend.app.orchestration.runtime import get_workflow_runtime
from backend.app.orchestration.plan_repair import PlanRepairService
from backend.app.registries.registry_engine import registry_engine, NoActiveToolError
from backend.app.audit.audit_service import AuditService
from backend.app.core.logging import get_logger

logger = get_logger("Orchestrator")


class Orchestrator:
    def __init__(
        self,
        glm_client: Optional[GLMClient] = None,
        capability_selector: Optional[CapabilitySelector] = None
    ):
        self.glm_client = glm_client or GLMClient()
        self.capability_selector = capability_selector or CapabilitySelector()
        self.validator = PlanValidator()
        self.engine = WorkflowEngine()
        self.plan_repair = PlanRepairService(self.glm_client, self.validator)
        self.langgraph_builder = DynamicWorkflowGraphBuilder()

    def submit_goal(
        self,
        goal: str,
        tenant_context: TenantContext,
        db: Session,
        use_langgraph: Optional[bool] = None,
        runtime: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Receives natural language goal from operator session.
        Executes Phase 4 Decision & LangGraph Execution Pipeline:
          Goal Understanding
          → Capability Selection
          → Dynamic Agent Selection
          → Authorized Tool Selection & Permission Verification
          → Dynamic Task DAG Planning & Bounded Repair (<= 2 attempts)
          → Plan Validation (with capability allow-list enforcement)
          → Dynamic LangGraph Workflow Construction & Execution
        """
        wf_repo = WorkflowRepository(db, tenant_context)

        # 1. Create Workflow in DB
        workflow = wf_repo.create_workflow(
            natural_language_goal=goal,
            registry_version="1.0.0",
            model_version=self.glm_client.model
        )
        wf_id = workflow.workflow_id

        AuditService.log_event(
            workflow_id=wf_id,
            event_type="WORKFLOW_CREATED",
            actor="operator",
            payload={"goal": goal},
            tenant_context=tenant_context,
            db=db,
            step=1
        )

        # 2. Goal Understanding & Capability Selection
        wf_repo.update_workflow_status(wf_id, "PLANNING")
        selection_result = self.capability_selector.select_capabilities(goal)

        AuditService.log_event(
            workflow_id=wf_id,
            event_type="CAPABILITY_SELECTION",
            actor="capability_selector",
            payload={
                "goal": goal,
                "capabilities": selection_result.capabilities,
                "needs_clarification": selection_result.needs_clarification,
                "clarification_question": selection_result.clarification_question,
                "is_valid": selection_result.is_valid,
                "errors": selection_result.errors
            },
            tenant_context=tenant_context,
            db=db,
            step=2,
            prompt_hash=selection_result.prompt_hash,
            response_hash=selection_result.response_hash
        )

        # Ambiguous / clarification needed
        if selection_result.needs_clarification or selection_result.decision == "CLARIFY":
            wf_repo.update_workflow_status(wf_id, "NEEDS_CLARIFICATION")
            return {
                "workflow_id": str(wf_id),
                "status": "NEEDS_CLARIFICATION",
                "clarification_question": selection_result.clarification_question,
                "capabilities": []
            }

        # Security policy violations (DENY / BLOCK)
        if selection_result.decision in ("DENY", "BLOCK"):
            term_status = "DENIED" if selection_result.decision == "DENY" else "BLOCKED"
            wf_repo.update_workflow_status(wf_id, term_status)
            AuditService.log_event(
                workflow_id=wf_id,
                event_type="POLICY_VIOLATION_BLOCKED",
                actor="safety_gate",
                payload={
                    "decision": selection_result.decision,
                    "reason": selection_result.safety_reason
                },
                tenant_context=tenant_context,
                db=db,
                step=2
            )
            return {
                "workflow_id": str(wf_id),
                "status": term_status,
                "decision": selection_result.decision,
                "reason": selection_result.safety_reason,
                "capabilities": []
            }

        # Out-of-scope / Unsupported domain
        if selection_result.decision in ("OUT_OF_SCOPE", "UNSUPPORTED"):
            wf_repo.update_workflow_status(wf_id, "UNSUPPORTED")
            return {
                "workflow_id": str(wf_id),
                "status": "UNSUPPORTED",
                "decision": selection_result.decision,
                "reason": selection_result.safety_reason or "Requested goal falls outside authorized supermarket retail capability taxonomy.",
                "capabilities": []
            }

        # Malformed or rejected capability selection
        if not selection_result.is_valid or not selection_result.capabilities:
            wf_repo.update_workflow_status(wf_id, "UNSUPPORTED")
            return {
                "workflow_id": str(wf_id),
                "status": "UNSUPPORTED",
                "errors": selection_result.errors or ["No capabilities selected."]
            }

        # 3. Dynamic Agent Selection (Deterministic Control Plane)
        selected_capabilities = selection_result.capabilities
        try:
            selected_agents = registry_engine.resolve_agents_for_capabilities(selected_capabilities)
        except KeyError as e:
            wf_repo.update_workflow_status(wf_id, "FAILED")
            return {
                "workflow_id": str(wf_id),
                "status": "FAILED",
                "errors": [str(e)]
            }

        # 4. Dynamic Tool Selection & Tenant Permission Enforcement (Deterministic Control Plane)
        for cap_id in selected_capabilities:
            cap_def = registry_engine.resolve_capability(cap_id)
            missing_scopes = tenant_context.check_data_scopes(cap_def.data_scopes)
            if missing_scopes:
                wf_repo.update_workflow_status(wf_id, "BLOCKED")
                AuditService.log_event(
                    workflow_id=wf_id,
                    event_type="PERMISSION_DENIED",
                    actor="permission_gate",
                    payload={
                        "capability": cap_id,
                        "missing_scopes": missing_scopes,
                        "tenant_permissions": tenant_context.get_permissions()
                    },
                    tenant_context=tenant_context,
                    db=db,
                    step=3
                )
                return {
                    "workflow_id": str(wf_id),
                    "status": "BLOCKED",
                    "error": f"Tenant lacks required permission scope '{missing_scopes[0]}' for capability '{cap_id}'"
                }

        try:
            selected_tools = registry_engine.resolve_tools_for_capabilities(selected_capabilities)
        except NoActiveToolError as e:
            wf_repo.update_workflow_status(wf_id, "FAILED")
            AuditService.log_event(
                workflow_id=wf_id,
                event_type="TOOL_UNAVAILABLE",
                actor="registry_engine",
                payload={"error": str(e), "capabilities": selected_capabilities},
                tenant_context=tenant_context,
                db=db,
                step=3
            )
            return {
                "workflow_id": str(wf_id),
                "status": "FAILED",
                "error": str(e)
            }

        AuditService.log_event(
            workflow_id=wf_id,
            event_type="DYNAMIC_RESOLUTION",
            actor="control_plane",
            payload={
                "selected_capabilities": selected_capabilities,
                "selected_agents": selected_agents,
                "selected_tools": selected_tools,
                "permission_decision": "ALLOWED"
            },
            tenant_context=tenant_context,
            db=db,
            step=3
        )

        # 5. Plan Generation with LLM & Validation (Bounded Plan Repair <= 2 attempts)
        wf_repo.update_workflow_status(wf_id, "PLANNING")
        repair_res = self.plan_repair.plan_with_bounded_repair(
            goal=goal,
            allowed_capabilities=selected_capabilities,
            tenant_context=tenant_context,
            workflow_id=wf_id,
            db=db
        )
        workflow.validation_attempts = repair_res.attempts
        db.commit()

        if not repair_res.is_valid:
            wf_repo.update_workflow_status(wf_id, "NEEDS_CLARIFICATION")
            AuditService.log_event(
                workflow_id=wf_id,
                event_type="PLAN_VALIDATION_FAILED",
                actor="plan_validator",
                payload={"errors": repair_res.errors},
                tenant_context=tenant_context,
                db=db,
                step=5
            )
            return {
                "workflow_id": str(wf_id),
                "status": "NEEDS_CLARIFICATION",
                "errors": repair_res.errors
            }

        # 6. Plan Validated: Save Enriched Tasks & Dependencies
        validation_result = repair_res.validation_result
        workflow.structured_goal = repair_res.final_plan
        wf_repo.update_workflow_status(wf_id, "READY")
        AuditService.log_event(
            workflow_id=wf_id,
            event_type="PLAN_VALIDATED",
            actor="plan_validator",
            payload={
                "task_count": len(validation_result.enriched_tasks),
                "selected_agents": selected_agents
            },
            tenant_context=tenant_context,
            db=db,
            step=6
        )

        wf_repo.create_tasks_with_dependencies(wf_id, validation_result.enriched_tasks)

        # 7. Initiate Execution via Selected WorkflowRuntime
        wf_repo.update_workflow_status(wf_id, "RUNNING")
        rt = runtime
        if rt is None and use_langgraph is not None:
            rt = "langgraph" if use_langgraph else "legacy"

        runtime_engine = get_workflow_runtime(rt)
        exec_result = runtime_engine.run(
            workflow_id=wf_id,
            tenant_context=tenant_context,
            db=db
        )
        return exec_result

    def resume_workflow(
        self,
        workflow_id: uuid.UUID,
        approved_tokens: Dict[str, str],
        tenant_context: TenantContext,
        db: Session,
        use_langgraph: Optional[bool] = None,
        runtime: Optional[str] = None
    ) -> Dict[str, Any]:
        """Resumes a workflow paused at WAITING_APPROVAL using validated approval tokens."""
        wf_repo = WorkflowRepository(db, tenant_context)
        workflow = wf_repo.get_workflow(workflow_id)
        if not workflow:
            raise KeyError(f"Workflow '{workflow_id}' not found.")

        if workflow.status in ("CANCELLED", "FAILED", "COMPLETED"):
            tasks = wf_repo.get_tasks(workflow_id)
            return {
                "status": workflow.status,
                "workflow_id": str(workflow_id),
                "error": f"Cannot resume workflow in terminal state '{workflow.status}'",
                "outputs": wf_repo.get_task_outputs(workflow_id),
                "task_states": {t.task_id: t.status for t in tasks}
            }

        wf_repo.update_workflow_status(workflow_id, "RUNNING")
        AuditService.log_event(
            workflow_id=workflow_id,
            event_type="WORKFLOW_RESUMED",
            actor="operator",
            payload={"approved_tasks": list(approved_tokens.keys())},
            tenant_context=tenant_context,
            db=db,
            step=5
        )

        rt = runtime
        if rt is None and use_langgraph is not None:
            rt = "langgraph" if use_langgraph else "legacy"

        runtime_engine = get_workflow_runtime(rt)
        exec_result = runtime_engine.resume(
            workflow_id=workflow_id,
            approved_tokens=approved_tokens,
            tenant_context=tenant_context,
            db=db
        )
        return exec_result
