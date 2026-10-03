import uuid
import json
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, and_
from backend.app.db.repositories.base import BaseTenantRepository
from backend.app.db.models.core import AuditEvent
from backend.app.core.logging import mask_pii


def _sanitize_payload(payload: Any) -> Any:
    """Recursively masks string values in payload to protect PII."""
    if isinstance(payload, dict):
        return {k: _sanitize_payload(v) for k, v in payload.items()}
    elif isinstance(payload, list):
        return [_sanitize_payload(item) for item in payload]
    elif isinstance(payload, str):
        return mask_pii(payload)
    return payload


class AuditRepository(BaseTenantRepository[AuditEvent]):
    """Append-only audit trail repository with mandatory PII masking and provenance recording."""

    def record_event(
        self,
        event_type: str,
        actor: str,
        payload: Dict[str, Any],
        step: int = 1,
        workflow_id: Optional[uuid.UUID] = None,
        prompt_hash: Optional[str] = None,
        response_hash: Optional[str] = None,
        registry_version: str = "1.0.0",
        model_version: Optional[str] = "glm-5.3-flash"
    ) -> AuditEvent:
        clean_payload = _sanitize_payload(payload)

        event = AuditEvent(
            business_id=self.business_id,
            workflow_id=workflow_id,
            step=step,
            event_type=event_type,
            actor=actor,
            payload_json=clean_payload,
            prompt_hash=prompt_hash,
            response_hash=response_hash,
            registry_version=registry_version,
            model_version=model_version,
            timestamp=datetime.now(timezone.utc)
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def get_workflow_audit_trail(self, workflow_id: uuid.UUID) -> List[AuditEvent]:
        stmt = select(AuditEvent).where(
            and_(
                AuditEvent.workflow_id == workflow_id,
                AuditEvent.business_id == self.business_id
            )
        ).order_by(AuditEvent.audit_id.asc())
        return list(self.db.scalars(stmt).all())
