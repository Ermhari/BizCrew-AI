import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select, and_
from backend.app.db.repositories.base import BaseTenantRepository
from backend.app.db.models.core import Approval, ApprovalBinding


class ApprovalRepository(BaseTenantRepository[Approval]):
    """Tenant-scoped repository for managing approval gates, tokens, nonces, and decisions."""

    def create_approval_request(
        self,
        workflow_id: uuid.UUID,
        task_id: str,
        capability_id: str,
        channel: str,
        content_hash: str,
        recipient_list_hash: Optional[str],
        single_use_nonce: str,
        ttl_minutes: int = 60
    ) -> ApprovalBinding:
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)

        approval = Approval(
            approval_id=uuid.uuid4(),
            business_id=self.business_id,
            workflow_id=workflow_id,
            task_id=task_id,
            status="WAITING_APPROVAL",
            expires_at=expires_at
        )
        self.db.add(approval)
        self.db.flush()

        binding = ApprovalBinding(
            binding_id=uuid.uuid4(),
            approval_id=approval.approval_id,
            business_id=self.business_id,
            workflow_id=workflow_id,
            task_id=task_id,
            capability_id=capability_id,
            channel=channel,
            content_hash=content_hash,
            recipient_list_hash=recipient_list_hash,
            single_use_nonce=single_use_nonce,
            is_consumed=False
        )
        self.db.add(binding)
        self.db.commit()
        self.db.refresh(binding)
        return binding

    def get_approval(self, approval_id: uuid.UUID) -> Optional[Approval]:
        stmt = select(Approval).where(
            and_(
                Approval.approval_id == approval_id,
                Approval.business_id == self.business_id
            )
        )
        return self.db.scalars(stmt).first()

    def get_binding_by_approval_id(self, approval_id: uuid.UUID) -> Optional[ApprovalBinding]:
        stmt = select(ApprovalBinding).where(
            and_(
                ApprovalBinding.approval_id == approval_id,
                ApprovalBinding.business_id == self.business_id
            )
        )
        return self.db.scalars(stmt).first()

    def get_binding_by_task(self, workflow_id: uuid.UUID, task_id: str) -> Optional[ApprovalBinding]:
        stmt = select(ApprovalBinding).where(
            and_(
                ApprovalBinding.workflow_id == workflow_id,
                ApprovalBinding.task_id == task_id,
                ApprovalBinding.business_id == self.business_id
            )
        )
        return self.db.scalars(stmt).first()

    def decide_approval(
        self,
        approval_id: uuid.UUID,
        decision: str,  # 'APPROVED' or 'DENIED'
        decision_reason: Optional[str] = None
    ) -> Optional[Approval]:
        approval = self.get_approval(approval_id)
        if not approval:
            return None
        
        now = datetime.now(timezone.utc)
        if approval.expires_at < now:
            approval.status = "EXPIRED"
            self.db.commit()
            raise ValueError("Approval token has expired.")

        if approval.status != "WAITING_APPROVAL":
            raise ValueError(f"Approval cannot be decided in status: {approval.status}")

        approval.status = decision
        approval.decision_reason = decision_reason
        approval.decided_by_user_id = self.tenant_context.user_id
        approval.decided_at = now
        self.db.commit()
        self.db.refresh(approval)
        return approval

    def consume_nonce(self, single_use_nonce: str) -> bool:
        """Consumes approval single-use nonce at execution time.
        
        Returns True if successfully consumed.
        Raises ValueError or returns False if already consumed or invalid.
        """
        stmt = select(ApprovalBinding).where(
            and_(
                ApprovalBinding.single_use_nonce == single_use_nonce,
                ApprovalBinding.business_id == self.business_id
            )
        )
        binding = self.db.scalars(stmt).first()
        if not binding:
            raise ValueError(f"Invalid approval nonce: {single_use_nonce}")

        if binding.is_consumed:
            raise ValueError("Approval replay violation: nonce already consumed.")

        binding.is_consumed = True
        binding.consumed_at = datetime.now(timezone.utc)
        self.db.commit()
        return True

    def sweep_expired_approvals(self) -> List[Approval]:
        """Finds all pending approvals past their expiration time, marks them EXPIRED, and commits."""
        now = datetime.now(timezone.utc)
        stmt = select(Approval).where(
            and_(
                Approval.business_id == self.business_id,
                Approval.status == "WAITING_APPROVAL",
                Approval.expires_at < now
            )
        )
        expired_list = list(self.db.scalars(stmt).all())
        for app in expired_list:
            app.status = "EXPIRED"
        if expired_list:
            self.db.commit()
        return expired_list
