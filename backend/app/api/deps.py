import uuid
from typing import Generator, Optional
from fastapi import Header, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, and_

from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import Business, User, BusinessUser


from backend.app.core.security import verify_auth_token, TokenExpiredError, TokenInvalidError
from backend.app.core.config import Settings

settings = Settings()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_tenant_context(
    x_business_id: Optional[str] = Header(None, alias="X-Business-ID"),
    x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
    x_user_email: Optional[str] = Header(None, alias="X-User-Email"),
    authorization: Optional[str] = Header(None, alias="Authorization"),
    db: Session = Depends(get_db)
) -> TenantContext:
    """Resolves authenticated operator identity and enforces strict tenant isolation.
    
    SECURITY CONTRACT:
    1. Validates cryptographic bearer token authenticity, expiration, and user identity.
    2. Resolves authorized tenant businesses strictly from server-side BusinessUser membership.
    3. Untrusted client headers (X-User-ID, X-Business-ID) cannot bypass membership checks.
    4. Unauthenticated requests return HTTP 401 Unauthorized.
    5. Cross-tenant access attempts return HTTP 403 Forbidden.
    """
    resolved_user_id = None
    user = None

    # 1. Bearer Token Authentication
    if authorization:
        if not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header format. Expected 'Bearer <token>'."
            )
        token_str = authorization[7:].strip()
        try:
            resolved_user_id = verify_auth_token(token_str)
        except TokenExpiredError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication token has expired."
            )
        except TokenInvalidError as tie:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid authentication token: {tie}"
            )

        user = db.query(User).filter(User.user_id == resolved_user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authenticated user does not exist in tenant records."
            )

    # 2. Development/Testing Header Fallback (disabled in production)
    elif settings.APP_ENV != "production":
        if x_user_id:
            try:
                resolved_user_id = uuid.UUID(x_user_id)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid X-User-ID UUID format."
                )
            user = db.query(User).filter(User.user_id == resolved_user_id).first()
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User specified in X-User-ID not found."
                )
        elif x_user_email and x_user_email != "operator@bizcrew.local":
            user = db.query(User).filter(User.email == x_user_email.strip().lower()).first()
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User specified in X-User-Email not found."
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication credentials were not provided."
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization bearer token."
        )

    u_id = user.user_id
    email = user.email

    # 3. Server-side Tenant Membership Resolution
    memberships = db.query(BusinessUser).filter(BusinessUser.user_id == u_id).all()
    allowed_biz_ids = {m.business_id for m in memberships}

    # 4. Target Business ID Resolution & Strict Cross-Tenant Guard
    if x_business_id:
        try:
            target_b_id = uuid.UUID(x_business_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid X-Business-ID UUID: {x_business_id}"
            )

        if target_b_id not in allowed_biz_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-tenant access forbidden: user does not have permission for this business."
            )
        b_id = target_b_id
    else:
        if not allowed_biz_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-tenant access forbidden: user has no assigned businesses."
            )
        b_id = list(allowed_biz_ids)[0]

    # Resolve specific role in target tenant
    role = user.role or "owner"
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

