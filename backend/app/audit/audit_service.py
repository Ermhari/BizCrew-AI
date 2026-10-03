import uuid
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from backend.app.core.tenant import TenantContext
from backend.app.db.repositories.audit_repo import AuditRepository
from backend.app.db.models.core import AuditEvent
from backend.app.core.logging import get_logger

logger = get_logger("AuditService")


class AuditService:
    @staticmethod
    def log_event(
        workflow_id: Optional[uuid.UUID],
        event_type: str,
        actor: str,
        payload: Dict[str, Any],
        tenant_context: TenantContext,
        db: Session,
        step: int = 1,
        prompt_hash: Optional[str] = None,
        response_hash: Optional[str] = None,
        registry_version: str = "1.0.0",
        model_version: Optional[str] = "glm-5.3-flash"
    ) -> AuditEvent:
        repo = AuditRepository(db, tenant_context)
        event = repo.record_event(
            event_type=event_type,
            actor=actor,
            payload=payload,
            step=step,
            workflow_id=workflow_id,
            prompt_hash=prompt_hash,
            response_hash=response_hash,
            registry_version=registry_version,
            model_version=model_version
        )
        logger.info(
            f"Audit event recorded: [{event_type}] by actor '{actor}' at step {step}",
            extra={
                "workflow_id": str(workflow_id) if workflow_id else "-",
                "business_id": str(tenant_context.business_id)
            }
        )
        return event

    @staticmethod
    def get_trail(
        workflow_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session
    ) -> List[Dict[str, Any]]:
        repo = AuditRepository(db, tenant_context)
        events = repo.get_workflow_audit_trail(workflow_id)
        return [
            {
                "audit_id": e.audit_id,
                "step": e.step,
                "event_type": e.event_type,
                "actor": e.actor,
                "payload": e.payload_json,
                "timestamp": e.timestamp.isoformat() if e.timestamp else None,
                "registry_version": e.registry_version,
                "model_version": e.model_version
            }
            for e in events
        ]
