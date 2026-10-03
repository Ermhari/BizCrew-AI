import uuid
from typing import Dict, Any, Optional, Set
from sqlalchemy.orm import Session

from backend.app.core.tenant import TenantContext
from backend.app.planner.glm_client import GLMClient
from backend.app.planner.capability_selector import CapabilitySelector, CapabilitySelectionError
from backend.app.validator.plan_validator import PlanValidator
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.orchestration.workflow_engine import WorkflowEngine
from backend.app.audit.audit_service import AuditService
from backend.app.registries.registry_engine import get_registry_engine
from backend.app.core.logging import get_logger

logger = get_logger("Orchestrator")


class Orchestrator:
    def __init__(
        self,
        glm_client: Optional[GLMClient] = None,
        capability_selector: Optional[CapabilitySelector] = None,
    ):
        self.glm_client = glm_client or GLMClient()
        self.capability_selector = capability_selector or CapabilitySelector(self.glm_client)
        self.validator = PlanValidator()
        self.engine = WorkflowEngine()
        self.registry = get_registry_engine()

    def submit_goal(
        self,
        goal: str,
        tenant_context: TenantContext,
        db: Session
    ) -> Dict[str, Any]:
        """
        Receives a natural-language goal, identifies the required capabilities,
        deterministically resolves their agents/tools, then plans and executes the
        allow-listed workflow.
        """
        wf_repo = WorkflowRepository(db, tenant_context)

        # 1. Create Workflow in DB.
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

        # 2. Goal -> capability identification.
        wf_repo.update_workflow_status(wf_id, "PLANNING")
        try:
            selection = self.capability_selector.select(goal)
        except CapabilitySelectionError as exc:
            wf_repo.update_workflow_status(wf_id, "NEEDS_CLARIFICATION")
            AuditService.log_event(
                workflow_id=wf_id,
                event_type="CAPABILITY_SELECTION_FAILED",
                actor="capability_selector",
                payload={"error": str(exc)},
                tenant_context=tenant_context,
                db=db,
                step=2,
            )
            return {
                "workflow_id": str(wf_id),
                "status": "NEEDS_CLARIFICATION",
                "errors": [str(exc)],
            }
        except PermissionError as exc:
            wf_repo.update_workflow_status(wf_id, "BLOCKED")
            AuditService.log_event(
                workflow_id=wf_id,
                event_type="CAPABILITY_PERMISSION_BLOCKED",
                actor="capability_selector",
                payload={"error": str(exc)},
                tenant_context=tenant_context,
                db=db,
                step=2,
            )
            return {
                "workflow_id": str(wf_id),
                "status": "BLOCKED",
                "errors": [str(exc)],
            }

        AuditService.log_event(
            workflow_id=wf_id,
            event_type="CAPABILITIES_SELECTED",
            actor="capability_selector",
            payload={
                "capabilities": selection.capabilities,
                "agents": selection.selected_agents,
                "tools": selection.selected_tools(),
                "default_tools": selection.selected_default_tools(),
                "prompt_hash": selection.prompt_hash,
                "response_hash": selection.response_hash,
            },
            tenant_context=tenant_context,
            db=db,
            step=2,
            prompt_hash=selection.prompt_hash,
            response_hash=selection.response_hash,
        )

        if selection.needs_clarification:
            question = selection.clarification_question or "Please clarify the business result you want to achieve."
            wf_repo.update_workflow_status(wf_id, "NEEDS_CLARIFICATION")
            AuditService.log_event(
                workflow_id=wf_id,
                event_type="OWNER_CLARIFICATION_REQUIRED",
                actor="capability_selector",
                payload={"question": question},
                tenant_context=tenant_context,
                db=db,
                step=3,
            )
            return {
                "workflow_id": str(wf_id),
                "status": "NEEDS_CLARIFICATION",
                "question": question,
                "selected_agents": selection.selected_agents,
            }

        # 3. Capability-selected planning. The planner is not allowed to introduce
        # new business capabilities outside the selection stage.
        selected_capabilities = set(selection.capabilities)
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
                allowed_capabilities=selection.capabilities,
            )

            # Phase 3 boundary: the final plan cannot activate a capability that
            # was not selected for this goal, except the fixed reporting capability.
            plan_caps = {
                task.get("capability")
                for task in plan_output.get("tasks", [])
                if isinstance(task, dict)
            }
            plan_business_caps = plan_caps - {"compile_report", "request_owner_clarification"}
            unexpected = plan_business_caps - selected_capabilities
            if unexpected:
                validation_feedback = (
                    "PLAN_CAPABILITY_MISMATCH: remove capabilities not selected during "
                    f"capability identification: {sorted(unexpected)}"
                )
                logger.warning(
                    validation_feedback,
                    extra={
                        "workflow_id": str(wf_id),
                        "business_id": str(tenant_context.business_id),
                    },
                )
                wf_repo.update_workflow_status(wf_id, "VALIDATING")
                AuditService.log_event(
                    workflow_id=wf_id,
                    event_type="PLAN_CAPABILITY_MISMATCH",
                    actor="orchestrator",
                    payload={"unexpected_capabilities": sorted(unexpected), "attempt": attempts},
                    tenant_context=tenant_context,
                    db=db,
                    step=3,
                    prompt_hash=p_hash,
                    response_hash=r_hash,
                )
                continue

            AuditService.log_event(
                workflow_id=wf_id,
                event_type="PLAN_PROPOSED",
                actor="glm_planner",
                payload={
                    "attempt": attempts,
                    "task_count": len(plan_output.get("tasks", [])),
                    "selected_capabilities": selection.capabilities,
                },
                tenant_context=tenant_context,
                db=db,
                step=3,
                prompt_hash=p_hash,
                response_hash=r_hash
            )

            wf_repo.update_workflow_status(wf_id, "VALIDATING")
            validation_result = self.validator.validate_plan(plan_output, tenant_context)
            if validation_result.is_valid:
                break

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
                payload={
                    "errors": validation_result.errors
                    if validation_result
                    else [validation_feedback or "Capability-constrained planning failed"]
                },
                tenant_context=tenant_context,
                db=db,
                step=4
            )
            return {
                "workflow_id": str(wf_id),
                "status": "NEEDS_CLARIFICATION",
                "errors": validation_result.errors
                if validation_result
                else [validation_feedback or "Capability-constrained planning failed"]
            }

        # 4. Plan validated: save enriched tasks and dependencies.
        workflow.structured_goal = {
            "goal": plan_output["goal"],
            "selected_capabilities": selection.capabilities,
            "selected_agents": selection.selected_agents,
            "tasks": plan_output["tasks"],
        }
        wf_repo.update_workflow_status(wf_id, "READY")
        AuditService.log_event(
            workflow_id=wf_id,
            event_type="PLAN_VALIDATED",
            actor="plan_validator",
            payload={
                "task_count": len(validation_result.enriched_tasks),
                "selected_agents": selection.selected_agents,
            },
            tenant_context=tenant_context,
            db=db,
            step=5
        )

        wf_repo.create_tasks_with_dependencies(wf_id, validation_result.enriched_tasks)

        # 5. Initiate execution wave.
        wf_repo.update_workflow_status(wf_id, "RUNNING")
        return self.engine.run_executable_tasks(
            workflow_id=wf_id,
            tenant_context=tenant_context,
            db=db
        )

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
            step=6
        )

        return self.engine.run_executable_tasks(
            workflow_id=workflow_id,
            tenant_context=tenant_context,
            db=db,
            approved_tokens=approved_tokens
        )
