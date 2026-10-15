from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from backend.app.core.logging import get_logger
from backend.app.registries.runtime_registry import get_runtime_registry
from backend.app.api.routes import health, workflows, approvals, auth, businesses, activity, voice

logger = get_logger("Main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup validation
    logger.info("Initializing BizCrew AI runtime...")
    registry = get_runtime_registry()
    caps = registry.list_capabilities()
    agents = registry.list_agents()
    logger.info(f"Loaded {len(caps)} capabilities across {len(agents)} agents.")

    # Ensure demo business exists
    try:
        from backend.app.db.session import SessionLocal
        from backend.app.db.models.core import Business, User, BusinessUser
        from backend.app.core.tenant import TenantContext
        from backend.app.db.repositories.business_repo import BusinessRepository
        import uuid
        with SessionLocal() as db:
            biz_id = uuid.UUID("00000000-0000-0000-0000-000000000001")
            biz = db.query(Business).filter(Business.business_id == biz_id).first()
            if not biz:
                biz = Business(
                    business_id=biz_id,
                    name="Sri Lakshmi Stores",
                    slug="sri-lakshmi-stores"
                )
                db.add(biz)
                db.commit()

            user_id = uuid.UUID("00000000-0000-0000-0000-000000000002")
            user = db.query(User).filter(User.user_id == user_id).first()
            if not user:
                user = User(
                    user_id=user_id,
                    email="operator@bizcrew.local",
                    full_name="Hariharan S. (Owner)",
                    role="owner"
                )
                db.add(user)
                db.commit()

            # Ensure business_user membership
            bu = db.query(BusinessUser).filter(
                BusinessUser.business_id == biz_id,
                BusinessUser.user_id == user_id
            ).first()
            if not bu:
                bu = BusinessUser(
                    business_id=biz_id,
                    user_id=user_id,
                    tenant_role="owner"
                )
                db.add(bu)
                db.commit()

            tenant = TenantContext(business_id=biz_id, user_id=user_id, user_email="operator@bizcrew.local")
            BusinessRepository(db, tenant).seed_demo_data()
            logger.info("Seeded initial demo business 'Sri Lakshmi Stores'.")
    except Exception as e:
        logger.warning(f"Demo business check/seeding skipped: {e}")

    yield
    logger.info("BizCrew AI runtime shutting down.")


app = FastAPI(
    title="BizCrew AI Backend API",
    description="Goal-Driven Autonomous Multi-Agent Workforce for Small Business Operations",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers at root
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(businesses.router)
app.include_router(workflows.router)
app.include_router(approvals.router)
app.include_router(activity.router)
app.include_router(voice.router)

# Also include with /api prefix for standard frontend conventions
app.include_router(auth.router, prefix="/api")
app.include_router(businesses.router, prefix="/api")
app.include_router(workflows.router, prefix="/api")
app.include_router(approvals.router, prefix="/api")
app.include_router(activity.router, prefix="/api")
app.include_router(health.router, prefix="/api")
app.include_router(voice.router, prefix="/api")
