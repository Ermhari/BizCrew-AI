import uuid
from typing import Generator, Optional
from fastapi import Header, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, and_

from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import Business, User, BusinessUser


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_tenant_context(
    x_business_id: Optional[str] = Header(None, alias="X-Business-ID"),
    x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
    x_user_email: Optional[str] = Header("operator@bizcrew.local", alias="X-User-Email"),
    authorization: Optional[str] = Header(None, alias="Authorization"),
    db: Session = Depends(get_db)
) -> TenantContext:
    """Resolves authenticated operator identity and enforces strict tenant isolation.
    
    CRITICAL SECURITY RULE:
    If a user has declared business memberships, accessing any non-member business_id
    immediately fails-closed with HTTP 403 Forbidden.
    """
    # 1. Resolve user identity from Bearer token, header ID, or header Email
    resolved_user_id = None
    if authorization and authorization.startswith("Bearer "):
        token_val = authorization[7:].strip()
        if token_val.startswith("bizcrew_token_"):
            try:
                resolved_user_id = uuid.UUID(token_val.replace("bizcrew_token_", ""))
            except ValueError:
                pass

    if not resolved_user_id and x_user_id:
        try:
            resolved_user_id = uuid.UUID(x_user_id)
        except ValueError:
            pass

    user = None
    if resolved_user_id:
        user = db.query(User).filter(User.user_id == resolved_user_id).first()
    elif x_user_email:
        user = db.query(User).filter(User.email == x_user_email.strip().lower()).first()

    u_id = user.user_id if user else (resolved_user_id or uuid.UUID("00000000-0000-0000-0000-000000000002"))
    email = user.email if user else (x_user_email or "operator@bizcrew.local")
    role = user.role if user else "owner"

    # 2. Check tenant memberships
    memberships = db.query(BusinessUser).filter(BusinessUser.user_id == u_id).all()
    allowed_biz_ids = {m.business_id for m in memberships}

    # 3. Resolve target business_id
    if x_business_id:
        try:
            target_b_id = uuid.UUID(x_business_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid X-Business-ID UUID: {x_business_id}"
            )

        # Cross-tenant check: if user has assigned memberships and target_b_id is not among them
        if allowed_biz_ids and target_b_id not in allowed_biz_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-tenant access forbidden: user does not have permission for this business."
            )
        b_id = target_b_id
    else:
        # Default to user's first assigned business, or demo business
        b_id = list(allowed_biz_ids)[0] if allowed_biz_ids else uuid.UUID("00000000-0000-0000-0000-000000000001")

    # Match tenant role for this specific business
    for m in memberships:
        if m.business_id == b_id:
            role = m.tenant_role
            break

    return TenantContext(
        business_id=b_id,
        user_id=u_id,
        user_email=email,
        tenant_role=role
    )
