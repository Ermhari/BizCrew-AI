import uuid
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.core.tenant import TenantContext
from backend.app.planner.glm_client import GLMClient
from backend.app.planner.capability_selector import CapabilitySelector
from backend.app.validator.plan_validator import PlanValidator
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.orchestration.workflow_engine import WorkflowEngine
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

    def submit_goal(
        self,
        goal: str,
        tenant_context: TenantContext,
        db: Session
    ) -> Dict[str, Any]:
        """
        Receives natural language goal from operator session.
        Executes Phase 3 Decision Pipeline:
          Goal Understanding
          → Capability Selection
          → Dynamic Agent Selection
          → Authorized Tool Selection & Permission Verification
          → Dynamic Task / Workflow DAG Creation
          → Plan Validation (with capability allow-list enforcement)
          → Execution Runtime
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

        # Ambiguous / unsupported goal -> request clarification safely
        if selection_result.needs_clarification:
            wf_repo.update_workflow_status(wf_id, "NEEDS_CLARIFICATION")
            return {
                "workflow_id": str(wf_id),
                "status": "NEEDS_CLARIFICATION",
                "clarification_question": selection_result.clarification_question,
                "capabilities": []
            }

        # Malformed or rejected capability selection
        if not selection_result.is_valid or not selection_result.capabilities:
            wf_repo.update_workflow_status(wf_id, "FAILED")
            return {
                "workflow_id": str(wf_id),
                "status": "FAILED",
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

        # 5. Plan Generation with LLM & Validation (Constrained by selected_capabilities, Max 2 attempts)
        wf_repo.update_workflow_status(wf_id, "PLANNING")
        attempts = 0
        max_attempts = 2
        validation_result = None
        plan_output = None
        validation_feedback = None

        while attempts < max_attempts:
            attempts += 1
            workflow.validation_attempts = attempts
            db.commit()

            plan_output, p_hash, r_hash = self.glm_client.plan_goal(
                goal,
                feedback=validation_feedback,
                allowed_capabilities=selected_capabilities
            )
            AuditService.log_event(
                workflow_id=wf_id,
                event_type="PLAN_PROPOSED",
                actor="glm_planner",
                payload={
                    "attempt": attempts,
                    "task_count": len(plan_output.get("tasks", [])),
                    "allowed_capabilities": selected_capabilities
                },
                tenant_context=tenant_context,
                db=db,
                step=4,
                prompt_hash=p_hash,
                response_hash=r_hash
            )

            wf_repo.update_workflow_status(wf_id, "VALIDATING")
            validation_result = self.validator.validate_plan(
                plan_output,
                tenant_context,
                allowed_capabilities=selected_capabilities
            )
            if validation_result.is_valid:
                break
            else:
                validation_feedback = "; ".join(validation_result.errors)
                logger.warning(
                    f"Plan validation failed on attempt {attempts}: {validation_feedback}",
                    extra={"workflow_id": str(wf_id), "business_id": str(tenant_context.business_id)}
                )

        if not validation_result or not validation_result.is_valid:
            wf_repo.update_workflow_status(wf_id, "NEEDS_CLARIFICATION")
            AuditService.log_event(
                workflow_id=wf_id,
                event_type="PLAN_VALIDATION_FAILED",
                actor="plan_validator",
                payload={"errors": validation_result.errors if validation_result else ["Unknown error"]},
                tenant_context=tenant_context,
                db=db,
                step=5
            )
            return {
                "workflow_id": str(wf_id),
                "status": "NEEDS_CLARIFICATION",
                "errors": validation_result.errors if validation_result else ["Unknown error"]
            }

        # 6. Plan Validated: Save Enriched Tasks & Dependencies
        workflow.structured_goal = plan_output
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

        # 7. Initiate Execution Wave
        wf_repo.update_workflow_status(wf_id, "RUNNING")
        exec_result = self.engine.run_executable_tasks(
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
        db: Session
    ) -> Dict[str, Any]:
        """Resumes a workflow paused at WAITING_APPROVAL using validated approval tokens."""
        wf_repo = WorkflowRepository(db, tenant_context)
        workflow = wf_repo.get_workflow(workflow_id)
        if not workflow:
            raise KeyError(f"Workflow '{workflow_id}' not found.")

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

        exec_result = self.engine.run_executable_tasks(
            workflow_id=workflow_id,
            tenant_context=tenant_context,
            db=db,
            approved_tokens=approved_tokens
        )
        return exec_result
