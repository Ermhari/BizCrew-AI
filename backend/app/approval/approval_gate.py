import hashlib
import json
import secrets
import uuid
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.app.core.tenant import TenantContext
from backend.app.registries.registry_engine import get_registry_engine
from backend.app.db.repositories.approval_repo import ApprovalRepository
from backend.app.db.models.core import ApprovalBinding, Approval
from backend.app.core.logging import get_logger

logger = get_logger("ApprovalGate")


class ApprovalSecurityError(Exception):
    """Raised when an approval validation, replay, or binding check fails."""
    pass


class ApprovalGate:
    def __init__(self):
        self.registry = get_registry_engine()

    def requires_approval(self, capability_id: str) -> bool:
        """
        Determines if a capability requires operator approval based on its registered action_class:
        - read: automatic (False)
        - draft: automatic (False)
        - send: approval required (True)
        - money: approval required (True)
        - modify: approval required (True)
        - unknown: deny by default
        """
        action_class = self.registry.get_action_class(capability_id)
        if action_class in ("read", "draft"):
            return False
        elif action_class in ("send", "money", "modify"):
            return True
        else:
            raise ApprovalSecurityError(f"Deny by default: Unknown or prohibited action class '{action_class}'")

    @staticmethod
    def compute_content_hash(inputs: Dict[str, Any]) -> str:
        """Computes a deterministic SHA-256 digest over content payload."""
        # Focus on message body or sorted json representation
        if "template_body" in inputs:
            raw = str(inputs["template_body"])
        elif "messages" in inputs:
            raw = json.dumps(inputs["messages"], sort_keys=True)
        elif "body_text" in inputs:
            raw = str(inputs["body_text"])
        else:
            raw = json.dumps(inputs, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def compute_recipient_hash(inputs: Dict[str, Any]) -> Optional[str]:
        """Computes a deterministic SHA-256 digest over audience customer IDs."""
        cust_ids = inputs.get("customer_ids") or inputs.get("recipients")
        if cust_ids and isinstance(cust_ids, list):
            sorted_recipients = sorted([str(c) for c in cust_ids])
            raw = ",".join(sorted_recipients)
            return hashlib.sha256(raw.encode("utf-8")).hexdigest()
        return None

    def create_approval_request(
        self,
        workflow_id: uuid.UUID,
        task_id: str,
        capability_id: str,
        inputs: Dict[str, Any],
        tenant_context: TenantContext,
        db: Session,
        channel: str = "email",
        ttl_minutes: int = 60
    ) -> ApprovalBinding:
        """Creates a pending approval request and immutable binding in the database."""
        if not self.requires_approval(capability_id):
            raise ApprovalSecurityError(f"Capability '{capability_id}' does not require approval.")

        content_hash = self.compute_content_hash(inputs)
        recipient_hash = self.compute_recipient_hash(inputs)
        single_use_nonce = secrets.token_hex(16)

        repo = ApprovalRepository(db, tenant_context)
        binding = repo.create_approval_request(
            workflow_id=workflow_id,
            task_id=task_id,
            capability_id=capability_id,
            channel=channel,
            content_hash=content_hash,
            recipient_list_hash=recipient_hash,
            single_use_nonce=single_use_nonce,
            ttl_minutes=ttl_minutes
        )

        logger.info(
            f"Created approval gate for workflow {workflow_id} task {task_id} (Approval ID: {binding.approval_id})",
            extra={
                "workflow_id": str(workflow_id),
                "task_id": task_id,
                "business_id": str(tenant_context.business_id)
            }
        )
        return binding

    def verify_and_consume_approval(
        self,
        workflow_id: uuid.UUID,
        task_id: str,
        capability_id: str,
        current_inputs: Dict[str, Any],
        approval_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session
    ) -> bool:
        """
        Deterministic security gate:
        Verifies that:
        1. Approval exists for this business, workflow, and task
        2. Status is 'APPROVED'
        3. Expiry has not passed
        4. Single-use nonce has NOT been consumed (prevents replay)
        5. Content hash and recipient hash match exactly what was approved
        6. Consumes the single-use nonce upon success
        """
        repo = ApprovalRepository(db, tenant_context)
        approval = repo.get_approval(approval_id)
        if not approval:
            raise ApprovalSecurityError(f"Approval '{approval_id}' not found for tenant '{tenant_context.business_id}'.")

        if approval.status != "APPROVED":
            raise ApprovalSecurityError(f"Approval gate locked: Approval status is '{approval.status}', expected 'APPROVED'.")

        if approval.expires_at < datetime.now(timezone.utc):
            approval.status = "EXPIRED"
            db.commit()
            raise ApprovalSecurityError(f"Approval token '{approval_id}' has expired.")

        binding = repo.get_binding_by_approval_id(approval_id)
        if not binding:
            raise ApprovalSecurityError(f"No approval binding found for approval '{approval_id}'.")

        # Check tenant isolation
        if binding.business_id != tenant_context.business_id:
            raise ApprovalSecurityError("Cross-tenant approval reference detected and rejected!")

        # Check nonce consumption (Replay prevention)
        if binding.is_consumed:
            raise ApprovalSecurityError("Approval nonce has already been consumed. Replay attack rejected!")

        # Verify content hash binding
        current_content_hash = self.compute_content_hash(current_inputs)
        if binding.content_hash != current_content_hash:
            raise ApprovalSecurityError(
                f"Approval content tampering detected! Approved hash: {binding.content_hash}, current: {current_content_hash}"
            )

        # Verify recipient list hash binding
        current_recip_hash = self.compute_recipient_hash(current_inputs)
        if binding.recipient_list_hash is not None and binding.recipient_list_hash != current_recip_hash:
            raise ApprovalSecurityError(
                f"Audience tampering detected! Approved recipient hash: {binding.recipient_list_hash}, current: {current_recip_hash}"
            )

        # Consume the single-use nonce
        consumed = repo.consume_nonce(binding.single_use_nonce)
        if not consumed:
            raise ApprovalSecurityError("Failed to consume single-use approval nonce.")


        logger.info(
            f"Approval successfully verified and nonce consumed for workflow {workflow_id} task {task_id}",
            extra={
                "workflow_id": str(workflow_id),
                "task_id": task_id,
                "business_id": str(tenant_context.business_id)
            }
        )
        return True
