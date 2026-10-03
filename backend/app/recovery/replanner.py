import uuid
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, and_
from backend.app.core.tenant import TenantContext
from backend.app.db.models.core import Workflow, WorkflowTask, WorkflowReplan
from backend.app.core.logging import get_logger

logger = get_logger("Replanner")


class ReplanLimitExceeded(Exception):
    pass


class Replanner:
    MAX_REPLANS_PER_WORKFLOW = 1

    @classmethod
    def can_replan(cls, workflow: Workflow) -> bool:
        """Maximum 1 re-plan per workflow."""
        return workflow.replan_count < cls.MAX_REPLANS_PER_WORKFLOW

    @classmethod
    def execute_replan(
        cls,
        workflow_id: uuid.UUID,
        failed_task_id: str,
        error_message: str,
        new_tasks: List[Dict[str, Any]],
        tenant_context: TenantContext,
        db: Session,
        rationale: str = "Fallback replan for failed task"
    ) -> WorkflowReplan:
        """
        Executes bounded re-planning:
        - Validates that replan_count < 1
        - Identifies completed tasks to preserve
        - Ensures completed tasks are not repeated
        - Records replan in workflow_replans table
        - Increments workflow.replan_count
        """
        workflow = db.scalars(
            select(Workflow).where(
                and_(
                    Workflow.workflow_id == workflow_id,
                    Workflow.business_id == tenant_context.business_id
                )
            )
        ).first()
        if not workflow:
            raise KeyError(f"Workflow '{workflow_id}' not found.")

        if not cls.can_replan(workflow):
            raise ReplanLimitExceeded(
                f"Replan limit reached for workflow '{workflow_id}' (max {cls.MAX_REPLANS_PER_WORKFLOW})."
            )

        # Get existing tasks
        existing_tasks = db.scalars(
            select(WorkflowTask).where(
                and_(
                    WorkflowTask.workflow_id == workflow_id,
                    WorkflowTask.business_id == tenant_context.business_id
                )
            )
        ).all()

        completed_task_ids = [t.task_id for t in existing_tasks if t.status == "COMPLETED"]
        new_task_ids = [t["task_id"] for t in new_tasks]

        # Rule: Completed tasks must never be repeated unnecessarily
        overlap = set(completed_task_ids).intersection(new_task_ids)
        if overlap:
            raise ValueError(f"Re-plan cannot re-execute completed tasks: {overlap}")

        replan = WorkflowReplan(
            replan_id=uuid.uuid4(),
            business_id=tenant_context.business_id,
            workflow_id=workflow_id,
            triggering_task_id=failed_task_id,
            triggering_error=error_message,
            preserved_task_ids=completed_task_ids,
            new_task_ids=new_task_ids,
            replan_rationale=rationale
        )
        db.add(replan)

        workflow.replan_count += 1
        db.commit()
        db.refresh(replan)

        logger.info(
            f"Executed workflow replan for workflow {workflow_id} (Replan #{workflow.replan_count}). Preserved: {completed_task_ids}, New: {new_task_ids}",
            extra={
                "workflow_id": str(workflow_id),
                "task_id": failed_task_id,
                "business_id": str(tenant_context.business_id)
            }
        )
        return replan
