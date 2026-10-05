import os
import uuid
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from langgraph.types import Command
from langgraph.checkpoint.base import BaseCheckpointSaver

from backend.app.core.config import settings
from backend.app.core.tenant import TenantContext
from backend.app.core.logging import get_logger
from backend.app.orchestration.workflow_engine import WorkflowEngine
from backend.app.orchestration.fixed_langgraph import (
    FixedWorkflowState,
    get_compiled_fixed_graph,
    get_default_checkpointer
)
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.db.repositories.approval_repo import ApprovalRepository

logger = get_logger("WorkflowRuntime")


class WorkflowRuntime(ABC):
    """
    Abstract Workflow Runtime Interface.
    Enforces identical runtime contracts across LegacyRuntime and LangGraphRuntime.
    PostgreSQL remains the single authoritative source of business and workflow truth.
    """

    @abstractmethod
    def run(
        self,
        workflow_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session,
        **kwargs
    ) -> Dict[str, Any]:
        """Executes ready tasks for the specified workflow."""
        pass

    @abstractmethod
    def resume(
        self,
        workflow_id: uuid.UUID,
        event: Optional[Dict[str, Any]] = None,
        tenant_context: Optional[TenantContext] = None,
        db: Optional[Session] = None,
        approved_tokens: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Resumes a paused workflow (e.g. from WAITING_APPROVAL) using approved tokens."""
        pass


class LegacyRuntime(WorkflowRuntime):
    """
    Deterministic Python Control Layer Runtime (Legacy).
    Executes tasks sequentially through WorkflowEngine.
    Preserved intact as safe fallback and parity reference.
    """

    def __init__(self, engine: Optional[WorkflowEngine] = None):
        self.engine = engine or WorkflowEngine()

    def run(
        self,
        workflow_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session,
        approved_tokens: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        logger.info(f"[LegacyRuntime] Executing workflow {workflow_id}")
        res = self.engine.run_executable_tasks(
            workflow_id=workflow_id,
            tenant_context=tenant_context,
            db=db,
            approved_tokens=approved_tokens
        )
        wf_repo = WorkflowRepository(db, tenant_context)
        tasks = wf_repo.get_tasks(workflow_id)
        res["task_states"] = {t.task_id: t.status for t in tasks}
        if "outputs" not in res:
            res["outputs"] = wf_repo.get_task_outputs(workflow_id)
        return res

    def resume(
        self,
        workflow_id: uuid.UUID,
        event: Optional[Dict[str, Any]] = None,
        tenant_context: Optional[TenantContext] = None,
        db: Optional[Session] = None,
        approved_tokens: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        logger.info(f"[LegacyRuntime] Resuming workflow {workflow_id}")
        tokens = approved_tokens
        if not tokens and isinstance(event, dict):
            tokens = event.get("approved_tokens") or event
        if not isinstance(tokens, dict):
            tokens = None

        res = self.engine.run_executable_tasks(
            workflow_id=workflow_id,
            tenant_context=tenant_context,
            db=db,
            approved_tokens=tokens
        )
        wf_repo = WorkflowRepository(db, tenant_context)
        tasks = wf_repo.get_tasks(workflow_id)
        res["task_states"] = {t.task_id: t.status for t in tasks}
        if "outputs" not in res:
            res["outputs"] = wf_repo.get_task_outputs(workflow_id)
        return res


class LangGraphRuntime(WorkflowRuntime):
    """
    StateGraph Runtime (LangGraph).
    Executes workflows against ONE fixed, compiled StateGraph.
    The graph structure is constant; the validated task DAG is workflow data.
    Uses persistent checkpointing (PostgresSaver / SqliteSaver).
    Authoritative state is always read from and written to PostgreSQL.
    """

    def __init__(self, checkpointer: Optional[BaseCheckpointSaver] = None):
        self.checkpointer = checkpointer or get_default_checkpointer()
        self.app = get_compiled_fixed_graph(self.checkpointer)

    def run(
        self,
        workflow_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session,
        approved_tokens: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        logger.info(f"[LangGraphRuntime] Running workflow {workflow_id} on fixed graph")
        wf_repo = WorkflowRepository(db, tenant_context)
        wf = wf_repo.get_workflow(workflow_id)
        if not wf:
            raise KeyError(f"Workflow '{workflow_id}' not found.")

        initial_state: FixedWorkflowState = {
            "workflow_id": str(workflow_id),
            "business_id": str(tenant_context.business_id),
            "current_task_id": None,
            "routing_action": "START",
            "status": "RUNNING",
            "errors": [],
            "task_retries": {},
            "workflow_total_retries": 0,
            "replan_count": wf.replan_count or 0,
            "approved_tokens": approved_tokens or {},
            "step_number": 0
        }
        config = {
            "configurable": {
                "thread_id": str(workflow_id),
                "db": db,
                "tenant_context": tenant_context
            }
        }
        raw_res = self.app.invoke(initial_state, config=config)
        return self._format_result(workflow_id, raw_res, tenant_context, db)

    def resume(
        self,
        workflow_id: uuid.UUID,
        event: Optional[Dict[str, Any]] = None,
        tenant_context: Optional[TenantContext] = None,
        db: Optional[Session] = None,
        approved_tokens: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        logger.info(f"[LangGraphRuntime] Resuming workflow {workflow_id} on fixed graph")
        tokens = approved_tokens
        if not tokens and isinstance(event, dict):
            tokens = event.get("approved_tokens") or event
        if not isinstance(tokens, dict):
            tokens = {}

        config = {
            "configurable": {
                "thread_id": str(workflow_id),
                "db": db,
                "tenant_context": tenant_context
            }
        }
        raw_res = self.app.invoke(Command(resume=tokens), config=config)
        return self._format_result(workflow_id, raw_res, tenant_context, db)

    def _format_result(
        self,
        workflow_id: uuid.UUID,
        raw_res: Dict[str, Any],
        tenant_context: Optional[TenantContext],
        db: Optional[Session]
    ) -> Dict[str, Any]:
        wf_repo = WorkflowRepository(db, tenant_context)
        wf = wf_repo.get_workflow(workflow_id)
        status = wf.status if wf else raw_res.get("status", "FAILED")
        outputs = wf_repo.get_task_outputs(workflow_id)
        tasks = wf_repo.get_tasks(workflow_id)
        task_states = {t.task_id: t.status for t in tasks}

        # Interrupted at WAITING_APPROVAL
        if "__interrupt__" in raw_res or status == "WAITING_APPROVAL":
            pending_task = next((t for t in tasks if t.status == "WAITING_APPROVAL"), None)
            app_id = None
            action_cls = None
            if pending_task:
                app_repo = ApprovalRepository(db, tenant_context)
                binding = app_repo.get_binding_by_task(workflow_id, pending_task.task_id)
                if binding:
                    app_id = str(binding.approval_id)
                action_cls = pending_task.action_class

            return {
                "status": "WAITING_APPROVAL",
                "workflow_id": str(workflow_id),
                "pending_task": pending_task.task_id if pending_task else None,
                "approval_id": app_id,
                "action_class": action_cls,
                "task_states": task_states,
                "outputs": outputs
            }

        if status == "COMPLETED":
            return {
                "status": "COMPLETED",
                "workflow_id": str(workflow_id),
                "outputs": outputs,
                "task_states": task_states
            }

        err = raw_res.get("error_message")
        if not err and raw_res.get("errors"):
            err = raw_res["errors"][0]

        return {
            "status": status,
            "workflow_id": str(workflow_id),
            "error": err,
            "outputs": outputs,
            "task_states": task_states
        }


def get_workflow_runtime(
    runtime_type: Optional[Any] = None,
    checkpointer: Optional[BaseCheckpointSaver] = None
) -> WorkflowRuntime:
    """
    Runtime Selection Factory.
    Selects between LegacyRuntime and LangGraphRuntime based on configuration or override.
    Default is 'legacy' until parity is proven.
    """
    if isinstance(runtime_type, WorkflowRuntime):
        return runtime_type
    mode = (str(runtime_type) if runtime_type is not None else settings.WORKFLOW_RUNTIME).lower()
    if mode == "langgraph":
        return LangGraphRuntime(checkpointer=checkpointer)
    return LegacyRuntime()
