import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select, and_

from backend.app.api.deps import get_db, get_tenant_context
from backend.app.core.tenant import TenantContext
from backend.app.approval.approval_service import ApprovalService
from backend.app.db.repositories.approval_repo import ApprovalRepository
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.db.models.core import Approval, ApprovalBinding, WorkflowTask, Workflow
from backend.app.orchestration.orchestrator import Orchestrator
from backend.app.core.logging import get_logger

logger = get_logger("ApprovalsRoute")

router = APIRouter(prefix="/approvals", tags=["Approvals"])
orchestrator = Orchestrator()


class DecisionRequest(BaseModel):
    reason: Optional[str] = None
    resume_workflow: Optional[bool] = True


class ApprovalItemResponse(BaseModel):
    id: str
    approval_id: str
    workflow_id: str
    task_id: str
    business_id: str
    title: str
    description: str
    action_type: str
    action_label: str
    capability_id: str
    channel: Optional[str] = None
    content_hash: str
    recipient_hash: Optional[str] = None
    preview_data: Optional[Dict[str, Any]] = None
    status: str
    expires_at: Optional[str] = None
    is_consumed: bool = False


@router.get("", response_model=List[ApprovalItemResponse])
def list_approvals(
    status_filter: Optional[str] = None,
    limit: int = 50,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    """Returns list of approval requests scoped to the authenticated tenant."""
    # First, run sweep to expire any timed out approvals
    try:
        ApprovalService.sweep_expired_approvals(tenant, db)
    except Exception as e:
        logger.warning(f"Sweep expired approvals failed: {e}")

    stmt = select(Approval).where(Approval.business_id == tenant.business_id)
    if status_filter:
        stmt = stmt.where(Approval.status == status_filter)
    stmt = stmt.order_by(Approval.created_at.desc()).limit(limit)
    approvals = db.execute(stmt).scalars().all()

    results = []
    wf_repo = WorkflowRepository(db, tenant)

    for appr in approvals:
        binding_stmt = select(ApprovalBinding).where(
            and_(
                ApprovalBinding.approval_id == appr.approval_id,
                ApprovalBinding.business_id == tenant.business_id
            )
        )
        binding = db.execute(binding_stmt).scalars().first()

        task = wf_repo.get_task(appr.workflow_id, appr.task_id)
        action_cls = task.action_class if task else "send"
        cap_id = binding.capability_id if binding else (task.capability_id if task else "consequential_action")
        input_params = task.input_parameters if task else {}

        # Derive clean wording title
        if cap_id == "send_message_batch":
            title = "Send Customer Message Broadcast"
            desc = f"Dispatches targeted outreach via {binding.channel if binding else 'direct channel'}"
        elif cap_id == "place_supplier_order":
            title = "Authorize Supplier Purchase Order"
            desc = "Authorizes inventory replenishment order with verified supplier"
        else:
            title = f"Authorize {cap_id.replace('_', ' ').title()}"
            desc = f"Requires confirmation before executing {action_cls} action"

        preview = {}
        if "template_body" in input_params:
            preview["message"] = input_params.get("template_body")
        if "supplier_orders" in input_params:
            preview["orders"] = input_params.get("supplier_orders")
        if "max_authorized_amount" in input_params:
            preview["max_authorized_amount"] = input_params.get("max_authorized_amount")

        results.append(
            ApprovalItemResponse(
                id=str(appr.approval_id),
                approval_id=str(appr.approval_id),
                workflow_id=str(appr.workflow_id),
                task_id=appr.task_id,
                business_id=str(tenant.business_id),
                title=title,
                description=desc,
                action_type=action_cls,
                action_label=action_cls.upper(),
                capability_id=cap_id,
                channel=binding.channel if binding else "direct",
                content_hash=binding.content_hash if binding else "",
                recipient_hash=binding.recipient_list_hash if binding else None,
                preview_data=preview,
                status=appr.status.lower(),
                expires_at=appr.expires_at.isoformat() if appr.expires_at else None,
                is_consumed=binding.is_consumed if binding else False
            )
        )

    return results


@router.get("/{approval_id}")
def get_approval(
    approval_id: uuid.UUID,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    """Returns detailed approval request with exact cryptographic content hash and preview."""
    repo = ApprovalRepository(db, tenant)
    appr = repo.get_approval(approval_id)
    if not appr:
        raise HTTPException(status_code=404, detail="Approval request not found")

    binding = repo.get_binding_by_approval_id(approval_id)
    wf_repo = WorkflowRepository(db, tenant)
    task = wf_repo.get_task(appr.workflow_id, appr.task_id)

    input_params = task.input_parameters if task else {}

    return {
        "approval_id": str(appr.approval_id),
        "workflow_id": str(appr.workflow_id),
        "task_id": appr.task_id,
        "status": appr.status,
        "action_class": task.action_class if task else "unknown",
        "capability_id": binding.capability_id if binding else (task.capability_id if task else "unknown"),
        "expires_at": appr.expires_at.isoformat() if appr.expires_at else None,
        "binding": {
            "channel": binding.channel if binding else None,
            "content_hash": binding.content_hash if binding else None,
            "recipient_list_hash": binding.recipient_list_hash if binding else None,
            "single_use_nonce": binding.single_use_nonce if binding else None,
            "is_consumed": binding.is_consumed if binding else False
        } if binding else None,
        "content_details": {
            "inputs": input_params,
            "exact_hashed_content": input_params.get("template_body") or str(input_params),
            "recipient_count": len(input_params.get("customer_ids", [])) or input_params.get("recipient_count")
        }
    }


@router.post("/{approval_id}/approve")
def approve_request(
    approval_id: uuid.UUID,
    payload: Optional[DecisionRequest] = None,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    try:
        reason = payload.reason if payload and payload.reason else "Operator approved"
        res = ApprovalService.approve_request(
            approval_id=approval_id,
            tenant_context=tenant,
            db=db,
            reason=reason
        )

        wf_id = uuid.UUID(res["workflow_id"])
        task_id = res["task_id"]

        # Automatically resume the workflow if requested
        if payload is None or payload.resume_workflow:
            try:
                resume_res = orchestrator.resume_workflow(
                    workflow_id=wf_id,
                    approved_tokens={task_id: str(approval_id)},
                    tenant_context=tenant,
                    db=db
                )
                res["resumed_workflow"] = resume_res
                res["workflow_status"] = resume_res.get("status")
            except Exception as resume_err:
                logger.error(f"Failed to auto-resume workflow after approval: {resume_err}")
                res["resume_error"] = str(resume_err)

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
        reason = payload.reason if payload and payload.reason else "Operator denied"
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
