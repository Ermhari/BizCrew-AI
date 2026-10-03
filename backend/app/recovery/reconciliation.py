from typing import Tuple, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import select, and_
from backend.app.core.tenant import TenantContext
from backend.app.db.models.core import IdempotencyKey, ProviderLedger
from backend.app.recovery.idempotency import IdempotencyService
from backend.app.core.logging import get_logger

logger = get_logger("ReconciliationService")


class ReconciliationService:
    """
    Side-effect reconciliation service:
    Before resending after crash/restart, consults the provider/simulator ledger.
    If previous execution is confirmed, avoids duplicate resend.
    When provider state is ambiguous, marks as PENDING/UNKNOWN/UNVERIFIED to avoid blind re-execution.
    """

    @staticmethod
    def check_prior_execution(
        idempotency_key: str,
        tenant_context: TenantContext,
        db: Session
    ) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
        """
        Returns (is_already_executed, status, response_payload).
        - If is_already_executed is True: the side-effect was already performed; DO NOT RESEND.
        - If status is 'AMBIGUOUS' or 'PENDING': provider state is uncertain; DO NOT BLINDLY RESEND.
        """
        stmt = select(ProviderLedger).where(
            and_(
                ProviderLedger.idempotency_key == idempotency_key,
                ProviderLedger.business_id == tenant_context.business_id
            )
        ).order_by(ProviderLedger.created_at.desc())
        ledger = db.scalars(stmt).first()

        if ledger:
            if ledger.dispatch_status in ("DELIVERED", "ACCEPTED", "SENT"):
                logger.info(
                    f"Idempotency hit: Prior dispatch confirmed for key '{idempotency_key}' (Status: {ledger.dispatch_status})"
                )
                return True, ledger.dispatch_status, ledger.response_payload
            elif ledger.dispatch_status in ("UNKNOWN", "UNVERIFIED", "PENDING", "AMBIGUOUS"):
                logger.warning(
                    f"Ambiguous provider state for key '{idempotency_key}'. Halting blind retry to prevent duplication."
                )
                return True, "PENDING_UNVERIFIED", ledger.response_payload


        # Check idempotency key intent record
        key_record = IdempotencyService.check_existing_key(idempotency_key, tenant_context, db)
        if key_record and key_record.status == "EXECUTED":
            return True, "EXECUTED", None

        return False, None, None
