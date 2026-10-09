import os
from typing import Generator, Any, Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session, DeclarativeBase
from backend.app.core.config import settings


class Base(DeclarativeBase):
    pass


db_url = settings.DATABASE_URL
if db_url.startswith("postgresql://"):
    try:
        import psycopg2  # noqa
        db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    except Exception:
        db_url = db_url.replace("postgresql://", "postgresql+pg8000://", 1)
elif "postgresql+psycopg2://" in db_url:
    try:
        import psycopg2  # noqa
    except Exception:
        db_url = db_url.replace("postgresql+psycopg2://", "postgresql+pg8000://", 1)

# Primary Engine
engine = create_engine(
    db_url,
    pool_pre_ping=True,
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Dependency for obtaining database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def set_transaction_tenant_context(session: Session, business_id: Any) -> None:
    """Sets transaction-local tenant context using set_config(..., is_local=true).
    
    Ensures business_id comes strictly from trusted TenantContext / authoritative state.
    The setting disappears automatically upon transaction COMMIT or ROLLBACK.
    """
    bind = session.get_bind() if hasattr(session, "get_bind") else session.bind
    if bind and getattr(bind.dialect, "name", "") == "postgresql":
        from sqlalchemy import text
        session.execute(
            text("SELECT set_config('app.business_id', :bid, true)"),
            {"bid": str(business_id)}
        )


from contextlib import contextmanager

@contextmanager
def tenant_transaction(session: Session, business_id: Any):
    """Context manager executing database operations within an explicit transaction-local tenant context."""
    if not session.in_transaction():
        with session.begin():
            set_transaction_tenant_context(session, business_id)
            yield session
    else:
        set_transaction_tenant_context(session, business_id)
        yield session


def get_runtime_engine(
    user: Optional[str] = None,
    password: Optional[str] = None,
    host: Optional[str] = None,
    port: Optional[int] = None,
    database: Optional[str] = None
):
    """Creates a SQLAlchemy engine authenticated as the non-superuser bizcrew_app runtime role.
    
    FAILS LOUDLY if runtime credentials are missing from environment/configuration.
    ZERO silent password fallbacks are permitted.
    """
    from sqlalchemy.engine import make_url
    if settings.APP_DATABASE_URL:
        target_url = settings.APP_DATABASE_URL
    else:
        u = make_url(settings.DATABASE_URL)
        username = user or settings.APP_DB_USER or "bizcrew_app"
        pwd = password if password is not None else settings.APP_DB_PASSWORD
        if not pwd:
            raise ValueError(
                "Runtime database authentication error: APP_DB_PASSWORD is not set in environment or configuration. "
                "No default credential fallback is permitted."
            )
        h = host or u.host or "localhost"
        p = port or u.port or 5432
        db = database or u.database or "bizcrew_db"
        driver = u.drivername
        target_url = f"{driver}://{username}:{pwd}@{h}:{p}/{db}"
    return create_engine(target_url, pool_pre_ping=True, echo=False)


