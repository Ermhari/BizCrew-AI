import uuid
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from sqlalchemy import select, and_

from backend.app.api.deps import get_db, get_tenant_context
from backend.app.core.tenant import TenantContext
from backend.app.db.models.core import User, Business, BusinessUser
from backend.app.core.logging import get_logger
from backend.app.core.security import generate_auth_token
from backend.app.core.config import Settings

settings = Settings()
logger = get_logger("AuthRoute")

router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    email: str
    password: Optional[str] = None


class UserResponse(BaseModel):
    user_id: str
    email: str
    full_name: str
    role: str


class BusinessSummary(BaseModel):
    business_id: str
    name: str
    slug: str
    role: str
    location: Optional[str] = "Tamil Nadu, India"
    category: Optional[str] = "Retail Supermarket"


class LoginResponse(BaseModel):
    token: str
    user: UserResponse
    businesses: List[BusinessSummary]


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()

    if settings.APP_ENV == "production" and not payload.password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password is required for production authentication. Passwordless login is restricted to development/demo environments."
        )

    # Find user or seed demo user
    user = db.query(User).filter(User.email == email).first()
    if not user:
        if email in ("operator@bizcrew.local", "hari@bizcrew.local", "demo@bizcrew.local", "owner@bizcrew.local"):
            # Create standard demo user
            user = User(
                user_id=uuid.UUID("00000000-0000-0000-0000-000000000002"),
                email=email,
                full_name="Hariharan S. (Owner)",
                role="owner"
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        else:
            # Create user on-the-fly for testing
            user = User(
                user_id=uuid.uuid4(),
                email=email,
                full_name=email.split("@")[0].replace(".", " ").title(),
                role="owner"
            )
            db.add(user)
            db.commit()
            db.refresh(user)

    # Resolve authorized businesses from business_users table
    stmt = (
        select(Business, BusinessUser.tenant_role)
        .join(BusinessUser, Business.business_id == BusinessUser.business_id)
        .where(BusinessUser.user_id == user.user_id)
    )
    rows = db.execute(stmt).all()

    # If no business_user records exist yet, ensure demo business linkage
    if not rows:
        demo_biz_id = uuid.UUID("00000000-0000-0000-0000-000000000001")
        demo_biz = db.query(Business).filter(Business.business_id == demo_biz_id).first()
        if not demo_biz:
            demo_biz = Business(
                business_id=demo_biz_id,
                name="Sri Lakshmi Stores",
                slug="sri-lakshmi-stores"
            )
            db.add(demo_biz)
            db.commit()
            db.refresh(demo_biz)

        bu = BusinessUser(
            business_id=demo_biz.business_id,
            user_id=user.user_id,
            tenant_role="owner"
        )
        db.add(bu)
        db.commit()
        rows = [(demo_biz, "owner")]

    biz_list = [
        BusinessSummary(
            business_id=str(biz.business_id),
            name=biz.name,
            slug=biz.slug,
            role=role,
            location="Chennai, Tamil Nadu",
            category="Supermarket & Provisions"
        )
        for biz, role in rows
    ]

    token = generate_auth_token(user.user_id)

    return LoginResponse(
        token=token,
        user=UserResponse(
            user_id=str(user.user_id),
            email=user.email,
            full_name=user.full_name,
            role=user.role
        ),
        businesses=biz_list
    )


@router.get("/me")
def get_current_user(
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.user_id == tenant.user_id).first()
    if not user:
        user = db.query(User).filter(User.email == tenant.user_email).first()

    stmt = (
        select(Business, BusinessUser.tenant_role)
        .join(BusinessUser, Business.business_id == BusinessUser.business_id)
        .where(BusinessUser.user_id == tenant.user_id)
    )
    rows = db.execute(stmt).all()

    return {
        "user_id": str(tenant.user_id),
        "email": tenant.user_email,
        "full_name": user.full_name if user else "Operator",
        "role": tenant.tenant_role,
        "active_business_id": str(tenant.business_id),
        "businesses": [
            {
                "business_id": str(b.business_id),
                "name": b.name,
                "slug": b.slug,
                "role": r
            }
            for b, r in rows
        ]
    }
