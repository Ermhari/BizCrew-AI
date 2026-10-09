import uuid
from typing import Type, TypeVar, Optional, List, Generic
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.core.tenant import TenantContext

T = TypeVar("T")


class BaseTenantRepository(Generic[T]):
    """Base repository strictly enforcing tenant isolation via business_id.
    
    Every query MUST filter on business_id. Cross-tenant access is rejected.
    """

    def __init__(self, db: Session, tenant_context: TenantContext):
        self.db = db
        self.tenant_context = tenant_context
        self.business_id = tenant_context.business_id
        self.set_active_tenant_context()

    def set_active_tenant_context(self) -> None:
        """Sets the transaction-local PostgreSQL tenant context for active database operations."""
        from backend.app.db.session import set_transaction_tenant_context
        set_transaction_tenant_context(self.db, self.business_id)

    def _verify_tenant(self, entity_business_id: uuid.UUID):
        if entity_business_id != self.business_id:
            raise PermissionError(
                f"Tenant isolation violation: context tenant {self.business_id} "
                f"attempted to access entity belonging to {entity_business_id}"
            )
