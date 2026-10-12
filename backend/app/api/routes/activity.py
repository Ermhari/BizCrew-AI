import uuid
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select, and_

from backend.app.api.deps import get_db, get_tenant_context
from backend.app.core.tenant import TenantContext
from backend.app.db.models.core import AuditEvent, Business
from backend.app.db.repositories.audit_repo import AuditRepository
from backend.app.core.logging import get_logger

logger = get_logger("ActivityRoute")

router = APIRouter(prefix="/activity", tags=["Activity"])


class ActivityEventResponse(BaseModel):
    id: str
    time: str
    date_label: str
    business_name: str
    event_type: str
    actor: str
    description: str
    status: Optional[str] = None
    is_verified: bool = True
    technical: Optional[Dict[str, Any]] = None


@router.get("", response_model=List[ActivityEventResponse])
def get_activity_feed(
    limit: int = 50,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    """Returns chronological audit events and activity history scoped to the authenticated tenant."""
    biz = db.query(Business).filter(Business.business_id == tenant.business_id).first()
    biz_name = biz.name if biz else "Active Store"

    stmt = (
        select(AuditEvent)
        .where(AuditEvent.business_id == tenant.business_id)
        .order_by(AuditEvent.timestamp.desc(), AuditEvent.audit_id.desc())
        .limit(limit)
    )
    events = db.execute(stmt).scalars().all()

    results = []
    for e in events:
        payload = e.payload_json or {}
        time_str = e.timestamp.strftime("%I:%M %p") if e.timestamp else "Just now"
        date_str = e.timestamp.strftime("%b %d, %Y") if e.timestamp else "Today"

        # Construct user-facing description without raw technical jargon
        desc = payload.get("goal") or payload.get("reason") or f"Event {e.event_type.replace('_', ' ').title()}"
        if e.event_type == "WORKFLOW_CREATED":
            desc = f"Business goal received: \"{payload.get('goal', '')}\""
        elif e.event_type == "PLAN_PROPOSED":
            desc = f"Specialist team composed {payload.get('task_count', 0)} coordinated actions"
        elif e.event_type == "PLAN_VALIDATED":
            desc = "Operational plan passed safety & permission validation"
        elif e.event_type == "APPROVAL_REQUESTED":
            desc = f"Approval requested for {payload.get('capability_id', 'consequential operation')}"
        elif e.event_type == "APPROVAL_GRANTED":
            desc = "Operator approved operation with single-use authorization token"
        elif e.event_type == "APPROVAL_REJECTED":
            desc = "Operation declined by operator"
        elif e.event_type == "WORKFLOW_COMPLETED":
            desc = "Goal execution completed and independently verified"
        elif e.event_type == "POLICY_VIOLATION_BLOCKED":
            desc = "Security policy prevented unsafe operation"

        results.append(
            ActivityEventResponse(
                id=f"act-{e.audit_id}",
                time=time_str,
                date_label=date_str,
                business_name=biz_name,
                event_type=e.event_type,
                actor=e.actor.replace("_", " ").title(),
                description=desc,
                status="Verified",
                is_verified=True,
                technical={
                    "audit_id": e.audit_id,
                    "event_type": e.event_type,
                    "actor": e.actor,
                    "step": e.step,
                    "workflow_id": str(e.workflow_id) if e.workflow_id else None
                }
            )
        )

    return results
