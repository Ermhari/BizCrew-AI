from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.api.deps import get_db
from backend.app.registries.registry_engine import get_registry_engine

router = APIRouter(tags=["Health"])

@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    # Check DB connectivity
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    registry = get_registry_engine()
    return {
        "status": "HEALTHY" if db_ok else "DEGRADED",
        "database": "CONNECTED" if db_ok else "DISCONNECTED",
        "registries": {
            "capabilities_count": len(registry.list_capabilities()),
            "agents_count": len(registry.list_agents()),
            "tools_count": 13
        },
        "version": "1.0.0"
    }
