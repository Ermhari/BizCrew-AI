from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.registries.registry_engine import get_registry_engine
from backend.app.api.routes import health, workflows, approvals

logger = get_logger("Main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup validation
    logger.info("Initializing BizCrew AI runtime...")
    registry = get_registry_engine()
    caps = registry.list_capabilities()
    agents = registry.list_agents()
    logger.info(f"Loaded {len(caps)} capabilities across {len(agents)} agents.")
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

# Include Routers
app.include_router(health.router)
app.include_router(workflows.router)
app.include_router(approvals.router)
