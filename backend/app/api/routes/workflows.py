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

from backend.app.orchestration.workflow_graph_formatter import format_workflow_graph
from backend.app.evaluation.task_catalog import get_task_catalog_service

router = APIRouter(prefix="/workflows", tags=["Workflows"])
orchestrator = Orchestrator()


class CreateWorkflowRequest(BaseModel):
    goal: str


class ResumeWorkflowRequest(BaseModel):
    approved_tokens: Dict[str, str]


@router.get("/latest")
def get_latest_workflow(
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    """Returns the most recent workflow scoped to the authenticated tenant."""
    repo = WorkflowRepository(db, tenant)
    wf = repo.get_latest_workflow()
    if not wf:
        return {"workflow": None, "message": "No workflows found for tenant"}

    tasks = repo.get_tasks(wf.workflow_id)
    deps = repo.get_workflow_dependencies(wf.workflow_id)
    outputs = repo.get_task_outputs(wf.workflow_id)
    graph_data = format_workflow_graph(wf, tasks, deps, outputs)
    return graph_data


@router.get("/tasks")
@router.get("/catalog")
def get_task_catalog(
    category: Optional[str] = None,
    split: Optional[str] = None
):
    """Returns structured Phase 5B business task catalog entries (~60 tasks)."""
    catalog_service = get_task_catalog_service()
    tasks = catalog_service.list_tasks(category=category, split=split)
    categories = catalog_service.get_categories()
    return {
        "total": len(tasks),
        "total_tasks": len(tasks),
        "categories": categories,
        "tasks": tasks
    }


@router.get("/history")
def get_workflow_history(
    limit: int = 20,
    offset: int = 0,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    """Returns list of recent workflows for this tenant."""
    repo = WorkflowRepository(db, tenant)
    workflows = repo.list_workflows(limit=limit, offset=offset)
    results = []
    for wf in workflows:
        tasks = repo.get_tasks(wf.workflow_id)
        agents = sorted(list(set(t.agent_id for t in tasks)))
        results.append({
            "workflow_id": str(wf.workflow_id),
            "goal": wf.natural_language_goal,
            "status": wf.status,
            "task_count": len(tasks),
            "agents": agents,
            "created_at": wf.created_at.isoformat() if wf.created_at else None,
            "completed_at": wf.completed_at.isoformat() if wf.completed_at else None
        })
    return results


@router.get("")
def list_workflows(
    limit: int = 20,
    offset: int = 0,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    """Returns chronological list of recent workflows for this tenant."""
    repo = WorkflowRepository(db, tenant)
    workflows = repo.list_workflows(limit=limit, offset=offset)
    results = []
    for wf in workflows:
        tasks = repo.get_tasks(wf.workflow_id)
        agents = sorted(list(set(t.agent_id for t in tasks)))
        results.append({
            "workflow_id": str(wf.workflow_id),
            "goal": wf.natural_language_goal,
            "status": wf.status,
            "task_count": len(tasks),
            "agents": agents,
            "created_at": wf.created_at.isoformat() if wf.created_at else None,
            "completed_at": wf.completed_at.isoformat() if wf.completed_at else None
        })
    return {
        "total": len(results),
        "workflows": results
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def submit_workflow(
    payload: CreateWorkflowRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    try:
        raw_result = orchestrator.submit_goal(
            goal=payload.goal,
            tenant_context=tenant,
            db=db
        )

        wf_id_str = raw_result.get("workflow_id")
        if wf_id_str:
            wf_id = uuid.UUID(wf_id_str)
            repo = WorkflowRepository(db, tenant)
            wf = repo.get_workflow(wf_id)
            if wf:
                tasks = repo.get_tasks(wf_id)
                deps = repo.get_workflow_dependencies(wf_id)
                outputs = repo.get_task_outputs(wf_id)
                graph_data = format_workflow_graph(wf, tasks, deps, outputs)
                # Preserve raw control flags (approval_id, pending_task, errors, etc.)
                for k, v in raw_result.items():
                    if k not in graph_data:
                        graph_data[k] = v
                return graph_data

        return raw_result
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

    tasks = repo.get_tasks(workflow_id)
    deps = repo.get_workflow_dependencies(workflow_id)
    outputs = repo.get_task_outputs(workflow_id)
    graph_data = format_workflow_graph(wf, tasks, deps, outputs)
    graph_data["structured_goal"] = wf.structured_goal
    graph_data["outputs"] = outputs
    return graph_data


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
