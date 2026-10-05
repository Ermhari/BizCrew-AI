import os
from typing import Generator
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
