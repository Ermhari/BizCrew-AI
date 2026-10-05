import uuid
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from backend.app.core.tenant import TenantContext
from backend.app.db.repositories.approval_repo import ApprovalRepository
from backend.app.core.logging import get_logger

from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.db.models.core import WorkflowTaskDependency
from backend.app.audit.audit_service import AuditService
from sqlalchemy import select, and_

logger = get_logger("ApprovalService")


class ApprovalService:
    @staticmethod
    def approve_request(
        approval_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session,
        reason: Optional[str] = "Operator approved"
    ) -> Dict[str, Any]:
        repo = ApprovalRepository(db, tenant_context)
        approval = repo.decide_approval(approval_id, decision="APPROVED", decision_reason=reason)
        if not approval:
            raise KeyError(f"Approval request {approval_id} not found.")

        binding = repo.get_binding_by_approval_id(approval_id)
        return {
            "approval_id": str(approval.approval_id),
            "status": approval.status,
            "workflow_id": str(approval.workflow_id),
            "task_id": approval.task_id,
            "decision": approval.status,
            "approved_ref": str(approval.approval_id)
        }

    @staticmethod
    def deny_request(
        approval_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session,
        reason: Optional[str] = "Operator denied"
    ) -> Dict[str, Any]:
        repo = ApprovalRepository(db, tenant_context)
        approval = repo.decide_approval(approval_id, decision="DENIED", decision_reason=reason)
        if not approval:
            raise KeyError(f"Approval request {approval_id} not found.")

        wf_repo = WorkflowRepository(db, tenant_context)
        workflow_id = approval.workflow_id
        task_id = approval.task_id

        # Update current task to DENIED
        wf_repo.update_task_status(workflow_id, task_id, "DENIED", error_message=reason)

        # Mark all dependent downstream tasks as BLOCKED
        dep_stmt = select(WorkflowTaskDependency).where(
            and_(
                WorkflowTaskDependency.workflow_id == workflow_id,
                WorkflowTaskDependency.business_id == tenant_context.business_id
            )
        )
        deps = list(db.scalars(dep_stmt).all())
        blocked_tasks = set()
        queue = [task_id]
        while queue:
            curr = queue.pop(0)
            for d in deps:
                if d.depends_on_task_id == curr and d.task_id not in blocked_tasks:
                    blocked_tasks.add(d.task_id)
                    queue.append(d.task_id)

        for b_tid in blocked_tasks:
            wf_repo.update_task_status(workflow_id, b_tid, "BLOCKED", error_message=f"Blocked due to denial of upstream task '{task_id}'")

        # Set workflow status to CANCELLED (Never FAILED for explicit owner denial)
        wf_repo.update_workflow_status(workflow_id, "CANCELLED")

        AuditService.log_event(
            workflow_id=workflow_id,
            event_type="APPROVAL_DENIED",
            actor="operator",
            payload={"task_id": task_id, "reason": reason, "blocked_downstream": list(blocked_tasks)},
            tenant_context=tenant_context,
            db=db
        )

        return {
            "approval_id": str(approval.approval_id),
            "status": approval.status,
            "workflow_id": str(approval.workflow_id),
            "task_id": approval.task_id,
            "decision": approval.status
        }

    @staticmethod
    def sweep_expired_approvals(
        tenant_context: TenantContext,
        db: Session
    ) -> List[Dict[str, Any]]:
        """Wakeup / sweep mechanism to prevent approvals from remaining indefinitely WAITING_APPROVAL."""
        repo = ApprovalRepository(db, tenant_context)
        wf_repo = WorkflowRepository(db, tenant_context)
        expired_list = repo.sweep_expired_approvals()
        results = []
        for app in expired_list:
            wf_repo.update_task_status(app.workflow_id, app.task_id, "EXPIRED", error_message="Approval expired")
            results.append({
                "approval_id": str(app.approval_id),
                "workflow_id": str(app.workflow_id),
                "task_id": app.task_id,
                "status": "EXPIRED"
            })
            AuditService.log_event(
                workflow_id=app.workflow_id,
                event_type="APPROVAL_EXPIRED",
                actor="approval_gate",
                payload={"task_id": app.task_id, "approval_id": str(app.approval_id)},
                tenant_context=tenant_context,
                db=db
            )
        return results

