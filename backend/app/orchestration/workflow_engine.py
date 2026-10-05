import re
import uuid
from typing import Dict, Any, List, Optional, Set
from sqlalchemy.orm import Session
from sqlalchemy import select, and_

from backend.app.core.tenant import TenantContext
from backend.app.registries.registry_engine import get_registry_engine
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.db.models.core import WorkflowTask, WorkflowTaskDependency, WorkflowOutput
from backend.app.agents.agent_factory import get_agent
from backend.app.approval.approval_gate import ApprovalGate, ApprovalSecurityError
from backend.app.recovery.idempotency import IdempotencyService
from backend.app.recovery.reconciliation import ReconciliationService
from backend.app.recovery.retry_engine import RetryEngine
from backend.app.verification.verification_engine import VerificationEngine
from backend.app.audit.audit_service import AuditService
from backend.app.core.logging import get_logger

logger = get_logger("WorkflowEngine")

REF_PATTERN = re.compile(r"^\$([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)$")
EMBEDDED_REF_PATTERN = re.compile(r"\$([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)")


class WorkflowEngineError(Exception):
    pass


class WorkflowEngine:
    VALID_WORKFLOW_TRANSITIONS = {
        "CREATED": {"PLANNING", "CANCELLED"},
        "PLANNING": {"VALIDATING", "FAILED", "CANCELLED"},
        "VALIDATING": {"READY", "NEEDS_CLARIFICATION", "BLOCKED", "FAILED", "CANCELLED"},
        "READY": {"RUNNING", "CANCELLED"},
        "RUNNING": {"WAITING_APPROVAL", "VERIFYING", "COMPLETED", "FAILED", "PARTIAL", "CANCELLED"},
        "WAITING_APPROVAL": {"RUNNING", "FAILED", "CANCELLED"},
        "VERIFYING": {"COMPLETED", "PARTIAL", "FAILED"},
        "COMPLETED": set(),
        "FAILED": set(),
        "PARTIAL": set(),
        "BLOCKED": set(),
        "NEEDS_CLARIFICATION": set(),
        "CANCELLED": set()
    }

    VALID_TASK_TRANSITIONS = {
        "PENDING": {"READY", "WAITING_APPROVAL", "SKIPPED", "CANCELLED"},
        "READY": {"RUNNING", "WAITING_APPROVAL", "CANCELLED"},
        "WAITING_APPROVAL": {"READY", "RUNNING", "BLOCKED", "CANCELLED", "DENIED", "EXPIRED"},
        "RUNNING": {"COMPLETED", "FAILED", "RETRYING", "WAITING_APPROVAL", "CANCELLED", "PENDING_UNVERIFIED"},
        "RETRYING": {"RUNNING", "FAILED", "BLOCKED", "CANCELLED"},
        "COMPLETED": set(),
        "FAILED": set(),
        "BLOCKED": set(),
        "SKIPPED": set(),
        "CANCELLED": set(),
        "DENIED": set(),
        "EXPIRED": set(),
        "PENDING_UNVERIFIED": set()
    }

    def __init__(self):
        self.registry = get_registry_engine()
        self.approval_gate = ApprovalGate()
        self.verification_engine = VerificationEngine()

    @classmethod
    def validate_workflow_transition(cls, current_status: str, new_status: str):
        allowed = cls.VALID_WORKFLOW_TRANSITIONS.get(current_status, set())
        if new_status not in allowed:
            raise WorkflowEngineError(
                f"Invalid workflow state transition: '{current_status}' -> '{new_status}'. Allowed: {allowed}"
            )

    @classmethod
    def validate_task_transition(cls, current_status: str, new_status: str):
        allowed = cls.VALID_TASK_TRANSITIONS.get(current_status, set())
        if new_status not in allowed:
            raise WorkflowEngineError(
                f"Invalid task state transition: '{current_status}' -> '{new_status}'. Allowed: {allowed}"
            )

    @staticmethod
    def resolve_references(item: Any, memory: Dict[str, Dict[str, Any]]) -> Any:
        """Recursively resolves dynamic references formatted as $tX.field from workflow memory."""
        if isinstance(item, str):
            match = REF_PATTERN.match(item.strip())
            if match:
                ref_task, ref_field = match.group(1), match.group(2)
                if ref_task in memory and ref_field in memory[ref_task]:
                    return memory[ref_task][ref_field]
                raise WorkflowEngineError(
                    f"Unresolved reference '{item}'. Available outputs for task '{ref_task}': {list(memory.get(ref_task, {}).keys())}"
                )
            if EMBEDDED_REF_PATTERN.search(item):
                def replace_ref(m):
                    r_task, r_field = m.group(1), m.group(2)
                    if r_task in memory and r_field in memory[r_task]:
                        return str(memory[r_task][r_field])
                    return m.group(0)
                return EMBEDDED_REF_PATTERN.sub(replace_ref, item)
            return item
        elif isinstance(item, dict):
            return {k: WorkflowEngine.resolve_references(v, memory) for k, v in item.items()}
        elif isinstance(item, list):
            return [WorkflowEngine.resolve_references(elem, memory) for elem in item]
        return item

    def run_executable_tasks(
        self,
        workflow_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session,
        approved_tokens: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Executes ready tasks in topological dependency order.
        Pauses and returns if any task enters WAITING_APPROVAL.
        """
        wf_repo = WorkflowRepository(db, tenant_context)
        workflow = wf_repo.get_workflow(workflow_id)
        if not workflow:
            raise KeyError(f"Workflow '{workflow_id}' not found.")

        # Load all tasks and dependencies
        tasks = wf_repo.get_tasks(workflow_id)
        task_map = {t.task_id: t for t in tasks}

        dep_stmt = select(WorkflowTaskDependency).where(
            and_(
                WorkflowTaskDependency.workflow_id == workflow_id,
                WorkflowTaskDependency.business_id == tenant_context.business_id
            )
        )
        deps = db.scalars(dep_stmt).all()
        dep_graph: Dict[str, Set[str]] = {t.task_id: set() for t in tasks}
        for d in deps:
            dep_graph[d.task_id].add(d.depends_on_task_id)

        # Load current memory outputs
        memory = wf_repo.get_task_outputs(workflow_id)

        latest_cp = wf_repo.get_latest_checkpoint(workflow_id)
        step_counter = (latest_cp.step_number + 1) if latest_cp else 1
        workflow_total_retries = 0


        while True:
            # Find tasks that are ready to run:
            # All dependencies are COMPLETED, and task status is PENDING, READY, RETRYING,
            # or WAITING_APPROVAL if an approved token is provided.
            ready_tasks = [
                t for t in tasks
                if (
                    t.status in ("PENDING", "READY", "RETRYING")
                    or (t.status == "WAITING_APPROVAL" and approved_tokens and t.task_id in approved_tokens)
                )
                and all(task_map[d].status == "COMPLETED" for d in dep_graph[t.task_id])
            ]


            if not ready_tasks:
                break

            for task in ready_tasks:
                task_id = task.task_id
                cap_id = task.capability_id

                # 1. Resolve references in inputs using workflow memory
                try:
                    resolved_inputs = self.resolve_references(task.input_parameters, memory)
                except Exception as e:
                    task.status = "FAILED"
                    task.error_message = str(e)
                    db.commit()
                    wf_repo.update_workflow_status(workflow_id, "FAILED")
                    AuditService.log_event(
                        workflow_id=workflow_id,
                        event_type="TASK_FAILED",
                        actor="workflow_engine",
                        payload={"task_id": task_id, "error": str(e)},
                        tenant_context=tenant_context,
                        db=db,
                        step=step_counter
                    )
                    return {"status": "FAILED", "error": str(e), "failed_task": task_id}

                # 2. Check Approval Gate
                needs_approval = self.approval_gate.requires_approval(cap_id)
                if needs_approval:
                    token = (approved_tokens or {}).get(task_id) or task.approved_ref
                    if not token:
                        # Create approval request if not already present
                        binding = self.approval_gate.create_approval_request(
                            workflow_id=workflow_id,
                            task_id=task_id,
                            capability_id=cap_id,
                            inputs=resolved_inputs,
                            tenant_context=tenant_context,
                            db=db,
                            channel=resolved_inputs.get("channel", "email")
                        )
                        task.status = "WAITING_APPROVAL"
                        db.commit()
                        wf_repo.update_workflow_status(workflow_id, "WAITING_APPROVAL")

                        AuditService.log_event(
                            workflow_id=workflow_id,
                            event_type="APPROVAL_REQUESTED",
                            actor="approval_gate",
                            payload={
                                "task_id": task_id,
                                "capability_id": cap_id,
                                "approval_id": str(binding.approval_id)
                            },
                            tenant_context=tenant_context,
                            db=db,
                            step=step_counter
                        )

                        return {
                            "status": "WAITING_APPROVAL",
                            "workflow_id": str(workflow_id),
                            "pending_task": task_id,
                            "approval_id": str(binding.approval_id),
                            "action_class": task.action_class
                        }

                    # Verify and consume the approval token
                    try:
                        self.approval_gate.verify_and_consume_approval(
                            workflow_id=workflow_id,
                            task_id=task_id,
                            capability_id=cap_id,
                            current_inputs=resolved_inputs,
                            approval_id=uuid.UUID(token),
                            tenant_context=tenant_context,
                            db=db
                        )
                        task.approved_ref = token
                    except ApprovalSecurityError as ase:
                        task.status = "BLOCKED"
                        task.error_message = f"Security gate violation: {str(ase)}"
                        db.commit()
                        wf_repo.update_workflow_status(workflow_id, "FAILED")
                        return {"status": "FAILED", "error": str(ase), "task_id": task_id}

                # 3. Execute Task with bounded retries & idempotency
                task.status = "RUNNING"
                db.commit()

                AuditService.log_event(
                    workflow_id=workflow_id,
                    event_type="TASK_STARTED",
                    actor=task.agent_id,
                    payload={"task_id": task_id, "capability_id": cap_id},
                    tenant_context=tenant_context,
                    db=db,
                    step=step_counter
                )

                # Check Idempotency / Reconciliation
                is_side_effecting = task.action_class in ("send", "money", "modify")
                idempotency_key = None
                if is_side_effecting:
                    idempotency_key = IdempotencyService.build_action_key(workflow_id, task_id, resolved_inputs)
                    already_exec, prior_status, prior_payload = ReconciliationService.check_prior_execution(
                        idempotency_key, tenant_context, db
                    )
                    if already_exec:
                        # Recovered without duplicate side-effect!
                        task_output = prior_payload or {"status": prior_status}
                        task.status = "COMPLETED"
                        db.commit()
                        self._record_task_outputs(workflow_id, task_id, cap_id, task_output, memory, wf_repo)
                        continue

                    # Phase 1: Record Intent
                    IdempotencyService.record_intent(
                        workflow_id=workflow_id,
                        task_id=task_id,
                        idempotency_key=idempotency_key,
                        operation_type=cap_id,
                        tenant_context=tenant_context,
                        db=db
                    )

                # Execute with Agent
                agent = get_agent(task.agent_id)
                allowed_tools = self.registry.resolve_tools_for_capability(cap_id)
                tool_to_use = allowed_tools[0]

                success = False
                task_output = {}
                while not success:
                    try:
                        task_output = agent.execute(
                            capability=cap_id,
                            inputs=resolved_inputs,
                            tool_name=tool_to_use,
                            tenant_context=tenant_context,
                            task_id=task_id,
                            workflow_id=str(workflow_id),
                            db_session=db
                        )
                        success = True
                    except Exception as exc:
                        error_cat = RetryEngine.categorize_error(exc)
                        if RetryEngine.can_retry(error_cat, task.retry_count, workflow_total_retries):
                            task.retry_count += 1
                            workflow_total_retries += 1
                            task.status = "RETRYING"
                            db.commit()
                            RetryEngine.apply_backoff(task.retry_count)
                            AuditService.log_event(
                                workflow_id=workflow_id,
                                event_type="RETRY_ATTEMPTED",
                                actor=task.agent_id,
                                payload={"task_id": task_id, "attempt": task.retry_count, "error": str(exc)},
                                tenant_context=tenant_context,
                                db=db,
                                step=step_counter
                            )
                        else:
                            # Retries exhausted
                            task.status = "FAILED"
                            task.error_message = str(exc)
                            db.commit()
                            wf_repo.update_workflow_status(workflow_id, "FAILED")
                            return {"status": "FAILED", "error": str(exc), "task_id": task_id}

                # Phase 3: Record Outcome for side-effecting tasks
                if is_side_effecting and idempotency_key:
                    IdempotencyService.record_outcome(
                        idempotency_key=idempotency_key,
                        tool_id=tool_to_use,
                        dispatch_status="DELIVERED",
                        tenant_context=tenant_context,
                        db=db,
                        response_payload=task_output
                    )

                # 4. Independent Verification
                verif_res = self.verification_engine.verify_task_outcome(
                    workflow_id=workflow_id,
                    task_id=task_id,
                    capability_id=cap_id,
                    inputs=resolved_inputs,
                    output=task_output,
                    tenant_context=tenant_context,
                    db=db
                )

                if verif_res.status == "VERIFIED_FAILURE":
                    task.status = "FAILED"
                    task.error_message = f"Independent verification failure: {verif_res.discrepancy_details}"
                    db.commit()
                    wf_repo.update_workflow_status(workflow_id, "FAILED")
                    return {
                        "status": "FAILED",
                        "error": "Independent verification failure",
                        "task_id": task_id,
                        "discrepancy": verif_res.discrepancy_details
                    }

                # 5. Mark COMPLETED and record outputs
                task.status = "COMPLETED"
                db.commit()
                self._record_task_outputs(workflow_id, task_id, cap_id, task_output, memory, wf_repo)

                # Save Checkpoint
                wf_repo.save_checkpoint(
                    workflow_id=workflow_id,
                    step_number=step_counter,
                    last_completed_task_id=task_id,
                    snapshot_state={"memory": memory, "completed_tasks": [t.task_id for t in tasks if t.status == "COMPLETED"]}
                )

                AuditService.log_event(
                    workflow_id=workflow_id,
                    event_type="TASK_COMPLETED",
                    actor=task.agent_id,
                    payload={"task_id": task_id, "verification_status": verif_res.status},
                    tenant_context=tenant_context,
                    db=db,
                    step=step_counter
                )
                step_counter += 1

        # Check if all tasks completed
        all_completed = all(t.status == "COMPLETED" for t in tasks)
        if all_completed:
            wf_repo.update_workflow_status(workflow_id, "COMPLETED")
            AuditService.log_event(
                workflow_id=workflow_id,
                event_type="WORKFLOW_COMPLETED",
                actor="workflow_engine",
                payload={"total_tasks": len(tasks)},
                tenant_context=tenant_context,
                db=db,
                step=step_counter
            )
            return {
                "status": "COMPLETED",
                "workflow_id": str(workflow_id),
                "outputs": memory
            }

        return {"status": workflow.status, "workflow_id": str(workflow_id)}

    def _record_task_outputs(
        self,
        workflow_id: uuid.UUID,
        task_id: str,
        capability_id: str,
        output: Dict[str, Any],
        memory: Dict[str, Dict[str, Any]],
        wf_repo: WorkflowRepository
    ):
        if task_id not in memory:
            memory[task_id] = {}
        for field, val in output.items():
            memory[task_id][field] = val
            cnt = len(val) if isinstance(val, (list, dict)) else None
            wf_repo.record_task_output(workflow_id, task_id, field, val, cnt)
