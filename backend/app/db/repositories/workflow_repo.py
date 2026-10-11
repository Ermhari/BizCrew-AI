import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, and_, desc
from backend.app.db.repositories.base import BaseTenantRepository
from backend.app.db.models.core import (
    Workflow, WorkflowTask, WorkflowTaskDependency,
    WorkflowOutput, WorkflowCheckpoint, WorkflowReplan
)
from backend.app.core.tenant import TenantContext


class WorkflowRepository(BaseTenantRepository[Workflow]):
    """Tenant-scoped repository for managing workflows, tasks, dependencies, and outputs."""

    def create_workflow(
        self,
        natural_language_goal: str,
        structured_goal: Optional[Dict[str, Any]] = None,
        registry_version: str = "1.0.0",
        model_version: str = "glm-5.3-flash",
        prompt_version: str = "1.0.0"
    ) -> Workflow:
        workflow = Workflow(
            workflow_id=uuid.uuid4(),
            business_id=self.business_id,
            created_by_user_id=self.tenant_context.user_id,
            natural_language_goal=natural_language_goal,
            structured_goal=structured_goal,
            status="CREATED",
            registry_version=registry_version,
            model_version=model_version,
            prompt_version=prompt_version
        )
        self.db.add(workflow)
        self.db.commit()
        self.db.refresh(workflow)
        return workflow

    def get_workflow(self, workflow_id: uuid.UUID) -> Optional[Workflow]:
        stmt = select(Workflow).where(
            and_(
                Workflow.workflow_id == workflow_id,
                Workflow.business_id == self.business_id
            )
        )
        return self.db.scalars(stmt).first()

    def get_latest_workflow(self) -> Optional[Workflow]:
        """Returns the most recent workflow scoped to this tenant."""
        stmt = (
            select(Workflow)
            .where(Workflow.business_id == self.business_id)
            .order_by(desc(Workflow.created_at))
        )
        return self.db.scalars(stmt).first()

    def list_workflows(self, limit: int = 20, offset: int = 0) -> List[Workflow]:
        """Returns chronological list of recent workflows for this tenant."""
        stmt = (
            select(Workflow)
            .where(Workflow.business_id == self.business_id)
            .order_by(desc(Workflow.created_at))
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt).all())

    def get_workflow_dependencies(self, workflow_id: uuid.UUID) -> List[WorkflowTaskDependency]:
        """Returns all dependency edges for tasks within a workflow."""
        stmt = select(WorkflowTaskDependency).where(
            and_(
                WorkflowTaskDependency.workflow_id == workflow_id,
                WorkflowTaskDependency.business_id == self.business_id
            )
        )
        return list(self.db.scalars(stmt).all())

    def update_workflow_status(
        self,
        workflow_id: uuid.UUID,
        status: str,
        completed_at: Optional[datetime] = None
    ) -> Optional[Workflow]:
        wf = self.get_workflow(workflow_id)
        if not wf:
            return None
        wf.status = status
        if completed_at:
            wf.completed_at = completed_at
        elif status in ("COMPLETED", "FAILED", "PARTIAL", "CANCELLED"):
            wf.completed_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(wf)
        return wf

    def create_task(
        self,
        workflow_id: uuid.UUID,
        task_id: str,
        capability_id: str,
        agent_id: str,
        action_class: str,
        input_parameters: Dict[str, Any],
        status: str = "PENDING"
    ) -> WorkflowTask:
        task = WorkflowTask(
            workflow_id=workflow_id,
            task_id=task_id,
            business_id=self.business_id,
            capability_id=capability_id,
            agent_id=agent_id,
            action_class=action_class,
            status=status,
            input_parameters=input_parameters
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def create_tasks_with_dependencies(
        self,
        workflow_id: uuid.UUID,
        tasks_data: List[Dict[str, Any]]
    ) -> List[WorkflowTask]:
        """Bulk creates tasks and their topological dependency edges."""
        created_tasks = []
        for t in tasks_data:
            task = WorkflowTask(
                workflow_id=workflow_id,
                task_id=t["task_id"],
                business_id=self.business_id,
                capability_id=t["capability_id"],
                agent_id=t["agent_id"],
                action_class=t["action_class"],
                status=t.get("status", "PENDING"),
                input_parameters=t["input_parameters"],
                max_retries=t.get("max_retries", 3)
            )
            self.db.add(task)
            created_tasks.append(task)

        # Flush to allow foreign keys in dependencies
        self.db.flush()

        for t in tasks_data:
            for dep_id in t.get("depends_on", []):
                dep = WorkflowTaskDependency(
                    workflow_id=workflow_id,
                    business_id=self.business_id,
                    task_id=t["task_id"],
                    depends_on_task_id=dep_id
                )
                self.db.add(dep)

        self.db.commit()
        return created_tasks

    def get_tasks(self, workflow_id: uuid.UUID) -> List[WorkflowTask]:
        stmt = select(WorkflowTask).where(
            and_(
                WorkflowTask.workflow_id == workflow_id,
                WorkflowTask.business_id == self.business_id
            )
        ).order_by(WorkflowTask.task_id)
        return list(self.db.scalars(stmt).all())

    def get_task(self, workflow_id: uuid.UUID, task_id: str) -> Optional[WorkflowTask]:
        stmt = select(WorkflowTask).where(
            and_(
                WorkflowTask.workflow_id == workflow_id,
                WorkflowTask.task_id == task_id,
                WorkflowTask.business_id == self.business_id
            )
        )
        return self.db.scalars(stmt).first()

    def update_task_status(
        self,
        workflow_id: uuid.UUID,
        task_id: str,
        status: str,
        error_message: Optional[str] = None,
        approved_ref: Optional[str] = None,
        increment_retry: bool = False,
        retry_at: Optional[datetime] = None
    ) -> Optional[WorkflowTask]:
        task = self.get_task(workflow_id, task_id)
        if not task:
            return None
        task.status = status
        if error_message is not None:
            task.error_message = error_message
        if approved_ref is not None:
            task.approved_ref = approved_ref
        if increment_retry:
            task.retry_count += 1
        if retry_at is not None:
            task.retry_at = retry_at
        if status == "RUNNING" and not task.started_at:
            task.started_at = datetime.now(timezone.utc)
        elif status in ("COMPLETED", "FAILED"):
            task.completed_at = datetime.now(timezone.utc)

        self.db.commit()
        self.db.refresh(task)
        return task

    def record_task_output(
        self,
        workflow_id: uuid.UUID,
        task_id: str,
        field_name: str,
        output_data: Any,
        item_count: Optional[int] = None
    ) -> WorkflowOutput:
        out = WorkflowOutput(
            workflow_id=workflow_id,
            task_id=task_id,
            business_id=self.business_id,
            field_name=field_name,
            output_data=output_data,
            item_count=item_count
        )
        self.db.add(out)
        self.db.commit()
        self.db.refresh(out)
        return out

    def get_task_outputs(self, workflow_id: uuid.UUID) -> Dict[str, Dict[str, Any]]:
        """Returns structured dictionary of outputs keyed by task_id: {task_id: {field: data}}."""
        stmt = select(WorkflowOutput).where(
            and_(
                WorkflowOutput.workflow_id == workflow_id,
                WorkflowOutput.business_id == self.business_id
            )
        )
        outputs = self.db.scalars(stmt).all()
        res: Dict[str, Dict[str, Any]] = {}
        for o in outputs:
            if o.task_id not in res:
                res[o.task_id] = {}
            res[o.task_id][o.field_name] = o.output_data
        return res

    def save_checkpoint(
        self,
        workflow_id: uuid.UUID,
        step_number: int,
        last_completed_task_id: str,
        snapshot_state: Dict[str, Any]
    ) -> WorkflowCheckpoint:
        cp = WorkflowCheckpoint(
            workflow_id=workflow_id,
            business_id=self.business_id,
            step_number=step_number,
            last_completed_task_id=last_completed_task_id,
            snapshot_state=snapshot_state
        )
        self.db.add(cp)
        self.db.commit()
        self.db.refresh(cp)
        return cp

    def get_latest_checkpoint(self, workflow_id: uuid.UUID) -> Optional[WorkflowCheckpoint]:
        stmt = select(WorkflowCheckpoint).where(
            and_(
                WorkflowCheckpoint.workflow_id == workflow_id,
                WorkflowCheckpoint.business_id == self.business_id
            )
        ).order_by(desc(WorkflowCheckpoint.step_number))
        return self.db.scalars(stmt).first()

    def get_all_checkpoints(self, workflow_id: uuid.UUID) -> List[WorkflowCheckpoint]:
        stmt = select(WorkflowCheckpoint).where(
            and_(
                WorkflowCheckpoint.workflow_id == workflow_id,
                WorkflowCheckpoint.business_id == self.business_id
            )
        ).order_by(WorkflowCheckpoint.step_number.asc())
        return list(self.db.scalars(stmt).all())
