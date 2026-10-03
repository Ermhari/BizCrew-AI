import uuid
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_tenant_context
from backend.app.core.tenant import TenantContext
from backend.app.orchestration.orchestrator import Orchestrator
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.audit.audit_service import AuditService

router = APIRouter(prefix="/workflows", tags=["Workflows"])
orchestrator = Orchestrator()


class CreateWorkflowRequest(BaseModel):
    goal: str


class ResumeWorkflowRequest(BaseModel):
    approved_tokens: Dict[str, str]


@router.post("", status_code=status.HTTP_201_CREATED)
def submit_workflow(
    payload: CreateWorkflowRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    try:
        result = orchestrator.submit_goal(
            goal=payload.goal,
            tenant_context=tenant,
            db=db
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{workflow_id}")
def get_workflow(
    workflow_id: uuid.UUID,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    repo = WorkflowRepository(db, tenant)
    wf = repo.get_workflow(workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    outputs = repo.get_task_outputs(workflow_id)
    return {
        "workflow_id": str(wf.workflow_id),
        "status": wf.status,
        "goal": wf.natural_language_goal,
        "structured_goal": wf.structured_goal,
        "created_at": wf.created_at.isoformat() if wf.created_at else None,
        "completed_at": wf.completed_at.isoformat() if wf.completed_at else None,
        "outputs": outputs
    }


@router.get("/{workflow_id}/tasks")
def get_workflow_tasks(
    workflow_id: uuid.UUID,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    repo = WorkflowRepository(db, tenant)
    wf = repo.get_workflow(workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")

    tasks = repo.get_tasks(workflow_id)
    return [
        {
            "task_id": t.task_id,
            "capability_id": t.capability_id,
            "agent_id": t.agent_id,
            "action_class": t.action_class,
            "status": t.status,
            "retry_count": t.retry_count,
            "error_message": t.error_message,
            "approved_ref": t.approved_ref
        }
        for t in tasks
    ]


@router.post("/{workflow_id}/resume")
def resume_workflow(
    workflow_id: uuid.UUID,
    payload: ResumeWorkflowRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    try:
        result = orchestrator.resume_workflow(
            workflow_id=workflow_id,
            approved_tokens=payload.approved_tokens,
            tenant_context=tenant,
            db=db
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{workflow_id}/audit")
def get_workflow_audit(
    workflow_id: uuid.UUID,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    repo = WorkflowRepository(db, tenant)
    wf = repo.get_workflow(workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")

    trail = AuditService.get_trail(workflow_id, tenant, db)
    return {
        "workflow_id": str(workflow_id),
        "event_count": len(trail),
        "events": trail
    }
