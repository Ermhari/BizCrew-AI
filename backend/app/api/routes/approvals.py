import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_tenant_context
from backend.app.core.tenant import TenantContext
from backend.app.approval.approval_service import ApprovalService
from backend.app.db.repositories.approval_repo import ApprovalRepository

router = APIRouter(prefix="/approvals", tags=["Approvals"])


class DecisionRequest(BaseModel):
    reason: Optional[str] = None


@router.post("/{approval_id}/approve")
def approve_request(
    approval_id: uuid.UUID,
    payload: Optional[DecisionRequest] = None,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    try:
        reason = payload.reason if payload else "Operator approved"
        res = ApprovalService.approve_request(
            approval_id=approval_id,
            tenant_context=tenant,
            db=db,
            reason=reason
        )
        return res
    except KeyError as ke:
        raise HTTPException(status_code=404, detail=str(ke))
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@router.post("/{approval_id}/deny")
def deny_request(
    approval_id: uuid.UUID,
    payload: Optional[DecisionRequest] = None,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    try:
        reason = payload.reason if payload else "Operator denied"
        res = ApprovalService.deny_request(
            approval_id=approval_id,
            tenant_context=tenant,
            db=db,
            reason=reason
        )
        return res
    except KeyError as ke:
        raise HTTPException(status_code=404, detail=str(ke))
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@router.get("/{approval_id}")
def get_approval(
    approval_id: uuid.UUID,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    repo = ApprovalRepository(db, tenant)
    appr = repo.get_approval(approval_id)
    if not appr:
        raise HTTPException(status_code=404, detail="Approval request not found")
    
    binding = repo.get_binding_by_approval_id(approval_id)
    return {
        "approval_id": str(appr.approval_id),
        "workflow_id": str(appr.workflow_id),
        "task_id": appr.task_id,
        "status": appr.status,
        "expires_at": appr.expires_at.isoformat() if appr.expires_at else None,
        "binding": {
            "channel": binding.channel if binding else None,
            "content_hash": binding.content_hash if binding else None,
            "is_consumed": binding.is_consumed if binding else False
        } if binding else None
    }
