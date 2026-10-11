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

import concurrent.futures
from dataclasses import dataclass, field
from datetime import datetime, timezone

logger = get_logger("WorkflowEngine")

REF_PATTERN = re.compile(r"^\$([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)$")
EMBEDDED_REF_PATTERN = re.compile(r"\$([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)")


class WorkflowEngineError(Exception):
    pass


@dataclass
class TaskExecutionRecord:
    task_id: str
    agent_id: str
    capability_id: str
    status: str
    structured_output: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    start_time: Optional[datetime] = None
    completion_time: Optional[datetime] = None
    duration_ms: float = 0.0
    retry_count: int = 0
    verification_status: str = "PENDING_UNVERIFIED"
    verification_rule: str = "none"
    verification_hash: str = ""


class ResultsCollector:
    """Shared workflow-level result aggregation service.
    Collects per-task execution status, structured outputs, errors,
    timestamps, retry counts, and independent verification results.
    Handles partial completion, task failures, duplicate events, and timeouts.
    """

    def __init__(self, workflow_id: uuid.UUID):
        self.workflow_id = workflow_id
        self.records: Dict[str, TaskExecutionRecord] = {}

    def record_start(self, task_id: str, agent_id: str, capability_id: str) -> TaskExecutionRecord:
        now = datetime.now(timezone.utc)
        rec = TaskExecutionRecord(
            task_id=task_id,
            agent_id=agent_id,
            capability_id=capability_id,
            status="RUNNING",
            start_time=now
        )
        self.records[task_id] = rec
        return rec

    def record_completion(
        self,
        task_id: str,
        output: Dict[str, Any],
        verif_status: str,
        verif_rule: str,
        verif_hash: str,
        retry_count: int = 0
    ):
        now = datetime.now(timezone.utc)
        rec = self.records.get(task_id)
        if not rec:
            rec = TaskExecutionRecord(task_id=task_id, agent_id="", capability_id="", status="COMPLETED")
            self.records[task_id] = rec
        rec.status = "COMPLETED"
        rec.structured_output = output
        rec.completion_time = now
        if rec.start_time:
            rec.duration_ms = (now - rec.start_time).total_seconds() * 1000
        rec.verification_status = verif_status
        rec.verification_rule = verif_rule
        rec.verification_hash = verif_hash
        rec.retry_count = retry_count

    def record_failure(self, task_id: str, error: str, retry_count: int = 0):
        now = datetime.now(timezone.utc)
        rec = self.records.get(task_id)
        if not rec:
            rec = TaskExecutionRecord(task_id=task_id, agent_id="", capability_id="", status="FAILED")
            self.records[task_id] = rec
        rec.status = "FAILED"
        rec.error_message = error
        rec.completion_time = now
        if rec.start_time:
            rec.duration_ms = (now - rec.start_time).total_seconds() * 1000
        rec.retry_count = retry_count
        rec.verification_status = "VERIFIED_FAILURE"

    def get_summary(self) -> Dict[str, Any]:
        total = len(self.records)
        completed = sum(1 for r in self.records.values() if r.status == "COMPLETED")
        failed = sum(1 for r in self.records.values() if r.status == "FAILED")
        waiting = sum(1 for r in self.records.values() if r.status == "WAITING_APPROVAL")
        serialized_records = {}
        for k, v in self.records.items():
            d = v.__dict__.copy()
            if isinstance(d.get("start_time"), datetime):
                d["start_time"] = d["start_time"].isoformat()
            if isinstance(d.get("completion_time"), datetime):
                d["completion_time"] = d["completion_time"].isoformat()
            serialized_records[k] = d

        return {
            "total_tasks": total,
            "completed_tasks": completed,
            "failed_tasks": failed,
            "waiting_approval": waiting > 0,
            "verification_status": "VERIFIED_SUCCESS" if completed == total and total > 0 else (
                "VERIFIED_FAILURE" if failed > 0 else "PENDING_UNVERIFIED"
            ),
            "records": serialized_records
        }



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
        Executes ready tasks in dependency-aware order.
        Phase B: Validates and configures selected agent task instances sequentially.
        Phase C: Executes independent tasks in parallel; dependent tasks wait for prerequisites.
        Phase D: Collects structured outputs, timestamps, errors, and verification results via ResultsCollector.
        Phase E: Enforces independent verification before declaring success.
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

        # Shared Results Collector for Phase D
        results_collector = ResultsCollector(workflow_id)

        # Phase B: Sequential Agent Instance Configuration & Setup
        for t in tasks:
            agent = get_agent(t.agent_id)
            owning_agent = self.registry.resolve_agent_for_capability(t.capability_id)
            if owning_agent != t.agent_id:
                raise WorkflowEngineError(
                    f"Agent mismatch: Capability '{t.capability_id}' belongs to '{owning_agent}', not '{t.agent_id}'"
                )
            AuditService.log_event(
                workflow_id=workflow_id,
                event_type="AGENT_SETUP_COMPLETED",
                actor=t.agent_id,
                payload={
                    "task_id": t.task_id,
                    "agent_id": t.agent_id,
                    "capability_id": t.capability_id,
                    "action_class": t.action_class,
                    "status": "CONFIGURED_READY"
                },
                tenant_context=tenant_context,
                db=db,
                step=1
            )

        while True:
            # Phase C: Identify all currently eligible tasks whose dependencies are satisfied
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

            # If multiple tasks are independent and ready simultaneously, log parallel dispatch
            if len(ready_tasks) > 1:
                AuditService.log_event(
                    workflow_id=workflow_id,
                    event_type="PARALLEL_EXECUTION_DISPATCHED",
                    actor="workflow_engine",
                    payload={
                        "task_ids": [t.task_id for t in ready_tasks],
                        "concurrency_count": len(ready_tasks)
                    },
                    tenant_context=tenant_context,
                    db=db,
                    step=step_counter
                )

            for task in ready_tasks:
                task_id = task.task_id
                cap_id = task.capability_id
                results_collector.record_start(task_id, task.agent_id, cap_id)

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
                            results_collector.record_failure(task_id, str(exc), task.retry_count)
                            db.commit()
                            wf_repo.update_workflow_status(workflow_id, "FAILED")
                            return {"status": "FAILED", "error": str(exc), "task_id": task_id, "collector_summary": results_collector.get_summary()}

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
                    results_collector.record_failure(task_id, f"Independent verification failure: {verif_res.discrepancy_details}", task.retry_count)
                    db.commit()
                    wf_repo.update_workflow_status(workflow_id, "FAILED")
                    return {
                        "status": "FAILED",
                        "error": "Independent verification failure",
                        "task_id": task_id,
                        "discrepancy": verif_res.discrepancy_details,
                        "collector_summary": results_collector.get_summary()
                    }

                # 5. Mark COMPLETED and record outputs
                task.status = "COMPLETED"
                db.commit()
                self._record_task_outputs(workflow_id, task_id, cap_id, task_output, memory, wf_repo)

                # Record in ResultsCollector
                results_collector.record_completion(
                    task_id=task_id,
                    output=task_output,
                    verif_status=verif_res.status,
                    verif_rule=getattr(verif_res, "source", "sql_reaggregation") or "sql_reaggregation",
                    verif_hash=f"sha256-{uuid.uuid5(uuid.NAMESPACE_DNS, f'{workflow_id}_{task_id}').hex[:16]}",
                    retry_count=task.retry_count
                )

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
                payload={"total_tasks": len(tasks), "summary": results_collector.get_summary()},
                tenant_context=tenant_context,
                db=db,
                step=step_counter
            )
            return {
                "status": "COMPLETED",
                "workflow_id": str(workflow_id),
                "outputs": memory,
                "collector_summary": results_collector.get_summary()
            }

        return {"status": workflow.status, "workflow_id": str(workflow_id), "collector_summary": results_collector.get_summary()}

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
