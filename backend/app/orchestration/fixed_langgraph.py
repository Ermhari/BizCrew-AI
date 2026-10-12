import os
import re
import time
import uuid
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional, Set, Annotated
from typing_extensions import TypedDict
from sqlalchemy.orm import Session
from sqlalchemy import select, and_

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.base import BaseCheckpointSaver
from langchain_core.runnables import RunnableConfig

from backend.app.core.config import settings
from backend.app.core.tenant import TenantContext
from backend.app.core.logging import get_logger
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import (
    Workflow, WorkflowTask, WorkflowTaskDependency,
    WorkflowOutput, WorkflowCheckpoint, Approval, ApprovalBinding
)
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.db.repositories.approval_repo import ApprovalRepository
from backend.app.registries.registry_engine import get_registry_engine
from backend.app.agents.agent_factory import get_agent
from backend.app.approval.approval_gate import ApprovalGate, ApprovalSecurityError
from backend.app.approval.approval_service import ApprovalService
from backend.app.recovery.idempotency import IdempotencyService
from backend.app.recovery.reconciliation import ReconciliationService
from backend.app.recovery.retry_engine import RetryEngine
from backend.app.recovery.replanner import Replanner, ReplanLimitExceeded
from backend.app.verification.verification_engine import VerificationEngine
from backend.app.audit.audit_service import AuditService
from backend.app.orchestration.state import merge_dicts, append_errors, max_counter, reduce_status

logger = get_logger("FixedLangGraph")

REF_PATTERN = re.compile(r"^\$([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)$")
EMBEDDED_REF_PATTERN = re.compile(r"\$([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)")


class FixedWorkflowState(TypedDict, total=False):
    workflow_id: str
    business_id: str
    current_task_id: Optional[str]
    routing_action: Optional[str]
    status: Annotated[str, reduce_status]
    error_message: Optional[str]
    errors: Annotated[List[str], append_errors]
    task_retries: Annotated[Dict[str, int], merge_dicts]
    workflow_total_retries: Annotated[int, max_counter]
    replan_count: Annotated[int, max_counter]
    approved_tokens: Annotated[Dict[str, str], merge_dicts]
    task_tool_overrides: Annotated[Dict[str, str], merge_dicts]
    alt_tools_attempted: Annotated[Dict[str, bool], merge_dicts]
    pending_approval_id: Optional[str]
    pending_action_class: Optional[str]
    step_number: Annotated[int, max_counter]


def _get_context(config: Dict[str, Any], state: FixedWorkflowState) -> tuple[Session, TenantContext, bool]:
    """Helper to retrieve or initialize db Session and TenantContext from config or state."""
    cfg = config.get("configurable", {})
    db = cfg.get("db")
    created_db = False
    if db is None:
        db = SessionLocal()
        created_db = True

    tenant = cfg.get("tenant_context")
    if tenant is None:
        biz_id = uuid.UUID(state["business_id"])
        tenant = TenantContext(
            business_id=biz_id,
            user_id=uuid.uuid4(),
            user_email="system@bizcrew.local",
            tenant_role="owner",
            permissions=["*"]
        )
    return db, tenant, created_db


