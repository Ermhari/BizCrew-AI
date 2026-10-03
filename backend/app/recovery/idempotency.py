import hashlib
import uuid
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, and_
from backend.app.core.tenant import TenantContext
from backend.app.db.models.core import IdempotencyKey, ProviderLedger
from backend.app.core.logging import get_logger

logger = get_logger("IdempotencyService")


class IdempotencyService:
    """
    Implements stable idempotency keys and three-phase crash-window protection:
    Phase 1: Intent record (DB transaction)
    Phase 2: External connector dispatch (zero open DB transactions)
    Phase 3: Outcome record & Checkpoint (DB transaction)
    """

    @staticmethod
    def build_recipient_key(workflow_id: uuid.UUID, task_id: str, recipient_id: str) -> str:
        """Stable key: workflow_id:task_id:recipient_id (never includes attempt number)."""
        return f"{workflow_id}:{task_id}:{recipient_id}"

    @staticmethod
    def build_action_key(workflow_id: uuid.UUID, task_id: str, action_payload: Dict[str, Any]) -> str:
        """Stable action-derived key for non-recipient side effects."""
        raw = "".join(f"{k}:{v}" for k, v in sorted(action_payload.items()))
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
        return f"{workflow_id}:{task_id}:{digest}"

    @staticmethod
    def check_existing_key(
        idempotency_key: str,
        tenant_context: TenantContext,
        db: Session
    ) -> Optional[IdempotencyKey]:
        stmt = select(IdempotencyKey).where(
            and_(
                IdempotencyKey.idempotency_key == idempotency_key,
                IdempotencyKey.business_id == tenant_context.business_id
            )
        )
        return db.scalars(stmt).first()

    @staticmethod
    def record_intent(
        workflow_id: uuid.UUID,
        task_id: str,
        idempotency_key: str,
        operation_type: str,
        tenant_context: TenantContext,
        db: Session,
        recipient_id: Optional[str] = None
    ) -> IdempotencyKey:
        """Phase 1: Intent Record."""
        existing = IdempotencyService.check_existing_key(idempotency_key, tenant_context, db)
        if existing:
            return existing

        item = IdempotencyKey(
            idempotency_key=idempotency_key,
            business_id=tenant_context.business_id,
            workflow_id=workflow_id,
            task_id=task_id,
            recipient_id=recipient_id,
            operation_type=operation_type,
            status="INTENT_RECORDED"
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        return item

    @staticmethod
    def record_outcome(
        idempotency_key: str,
        tool_id: str,
        dispatch_status: str,  # 'SENT', 'FAILED', 'AMBIGUOUS'
        tenant_context: TenantContext,
        db: Session,
        external_reference_id: Optional[str] = None,
        response_payload: Optional[Dict[str, Any]] = None,
        error_details: Optional[str] = None
    ) -> ProviderLedger:
        """Phase 3: Outcome Record & Checkpoint."""
        # Map dispatch status to allowed provider_ledger check constraint:
        # ['PENDING', 'ACCEPTED', 'DELIVERED', 'FAILED', 'UNKNOWN', 'UNVERIFIED']
        status_map = {
            "SENT": "DELIVERED",
            "DELIVERED": "DELIVERED",
            "ACCEPTED": "ACCEPTED",
            "FAILED": "FAILED",
            "AMBIGUOUS": "UNKNOWN",
            "UNKNOWN": "UNKNOWN",
            "UNVERIFIED": "UNVERIFIED",
            "PENDING": "PENDING"
        }
        ledger_status = status_map.get(dispatch_status.upper(), "UNKNOWN")

        key_record = IdempotencyService.check_existing_key(idempotency_key, tenant_context, db)
        now = datetime.now(timezone.utc)
        if key_record:
            if ledger_status in ("DELIVERED", "ACCEPTED"):
                key_record.status = "EXECUTED"
                key_record.executed_at = now
            elif ledger_status == "FAILED":
                key_record.status = "FAILED"
            # If UNKNOWN / UNVERIFIED / PENDING, key stays INTENT_RECORDED

        ledger_entry = ProviderLedger(
            ledger_id=uuid.uuid4(),
            business_id=tenant_context.business_id,
            workflow_id=key_record.workflow_id if key_record else uuid.uuid4(),
            task_id=key_record.task_id if key_record else "unknown",
            tool_id=tool_id,
            idempotency_key=idempotency_key,
            recipient_identifier=key_record.recipient_id if key_record else None,
            dispatch_status=ledger_status,
            external_reference_id=external_reference_id,
            response_payload=response_payload,
            error_details=error_details
        )
        db.add(ledger_entry)
        db.commit()
        db.refresh(ledger_entry)
        return ledger_entry

