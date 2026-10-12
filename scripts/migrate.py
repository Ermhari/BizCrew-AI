#!/usr/bin/env python3
"""
BizCrew AI: Deterministic Database Migration Runner
Applies versioned schema migrations (V001..V005) in order, initializes
LangGraph PostgresSaver checkpoint tables, and enforces least-privilege
role grants. No manual schema modifications are permitted.
"""

import os
import sys
import hashlib
import argparse
from pathlib import Path
from typing import List, Tuple, Dict

from sqlalchemy import create_engine, text
import psycopg
from psycopg.rows import dict_row

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.app.core.config import settings
from backend.app.orchestration.fixed_langgraph import get_psycopg_conn_string


MIGRATION_DIR = REPO_ROOT / "migrations"


def get_migration_files() -> List[Path]:
    """Returns sorted migration SQL files."""
    if not MIGRATION_DIR.exists():
        raise FileNotFoundError(f"Migrations directory not found: {MIGRATION_DIR}")
    return sorted(MIGRATION_DIR.glob("V*.sql"))


def compute_checksum(content: str) -> str:
    """Computes SHA-256 checksum of SQL content."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def ensure_migration_table(conn) -> None:
    """Ensures the schema_migrations tracking table exists."""
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version VARCHAR(100) PRIMARY KEY,
            applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            checksum VARCHAR(64) NOT NULL
        );
    """))
    conn.commit()


def bootstrap_existing_database_if_needed(conn, files: List[Path]) -> None:
    """
    If schema_migrations is empty but the database already has the domain tables
    (e.g., from prior development runs), record existing migrations so we do
    not re-run duplicate DDL.
    """
    res = conn.execute(text("SELECT COUNT(*) FROM schema_migrations;")).scalar()
    if res > 0:
        return

    tables_res = conn.execute(text("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public';
    """)).fetchall()
    existing_tables = {row[0] for row in tables_res}

    if "businesses" in existing_tables:
        print("[MIGRATE] Pre-existing database schema detected. Recording baseline migrations...")
        for mf in files:
            content = mf.read_text(encoding="utf-8")
            checksum = compute_checksum(content)
            conn.execute(
                text("INSERT INTO schema_migrations (version, checksum) VALUES (:v, :c) ON CONFLICT (version) DO NOTHING;"),
                {"v": mf.name, "c": checksum}
            )
        conn.commit()
        print("[MIGRATE] Baseline migrations registered.")


def get_applied_migrations(conn) -> Dict[str, str]:
    """Returns dict of applied migrations {version: checksum}."""
    ensure_migration_table(conn)
    result = conn.execute(text("SELECT version, checksum FROM schema_migrations ORDER BY version;"))
    return {row[0]: row[1] for row in result.fetchall()}


def run_migrations(engine, check_only: bool = False) -> Tuple[int, int]:
    """
    Applies all unapplied migrations in version order.
    Returns (applied_count, skipped_count).
    """
    files = get_migration_files()
    if not files:
        print("[MIGRATE] No migration files found.")
        return 0, 0

    with engine.connect() as conn:
        ensure_migration_table(conn)
        bootstrap_existing_database_if_needed(conn, files)
        applied = get_applied_migrations(conn)

    pending = []
    for mf in files:
        version = mf.name
        content = mf.read_text(encoding="utf-8")
        checksum = compute_checksum(content)
        if version in applied:
            if applied[version] != checksum:
                print(f"[WARN] Checksum mismatch for migration {version}!")
        else:
            pending.append((version, mf, checksum, content))

    if check_only:
        if pending:
            print(f"[MIGRATE] Check failed: {len(pending)} unapplied migration(s) pending:")
            for version, _, _, _ in pending:
                print(f"  - {version}")
            return len(pending), len(applied)
        else:
            print(f"[MIGRATE] All {len(applied)} migrations are up to date.")
            return 0, len(applied)

    applied_count = 0
    for version, mf, checksum, content in pending:
        print(f"[MIGRATE] Applying {version}...")
        with engine.begin() as tx_conn:
            tx_conn.execute(text(content))
            tx_conn.execute(
                text("INSERT INTO schema_migrations (version, checksum) VALUES (:v, :c)"),
                {"v": version, "c": checksum}
            )
        applied_count += 1
        print(f"[MIGRATE] Successfully applied {version}.")

    # Run LangGraph PostgresSaver setup to ensure checkpoint tables exist
    print("[MIGRATE] Initializing LangGraph checkpoint schema...")
    try:
        from langgraph.checkpoint.postgres import PostgresSaver
        pg_conn_str = get_psycopg_conn_string()
        psycopg_conn = psycopg.connect(
            pg_conn_str,
            autocommit=True,
            prepare_threshold=0,
            row_factory=dict_row
        )
        saver = PostgresSaver(psycopg_conn)
        saver.setup()
        psycopg_conn.close()
        print("[MIGRATE] LangGraph checkpoint tables provisioned.")
    except Exception as e:
        print(f"[WARN] PostgresSaver setup note: {e}")

    # Enforce role credentials and permissions
    with engine.begin() as conn:
        runtime_pwd = os.environ.get("APP_DB_PASSWORD") or settings.APP_DB_PASSWORD
        if runtime_pwd:
            conn.execute(
                text("ALTER ROLE bizcrew_app WITH PASSWORD :pwd"),
                {"pwd": runtime_pwd}
            )
        conn.execute(text("""
            DO $$
            BEGIN
                IF EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'checkpoints') THEN
                    GRANT SELECT, INSERT, UPDATE, DELETE ON checkpoints, checkpoint_blobs, checkpoint_writes TO bizcrew_app;
                    GRANT SELECT ON checkpoint_migrations TO bizcrew_app;
                END IF;
            END
            $$;
        """))

    print(f"[MIGRATE] Complete. {applied_count} newly applied, {len(applied) + applied_count} total migrations.")
    return applied_count, len(applied) + applied_count


def main():
    parser = argparse.ArgumentParser(description="BizCrew AI database migration manager.")
    parser.add_argument("--check", action="store_true", help="Check status without executing migrations.")
    args = parser.parse_args()

    db_url = os.environ.get("DATABASE_URL") or settings.DATABASE_URL
    if not db_url:
        print("[ERROR] DATABASE_URL is not set.")
        sys.exit(1)

    print("[MIGRATE] Connecting to database...")
    engine = create_engine(db_url, echo=False)

    try:
        pending, applied = run_migrations(engine, check_only=args.check)
        if args.check and pending > 0:
            sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Migration failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
