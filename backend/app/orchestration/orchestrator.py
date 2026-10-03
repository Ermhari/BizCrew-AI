import uuid
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.core.tenant import TenantContext
from backend.app.planner.glm_client import GLMClient
from backend.app.validator.plan_validator import PlanValidator
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.orchestration.workflow_engine import WorkflowEngine
from backend.app.audit.audit_service import AuditService
from backend.app.core.logging import get_logger

logger = get_logger("Orchestrator")


class Orchestrator:
    def __init__(self, glm_client: Optional[GLMClient] = None):
        self.glm_client = glm_client or GLMClient()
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
        Plans goal with LLM, validates DAG plan, persists to PostgreSQL,
        and initiates initial execution wave.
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

        # 2. Plan Generation with LLM & Validation (Max 2 correction attempts)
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

            plan_output, p_hash, r_hash = self.glm_client.plan_goal(goal, feedback=validation_feedback)
            AuditService.log_event(
                workflow_id=wf_id,
                event_type="PLAN_PROPOSED",
                actor="glm_planner",
                payload={"attempt": attempts, "task_count": len(plan_output.get("tasks", []))},
                tenant_context=tenant_context,
                db=db,
                step=2,
                prompt_hash=p_hash,
                response_hash=r_hash
            )


            wf_repo.update_workflow_status(wf_id, "VALIDATING")
            validation_result = self.validator.validate_plan(plan_output, tenant_context)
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
                step=3
            )
            return {
                "workflow_id": str(wf_id),
                "status": "NEEDS_CLARIFICATION",
                "errors": validation_result.errors if validation_result else ["Unknown error"]
            }

        # 3. Plan Validated: Save Enriched Tasks & Dependencies
        workflow.structured_goal = plan_output
        wf_repo.update_workflow_status(wf_id, "READY")
        AuditService.log_event(
            workflow_id=wf_id,
            event_type="PLAN_VALIDATED",
            actor="plan_validator",
            payload={"task_count": len(validation_result.enriched_tasks)},
            tenant_context=tenant_context,
            db=db,
            step=4
        )

        wf_repo.create_tasks_with_dependencies(wf_id, validation_result.enriched_tasks)

        # 4. Initiate Execution Wave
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
