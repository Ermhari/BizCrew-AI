import uuid
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.app.core.tenant import TenantContext
from backend.app.db.repositories.approval_repo import ApprovalRepository
from backend.app.core.logging import get_logger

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

        return {
            "approval_id": str(approval.approval_id),
            "status": approval.status,
            "workflow_id": str(approval.workflow_id),
            "task_id": approval.task_id,
            "decision": approval.status
        }

