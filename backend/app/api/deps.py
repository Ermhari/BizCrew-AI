import uuid
from typing import Generator, Optional
from fastapi import Header, Depends
from sqlalchemy.orm import Session
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_tenant_context(
    x_business_id: Optional[str] = Header(None, alias="X-Business-ID"),
    x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
    x_user_email: Optional[str] = Header("operator@bizcrew.local", alias="X-User-Email")
) -> TenantContext:
    # Use header if provided, otherwise default to demo business
    b_id = x_business_id or "00000000-0000-0000-0000-000000000001"
    u_id = x_user_id or "00000000-0000-0000-0000-000000000002"
    return TenantContext(
        business_id=b_id,
        user_id=u_id,
        user_email=x_user_email or "operator@bizcrew.local",
        tenant_role="owner"
    )