# ==============================================================================
# Node 1: load_state
# ==============================================================================
def node_load_state(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    db, tenant, created_db = _get_context(config, state)
    try:
        wf_id_str = state.get("workflow_id") or config.get("configurable", {}).get("thread_id")
        if not wf_id_str:
            raise KeyError("Workflow ID not found in state or thread_id.")
        wf_id = uuid.UUID(str(wf_id_str))
        # Direct DB query by workflow_id to enforce authoritative tenant ownership
        stmt = select(Workflow).where(Workflow.workflow_id == wf_id)
        wf = db.scalars(stmt).first()
        if not wf:
            raise KeyError(f"Workflow '{wf_id}' not found in authoritative PostgreSQL store.")

        # Authority check: tenant isolation
        if wf.business_id != tenant.business_id:
            raise PermissionError(
                f"Tenant isolation breach: Context tenant {tenant.business_id} does not own workflow {wf_id}"
            )

        # Authority check: graph state tampering
        if state.get("business_id") and str(state.get("business_id")) != str(wf.business_id):
            raise PermissionError(
                f"Tenant isolation breach: Graph state business_id '{state.get('business_id')}' does not match authoritative workflow owner '{wf.business_id}'"
            )

        if wf.status in ("COMPLETED", "CANCELLED", "FAILED"):
            return {
                "routing_action": "TERMINAL",
                "status": wf.status
            }

        return {
            "routing_action": "CONTINUE",
            "status": wf.status,
            "replan_count": wf.replan_count or 0
        }
    finally:
        if created_db:
            db.close()


# ==============================================================================
# Node 2: select_ready_task
# ==============================================================================
def node_select_ready_task(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    db, tenant, created_db = _get_context(config, state)
    try:
        wf_id = uuid.UUID(state["workflow_id"])
        wf_repo = WorkflowRepository(db, tenant)
        wf = wf_repo.get_workflow(wf_id)
        tasks = wf_repo.get_tasks(wf_id)
        task_map = {t.task_id: t for t in tasks}

        dep_stmt = select(WorkflowTaskDependency).where(
            and_(
                WorkflowTaskDependency.workflow_id == wf_id,
                WorkflowTaskDependency.business_id == tenant.business_id
            )
        )
        deps = list(db.scalars(dep_stmt).all())
        dep_map: Dict[str, Set[str]] = {t.task_id: set() for t in tasks}
        for d in deps:
            dep_map[d.task_id].add(d.depends_on_task_id)

        # Check if all tasks are already completed
        if tasks and all(t.status == "COMPLETED" for t in tasks):
            return {
                "routing_action": "ALL_COMPLETED",
                "current_task_id": None
            }

        # Check if any task was explicitly DENIED or workflow CANCELLED
        if any(t.status == "DENIED" for t in tasks) or wf.status == "CANCELLED":
            return {
                "routing_action": "TERMINAL",
                "status": "CANCELLED"
            }

        # Check if any task is WAITING_APPROVAL
        waiting_tasks = [t for t in tasks if t.status == "WAITING_APPROVAL"]
        approved_tokens = state.get("approved_tokens", {})

        # Find ready task candidates in deterministic order
        now = datetime.now(timezone.utc)
        ready_task = None
        for t in tasks:
            # Check dependencies: all must be COMPLETED
            deps_completed = all(task_map[d].status == "COMPLETED" for d in dep_map.get(t.task_id, set()))
            if not deps_completed:
                continue

            # Candidate status check
            if t.status in ("PENDING", "READY"):
                ready_task = t
                break
            elif t.status == "RETRYING":
                # Only ready if retry_at <= now
                if t.retry_at is None or t.retry_at <= now:
                    ready_task = t
                    break
                else:
                    # If backoff delay is small (<= 2.0s), sleep and proceed
                    wait_sec = (t.retry_at - now).total_seconds()
                    if 0 < wait_sec <= 2.0:
                        time.sleep(wait_sec)
                        ready_task = t
                        break
            elif t.status == "WAITING_APPROVAL":
                # Ready if approved token is supplied
                if t.task_id in approved_tokens or t.approved_ref:
                    ready_task = t
                    break

        if ready_task:
            return {
                "routing_action": "TASK_READY",
                "current_task_id": ready_task.task_id
            }

        # If waiting on approval and no token supplied
        if waiting_tasks:
            app_id = None
            action_cls = waiting_tasks[0].action_class
            app_repo = ApprovalRepository(db, tenant)
            binding = app_repo.get_binding_by_task(wf_id, waiting_tasks[0].task_id)
            if binding:
                app_id = str(binding.approval_id)
            return {
                "routing_action": "WAITING_APPROVAL",
                "status": "WAITING_APPROVAL",
                "current_task_id": waiting_tasks[0].task_id,
                "pending_approval_id": app_id,
                "pending_action_class": action_cls
            }

        # If any task is FAILED
        if any(t.status == "FAILED" for t in tasks):
            has_completed = any(t.status == "COMPLETED" for t in tasks)
            final_status = "PARTIAL" if has_completed else "FAILED"
            return {
                "routing_action": "TERMINAL",
                "status": final_status
            }

        return {
            "routing_action": "TERMINAL",
            "status": "BLOCKED"
        }
    finally:
        if created_db:
            db.close()


# ==============================================================================
# Node 3: check_approval
# ==============================================================================
def node_check_approval(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    db, tenant, created_db = _get_context(config, state)
    try:
        wf_id = uuid.UUID(state["workflow_id"])
        task_id = state["current_task_id"]
        wf_repo = WorkflowRepository(db, tenant)
        task = wf_repo.get_task(wf_id, task_id)
        if not task:
            raise KeyError(f"Task '{task_id}' not found.")

        reg = get_registry_engine()
        gate = ApprovalGate()
        cap_id = task.capability_id
        needs_approval = gate.requires_approval(cap_id)

        if not needs_approval:
            return {"routing_action": "EXECUTE_TASK"}

        # If task has already been verified and received approved_ref during this workflow run,
        # proceed directly to execution to prevent nonce replay rejections during transient retries.
        if task.approved_ref:
            return {"routing_action": "EXECUTE_TASK"}

        approved_tokens = state.get("approved_tokens", {})
        token = approved_tokens.get(task_id)

        if token:
            return {"routing_action": "VERIFY_APPROVAL"}

        # Need to request operator approval
        # Resolve inputs to compute binding content hash
        memory = wf_repo.get_task_outputs(wf_id)
        from backend.app.orchestration.workflow_engine import WorkflowEngine
        resolved_inputs = WorkflowEngine.resolve_references(task.input_parameters, memory)

        binding = gate.create_approval_request(
            workflow_id=wf_id,
            task_id=task_id,
            capability_id=cap_id,
            inputs=resolved_inputs,
            tenant_context=tenant,
            db=db,
            channel=resolved_inputs.get("channel", "email")
        )

        wf_repo.update_task_status(wf_id, task_id, "WAITING_APPROVAL")
        wf_repo.update_workflow_status(wf_id, "WAITING_APPROVAL")

        AuditService.log_event(
            workflow_id=wf_id,
            event_type="APPROVAL_REQUESTED",
            actor="approval_gate",
            payload={
                "task_id": task_id,
                "capability_id": cap_id,
                "approval_id": str(binding.approval_id),
                "action_class": task.action_class
            },
            tenant_context=tenant,
            db=db
        )

        return {
            "routing_action": "APPROVAL_REQUIRED",
            "status": "WAITING_APPROVAL",
            "pending_approval_id": str(binding.approval_id),
            "pending_action_class": task.action_class
        }
    finally:
        if created_db:
            db.close()


# ==============================================================================
# Node 4: await_approval (Interrupt Node)
# ==============================================================================
def node_await_approval(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    task_id = state.get("current_task_id")
    app_id = state.get("pending_approval_id")

    # LangGraph pause/interrupt
    resumed_payload = interrupt({
        "reason": "waiting_for_operator_approval",
        "task_id": task_id,
        "approval_id": app_id
    })

    # Resumed with tokens
    tokens: Dict[str, str] = {}
    if isinstance(resumed_payload, dict):
        tokens = resumed_payload
    elif isinstance(resumed_payload, str) and task_id:
        tokens = {task_id: resumed_payload}

    return {
        "approved_tokens": tokens,
        "routing_action": "RESUMED_WITH_TOKENS"
    }


# ==============================================================================
# Node 5: verify_approval
# ==============================================================================
def node_verify_approval(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    db, tenant, created_db = _get_context(config, state)
    try:
        wf_id = uuid.UUID(state["workflow_id"])
        task_id = state["current_task_id"]
        wf_repo = WorkflowRepository(db, tenant)
        task = wf_repo.get_task(wf_id, task_id)
        if not task:
            raise KeyError(f"Task '{task_id}' not found.")

        app_repo = ApprovalRepository(db, tenant)
        binding = app_repo.get_binding_by_task(wf_id, task_id)
        if not binding:
            raise KeyError(f"Approval binding for task '{task_id}' not found.")

        app = app_repo.get_approval(binding.approval_id)
        if not app:
            raise KeyError(f"Approval record for task '{task_id}' not found.")

        # Check explicit operator denial (Rule 7)
        if app.status == "DENIED":
            # Task = DENIED, downstream = BLOCKED, workflow = CANCELLED
            ApprovalService.deny_request(app.approval_id, tenant, db, app.decision_reason or "Operator denied")
            return {
                "routing_action": "DENIED",
                "status": "CANCELLED"
            }

        now = datetime.now(timezone.utc)
        if app.status == "EXPIRED" or (app.expires_at and app.expires_at < now):
            wf_repo.update_task_status(wf_id, task_id, "EXPIRED", error_message="Approval expired")
            return {
                "routing_action": "EXPIRED",
                "status": "FAILED",
                "error_message": "Approval expired"
            }

        # Resolve inputs to verify content and audience hashes
        memory = wf_repo.get_task_outputs(wf_id)
        from backend.app.orchestration.workflow_engine import WorkflowEngine
        resolved_inputs = WorkflowEngine.resolve_references(task.input_parameters, memory)

        approved_tokens = state.get("approved_tokens", {})
        token_str = approved_tokens.get(task_id) or task.approved_ref or str(app.approval_id)

        gate = ApprovalGate()
        try:
            gate.verify_and_consume_approval(
                workflow_id=wf_id,
                task_id=task_id,
                capability_id=task.capability_id,
                current_inputs=resolved_inputs,
                approval_id=uuid.UUID(token_str),
                tenant_context=tenant,
                db=db
            )
        except ApprovalSecurityError as ase:
            wf_repo.update_task_status(wf_id, task_id, "BLOCKED", error_message=str(ase))
            wf_repo.update_workflow_status(wf_id, "FAILED")
            AuditService.log_event(
                workflow_id=wf_id,
                event_type="APPROVAL_REJECTED",
                actor="approval_gate",
                payload={"task_id": task_id, "error": str(ase)},
                tenant_context=tenant,
                db=db
            )
            return {
                "routing_action": "SECURITY_ERROR",
                "status": "FAILED",
                "error_message": str(ase),
                "errors": [str(ase)]
            }

        wf_repo.update_task_status(wf_id, task_id, "RUNNING", approved_ref=token_str)
        return {
            "routing_action": "APPROVED",
            "status": "RUNNING"
        }
    finally:
        if created_db:
            db.close()


# ==============================================================================
# Node 6: execute_task
# ==============================================================================
def node_execute_task(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    db, tenant, created_db = _get_context(config, state)
    try:
        wf_id = uuid.UUID(state["workflow_id"])
        task_id = state["current_task_id"]
        wf_repo = WorkflowRepository(db, tenant)
        task = wf_repo.get_task(wf_id, task_id)
        if not task:
            raise KeyError(f"Task '{task_id}' not found.")

        # 1. Re-validate tenant isolation
        if task.business_id != tenant.business_id:
            raise PermissionError(
                f"Tenant violation: task business_id {task.business_id} != tenant {tenant.business_id}"
            )

        # 2. Re-validate capability & agent authority
        reg = get_registry_engine()
        cap_id = task.capability_id
        cap_def = reg.resolve_capability(cap_id)
        expected_agent = reg.resolve_agent_for_capability(cap_id)
        if task.agent_id != expected_agent:
            raise ValueError(f"Agent mismatch: task declared {task.agent_id}, registered owner {expected_agent}")

        # 3. Dynamic Reference Resolution with Strict Pre-execution Validation
        memory = wf_repo.get_task_outputs(wf_id)
        from backend.app.orchestration.workflow_engine import WorkflowEngine
        try:
            resolved_inputs = WorkflowEngine.resolve_references(task.input_parameters, memory)
        except Exception as e:
            err_msg = f"Reference resolution failure: {str(e)}"
            wf_repo.update_task_status(wf_id, task_id, "FAILED", error_message=err_msg)
            return {
                "routing_action": "EXECUTION_FAILED",
                "error_message": err_msg,
                "errors": [err_msg]
            }

        # 4. Side-Effect Intent, Idempotency & Reconciliation
        is_side_effecting = task.action_class in ("send", "money", "modify")
        idempotency_key = None
        tool_override = state.get("task_tool_overrides", {}).get(task_id)
        active_tools = reg.resolve_active_tools_for_capability(cap_id)
        tool_to_use = tool_override or (active_tools[0] if active_tools else None)

        if is_side_effecting:
            recip_id = resolved_inputs.get("recipient_id") or resolved_inputs.get("customer_id")
            if recip_id:
                idempotency_key = IdempotencyService.build_recipient_key(wf_id, task_id, str(recip_id))
            else:
                idempotency_key = IdempotencyService.build_action_key(wf_id, task_id, resolved_inputs)

            # Crash Window B Check: Reconcile before dispatch
            already_exec, prior_status, prior_payload = ReconciliationService.check_prior_execution(
                idempotency_key=idempotency_key,
                tenant_context=tenant,
                db=db
            )
            if already_exec:
                if prior_status == "PENDING_UNVERIFIED":
                    wf_repo.update_task_status(wf_id, task_id, "PENDING_UNVERIFIED")
                    return {"routing_action": "TASK_EXECUTED"}
                elif prior_payload is not None:
                    # Successfully reconciled prior execution
                    task_output = prior_payload
                    wf_repo.update_task_status(wf_id, task_id, "COMPLETED")
                    for k, v in task_output.items():
                        cnt = len(v) if isinstance(v, (list, dict)) else None
                        wf_repo.record_task_output(wf_id, task_id, k, v, cnt)
                    return {"routing_action": "TASK_EXECUTED"}
                elif prior_status == "EXECUTED":
                    # Crash Window C: intent status was already EXECUTED
                    wf_repo.update_task_status(wf_id, task_id, "COMPLETED")
                    return {"routing_action": "TASK_EXECUTED"}

            # Phase 1: Intent Record
            IdempotencyService.record_intent(
                workflow_id=wf_id,
                task_id=task_id,
                idempotency_key=idempotency_key,
                operation_type=cap_id,
                tenant_context=tenant,
                db=db,
                recipient_id=str(recip_id) if recip_id else None
            )

        # 5. Execute through Agent -> ToolRunner
        agent = get_agent(task.agent_id)
        try:
            task_output = agent.execute(
                capability=cap_id,
                inputs=resolved_inputs,
                tool_name=tool_to_use,
                tenant_context=tenant,
                task_id=task_id,
                workflow_id=str(wf_id),
                db_session=db
            )
        except Exception as exc:
            return {
                "routing_action": "EXECUTION_FAILED",
                "error_message": str(exc),
                "errors": [str(exc)]
            }

        # Phase 3: Outcome Record (for side-effecting operations)
        if is_side_effecting and idempotency_key:
            IdempotencyService.record_outcome(
                idempotency_key=idempotency_key,
                tool_id=tool_to_use,
                dispatch_status="DELIVERED",
                tenant_context=tenant,
                db=db,
                response_payload=task_output
            )

        # Persist task output to PostgreSQL workflow_outputs
        for k, v in task_output.items():
            cnt = len(v) if isinstance(v, (list, dict)) else None
            wf_repo.record_task_output(wf_id, task_id, k, v, cnt)

        return {
            "routing_action": "TASK_EXECUTED"
        }
    finally:
        if created_db:
            db.close()


# ==============================================================================
# Node 7: verify_task
# ==============================================================================
def node_verify_task(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    db, tenant, created_db = _get_context(config, state)
    try:
        wf_id = uuid.UUID(state["workflow_id"])
        task_id = state["current_task_id"]
        wf_repo = WorkflowRepository(db, tenant)
        task = wf_repo.get_task(wf_id, task_id)
        if not task:
            raise KeyError(f"Task '{task_id}' not found.")

        memory = wf_repo.get_task_outputs(wf_id)
        task_output = memory.get(task_id, {})

        from backend.app.orchestration.workflow_engine import WorkflowEngine
        resolved_inputs = WorkflowEngine.resolve_references(task.input_parameters, memory)

        verifier = VerificationEngine()
        verif_res = verifier.verify_task_outcome(
            workflow_id=wf_id,
            task_id=task_id,
            capability_id=task.capability_id,
            inputs=resolved_inputs,
            output=task_output,
            tenant_context=tenant,
            db=db
        )

        if verif_res.status == "VERIFIED_FAILURE":
            err = f"Verification failure: {verif_res.discrepancy_details}"
            wf_repo.update_task_status(wf_id, task_id, "FAILED", error_message=err)
            return {
                "routing_action": "VERIFIED_FAILURE",
                "error_message": err,
                "errors": [err]
            }
        elif verif_res.status == "PENDING_UNVERIFIED":
            wf_repo.update_task_status(wf_id, task_id, "PENDING_UNVERIFIED")
            return {
                "routing_action": "AMBIGUOUS"
            }
        else:
            wf_repo.update_task_status(wf_id, task_id, "COMPLETED")
            return {
                "routing_action": "VERIFIED_SUCCESS"
            }
    finally:
        if created_db:
            db.close()


# ==============================================================================
# Node 8: save_checkpoint
# ==============================================================================
def node_save_checkpoint(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    db, tenant, created_db = _get_context(config, state)
    try:
        wf_id = uuid.UUID(state["workflow_id"])
        task_id = state.get("current_task_id") or "step"
        wf_repo = WorkflowRepository(db, tenant)
        latest_cp = wf_repo.get_latest_checkpoint(wf_id)
        current_step = (latest_cp.step_number + 1) if latest_cp else 1

        outputs = wf_repo.get_task_outputs(wf_id)
        wf_repo.save_checkpoint(
            workflow_id=wf_id,
            step_number=current_step,
            last_completed_task_id=task_id,
            snapshot_state={"outputs": outputs, "last_task": task_id}
        )

        return {
            "routing_action": "SAVED",
            "current_task_id": None,
            "step_number": current_step
        }
    finally:
        if created_db:
            db.close()


# ==============================================================================
# Node 9: recover_or_stop
# ==============================================================================
def node_recover_or_stop(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    db, tenant, created_db = _get_context(config, state)
    try:
        wf_id = uuid.UUID(state["workflow_id"])
        task_id = state.get("current_task_id")
        wf_repo = WorkflowRepository(db, tenant)
        wf = wf_repo.get_workflow(wf_id)
        task = wf_repo.get_task(wf_id, task_id) if task_id else None

        err_msg = state.get("error_message", "Unknown error")
        category = RetryEngine.categorize_error(Exception(err_msg))

        task_retries = dict(state.get("task_retries", {}))
        curr_retries = task_retries.get(task_id, 0)
        wf_total_retries = state.get("workflow_total_retries", 0)

        # 1. Transient Retry Budget Check
        if RetryEngine.can_retry(category, curr_retries, wf_total_retries):
            new_curr = curr_retries + 1
            new_total = wf_total_retries + 1
            task_retries[task_id] = new_curr
            backoff_sec = 0.05 * (2 ** new_curr)
            retry_at = datetime.now(timezone.utc) + timedelta(seconds=backoff_sec)

            if task:
                wf_repo.update_task_status(
                    workflow_id=wf_id,
                    task_id=task_id,
                    status="RETRYING",
                    increment_retry=True,
                    retry_at=retry_at,
                    error_message=err_msg
                )

            return {
                "routing_action": "RETRY",
                "task_retries": task_retries,
                "workflow_total_retries": new_total,
                "status": "RUNNING"
            }

        # 2. Alternative tool recovery (same action class, authorized)
        reg = get_registry_engine()
        cap_id = task.capability_id if task else None
        active_tools = reg.resolve_active_tools_for_capability(cap_id) if cap_id else []
        task_tool_overrides = dict(state.get("task_tool_overrides", {}))
        alt_attempted = dict(state.get("alt_tools_attempted", {}))

        current_tool = task_tool_overrides.get(task_id) or (active_tools[0] if active_tools else None)
        alt_tools = [t for t in active_tools if t != current_tool]

        if alt_tools and not alt_attempted.get(task_id):
            alt_tool = alt_tools[0]
            task_tool_overrides[task_id] = alt_tool
            alt_attempted[task_id] = True
            task_retries[task_id] = 0
            if task:
                wf_repo.update_task_status(
                    workflow_id=wf_id,
                    task_id=task_id,
                    status="RETRYING",
                    increment_retry=False,
                    retry_at=datetime.now(timezone.utc),
                    error_message=f"Failing with {current_tool}, attempting alternative tool: {alt_tool}"
                )
            return {
                "routing_action": "RETRY",
                "task_retries": task_retries,
                "task_tool_overrides": task_tool_overrides,
                "alt_tools_attempted": alt_attempted,
                "status": "RUNNING"
            }

        # 3. Bounded Re-planning Check (<= 1 replan)
        if wf and Replanner.can_replan(wf):
            return {
                "routing_action": "REPLAN"
            }

        # 4. Exhausted Recovery: Safe Terminal Failure / Truthful Partial
        tasks = wf_repo.get_tasks(wf_id)
        has_completed = any(t.status == "COMPLETED" for t in tasks)
        final_wf_status = "PARTIAL" if has_completed else "FAILED"

        if task:
            wf_repo.update_task_status(wf_id, task_id, "FAILED", error_message=err_msg)
        wf_repo.update_workflow_status(wf_id, final_wf_status)

        return {
            "routing_action": "STOP",
            "status": final_wf_status
        }
    finally:
        if created_db:
            db.close()


# ==============================================================================
# Node 10: replan
# ==============================================================================
def node_replan(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    db, tenant, created_db = _get_context(config, state)
    try:
        wf_id = uuid.UUID(state["workflow_id"])
        task_id = state.get("current_task_id")
        wf_repo = WorkflowRepository(db, tenant)
        wf = wf_repo.get_workflow(wf_id)
        if not wf or not task_id:
            return {"routing_action": "STOP", "status": "FAILED"}

        # Preserve completed tasks
        tasks = wf_repo.get_tasks(wf_id)
        completed_ids = [t.task_id for t in tasks if t.status == "COMPLETED"]

        try:
            replan_res = Replanner.execute_replan(
                workflow_id=wf_id,
                failed_task_id=task_id,
                error_message=state.get("error_message", "Task execution failure"),
                new_tasks=[],
                tenant_context=tenant,
                db=db
            )
            return {
                "routing_action": "REPLANNED",
                "replan_count": (state.get("replan_count", 0) + 1),
                "status": "RUNNING"
            }
        except ReplanLimitExceeded:
            has_completed = any(t.status == "COMPLETED" for t in tasks)
            final_status = "PARTIAL" if has_completed else "FAILED"
            wf_repo.update_workflow_status(wf_id, final_status)
            return {
                "routing_action": "STOP",
                "status": final_status
            }
    finally:
        if created_db:
            db.close()


# ==============================================================================
# Node 11: final_verify
# ==============================================================================
def node_final_verify(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    db, tenant, created_db = _get_context(config, state)
    try:
        wf_id = uuid.UUID(state["workflow_id"])
        wf_repo = WorkflowRepository(db, tenant)
        wf_repo.update_workflow_status(wf_id, "COMPLETED")
        AuditService.log_event(
            workflow_id=wf_id,
            event_type="WORKFLOW_COMPLETED",
            actor="orchestrator",
            payload={"status": "COMPLETED"},
            tenant_context=tenant,
            db=db
        )
        return {
            "routing_action": "FINISHED",
            "status": "COMPLETED"
        }
    finally:
        if created_db:
            db.close()


# ==============================================================================
# Node 12: finish
# ==============================================================================
def node_finish(state: FixedWorkflowState, config: RunnableConfig) -> Dict[str, Any]:
    return {
        "status": state.get("status", "COMPLETED")
    }


# ==============================================================================
# Routing Functions
# ==============================================================================
def route_load_state(state: FixedWorkflowState) -> str:
    action = state.get("routing_action")
    if action == "TERMINAL":
        return "finish"
    return "select_ready_task"


def route_select_ready_task(state: FixedWorkflowState) -> str:
    action = state.get("routing_action")
    if action == "TASK_READY":
        return "check_approval"
    elif action == "ALL_COMPLETED":
        return "final_verify"
    elif action == "WAITING_APPROVAL":
        return "await_approval"
    return "finish"


def route_check_approval(state: FixedWorkflowState) -> str:
    action = state.get("routing_action")
    if action == "EXECUTE_TASK":
        return "execute_task"
    elif action == "VERIFY_APPROVAL":
        return "verify_approval"
    elif action == "APPROVAL_REQUIRED":
        return "await_approval"
    return "finish"


def route_verify_approval(state: FixedWorkflowState) -> str:
    action = state.get("routing_action")
    if action == "APPROVED":
        return "execute_task"
    elif action == "DENIED":
        return "finish"
    elif action == "EXPIRED":
        return "recover_or_stop"
    return "finish"


def route_execute_task(state: FixedWorkflowState) -> str:
    action = state.get("routing_action")
    if action == "TASK_EXECUTED":
        return "verify_task"
    return "recover_or_stop"


def route_verify_task(state: FixedWorkflowState) -> str:
    action = state.get("routing_action")
    if action in ("VERIFIED_SUCCESS", "AMBIGUOUS"):
        return "save_checkpoint"
    return "recover_or_stop"


def route_recover_or_stop(state: FixedWorkflowState) -> str:
    action = state.get("routing_action")
    if action == "RETRY":
        return "save_checkpoint"
    elif action == "REPLAN":
        return "replan"
    return "finish"


# ==============================================================================
# Fixed Graph Construction & Compilation Factory
# ==============================================================================
def build_fixed_workflow_graph() -> StateGraph:
    """Builds the single, constant LangGraph StateGraph topology for all BizCrew workflows."""
    builder = StateGraph(FixedWorkflowState)

    # 1. Add all 12 fixed nodes
    builder.add_node("load_state", node_load_state)
    builder.add_node("select_ready_task", node_select_ready_task)
    builder.add_node("check_approval", node_check_approval)
    builder.add_node("await_approval", node_await_approval)
    builder.add_node("verify_approval", node_verify_approval)
    builder.add_node("execute_task", node_execute_task)
    builder.add_node("verify_task", node_verify_task)
    builder.add_node("save_checkpoint", node_save_checkpoint)
    builder.add_node("recover_or_stop", node_recover_or_stop)
    builder.add_node("replan", node_replan)
    builder.add_node("final_verify", node_final_verify)
    builder.add_node("finish", node_finish)

    # 2. Add fixed edges and conditional routers
    builder.add_edge(START, "load_state")

    builder.add_conditional_edges(
        "load_state",
        route_load_state,
        {"finish": "finish", "select_ready_task": "select_ready_task"}
    )

    builder.add_conditional_edges(
        "select_ready_task",
        route_select_ready_task,
        {
            "check_approval": "check_approval",
            "final_verify": "final_verify",
            "await_approval": "await_approval",
            "finish": "finish"
        }
    )

    builder.add_conditional_edges(
        "check_approval",
        route_check_approval,
        {
            "execute_task": "execute_task",
            "verify_approval": "verify_approval",
            "await_approval": "await_approval",
            "finish": "finish"
        }
    )

    builder.add_edge("await_approval", "verify_approval")

    builder.add_conditional_edges(
        "verify_approval",
        route_verify_approval,
        {
            "execute_task": "execute_task",
            "finish": "finish",
            "recover_or_stop": "recover_or_stop"
        }
    )

    builder.add_conditional_edges(
        "execute_task",
        route_execute_task,
        {
            "verify_task": "verify_task",
            "recover_or_stop": "recover_or_stop"
        }
    )

    builder.add_conditional_edges(
        "verify_task",
        route_verify_task,
        {
            "save_checkpoint": "save_checkpoint",
            "recover_or_stop": "recover_or_stop"
        }
    )

    # Monotonic loop back to task selection
    builder.add_edge("save_checkpoint", "select_ready_task")

    builder.add_conditional_edges(
        "recover_or_stop",
        route_recover_or_stop,
        {
            "save_checkpoint": "save_checkpoint",
            "replan": "replan",
            "finish": "finish"
        }
    )

    builder.add_edge("replan", "save_checkpoint")
    builder.add_edge("final_verify", "finish")
    builder.add_edge("finish", END)

    return builder


def get_psycopg_conn_string() -> str:
    url = settings.DATABASE_URL
    if "+psycopg2" in url:
        return url.replace("+psycopg2", "")
    return url


def get_default_checkpointer() -> BaseCheckpointSaver:
    """Returns persistent PostgreSQL checkpointer for production, with SQLite fallback."""
    try:
        import psycopg
        from psycopg.rows import dict_row
        from langgraph.checkpoint.postgres import PostgresSaver
        conn = psycopg.connect(get_psycopg_conn_string(), autocommit=True, prepare_threshold=0, row_factory=dict_row)
        saver = PostgresSaver(conn)
        saver.setup()
        return saver
    except Exception as e:
        logger.warning(f"PostgresSaver connection failed ({e}), falling back to SqliteSaver.")
        import sqlite3
        from langgraph.checkpoint.sqlite import SqliteSaver
        conn = sqlite3.connect("bizcrew_checkpoints.sqlite", check_same_thread=False)
        saver = SqliteSaver(conn)
        saver.setup()
        return saver


_COMPILED_GRAPH_CACHE: Dict[int, Any] = {}


def get_compiled_fixed_graph(checkpointer: Optional[BaseCheckpointSaver] = None):
    """
    Returns the single, compiled, fixed LangGraph StateGraph.
    Compiles ONCE per checkpointer instance.
    All workflows execute through this same fixed graph topology.
    """
    cp = checkpointer or get_default_checkpointer()
    cp_key = id(cp)
    if cp_key not in _COMPILED_GRAPH_CACHE:
        builder = build_fixed_workflow_graph()
        _COMPILED_GRAPH_CACHE[cp_key] = builder.compile(checkpointer=cp)
    return _COMPILED_GRAPH_CACHE[cp_key]

