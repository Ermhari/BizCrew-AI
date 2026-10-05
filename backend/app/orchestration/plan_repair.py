import uuid
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session

from backend.app.core.tenant import TenantContext
from backend.app.planner.glm_client import GLMClient
from backend.app.validator.plan_validator import PlanValidator, ValidationResult
from backend.app.audit.audit_service import AuditService
from backend.app.core.logging import get_logger

logger = get_logger("PlanRepairService")


class PlanRepairResult:
    def __init__(
        self,
        is_valid: bool,
        attempts: int,
        final_plan: Optional[Dict[str, Any]] = None,
        validation_result: Optional[ValidationResult] = None,
        errors: Optional[List[str]] = None,
        prompt_hash: Optional[str] = None,
        response_hash: Optional[str] = None
    ):
        self.is_valid = is_valid
        self.attempts = attempts
        self.final_plan = final_plan or {}
        self.validation_result = validation_result
        self.errors = errors or []
        self.prompt_hash = prompt_hash
        self.response_hash = response_hash


class PlanRepairService:
    """Manages bounded LLM plan generation, validation, and repair.
    
    Strictly limits correction attempts to maximum 2 attempts.
    Injects deterministic validation errors back to the planner as feedback.
    """
    MAX_ATTEMPTS = 2

    def __init__(
        self,
        glm_client: Optional[GLMClient] = None,
        validator: Optional[PlanValidator] = None
    ):
        self.glm_client = glm_client or GLMClient()
        self.validator = validator or PlanValidator()

    def plan_with_bounded_repair(
        self,
        goal: str,
        allowed_capabilities: List[str],
        tenant_context: TenantContext,
        workflow_id: uuid.UUID,
        db: Session
    ) -> PlanRepairResult:
        attempts = 0
        validation_feedback: Optional[str] = None
        last_validation: Optional[ValidationResult] = None
        last_plan: Optional[Dict[str, Any]] = None
        last_p_hash: Optional[str] = None
        last_r_hash: Optional[str] = None

        while attempts < self.MAX_ATTEMPTS:
            attempts += 1
            plan_output, p_hash, r_hash = self.glm_client.plan_goal(
                goal,
                feedback=validation_feedback,
                allowed_capabilities=allowed_capabilities
            )
            last_plan = plan_output
            last_p_hash = p_hash
            last_r_hash = r_hash

            AuditService.log_event(
                workflow_id=workflow_id,
                event_type="PLAN_PROPOSED",
                actor="glm_planner",
                payload={
                    "attempt": attempts,
                    "task_count": len(plan_output.get("tasks", [])),
                    "allowed_capabilities": allowed_capabilities
                },
                tenant_context=tenant_context,
                db=db,
                step=4,
                prompt_hash=p_hash,
                response_hash=r_hash
            )

            validation_res = self.validator.validate_plan(
                plan_output,
                tenant_context,
                allowed_capabilities=allowed_capabilities
            )
            last_validation = validation_res

            if validation_res.is_valid:
                return PlanRepairResult(
                    is_valid=True,
                    attempts=attempts,
                    final_plan=plan_output,
                    validation_result=validation_res,
                    errors=[],
                    prompt_hash=p_hash,
                    response_hash=r_hash
                )
            else:
                validation_feedback = "; ".join(validation_res.errors)
                logger.warning(
                    f"Plan validation failed on attempt {attempts}/{self.MAX_ATTEMPTS}: {validation_feedback}",
                    extra={"workflow_id": str(workflow_id), "business_id": str(tenant_context.business_id)}
                )

        return PlanRepairResult(
            is_valid=False,
            attempts=attempts,
            final_plan=last_plan,
            validation_result=last_validation,
            errors=last_validation.errors if last_validation else ["Plan generation failed."],
            prompt_hash=last_p_hash,
            response_hash=last_r_hash
        )
