import os
import uuid
import pytest
from sqlalchemy import text, create_engine
import psycopg
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver

from backend.app.db.session import engine, get_runtime_engine
from backend.app.core.config import settings
from backend.app.orchestration.fixed_langgraph import get_psycopg_conn_string


@pytest.fixture(scope="module")
def bootstrap_environment():
    """Sets up a clean, isolated schema from scratch, applies all migrations in order,
    runs PostgresSaver.setup(), grants least-privilege access, and provides connections.
    """
    schema_name = f"clean_boot_{uuid.uuid4().hex[:8]}"
    admin_conn = engine.connect()

    # 1. Create isolated clean schema
    admin_conn.execute(text(f"CREATE SCHEMA {schema_name}"))
    admin_conn.commit()

    migration_files = [
        "migrations/V001__init_schema.sql",
        "migrations/V002__seed_registries.sql",
        "migrations/V003__business_domain.sql",
        "migrations/V004__phase_4_2_workflow_hardening.sql",
        "migrations/V005__postgresql_rls_hardening.sql"
    ]

    # 2. Apply migrations in order with search_path set to isolated schema
    for mig_path in migration_files:
        with open(mig_path, "r", encoding="utf-8") as f:
            sql_content = f.read()
        # Execute migration within the isolated schema
        with admin_conn.begin():
            admin_conn.execute(text(f"SET search_path TO {schema_name}, public"))
            admin_conn.execute(text(sql_content))

    # 3. Initialize LangGraph PostgresSaver.setup() using pinned installed package
    pg_conn_str = get_psycopg_conn_string()
    psycopg_conn = psycopg.connect(pg_conn_str, autocommit=True, prepare_threshold=0, row_factory=dict_row)
    with psycopg_conn.cursor() as cur:
        cur.execute(f"SET search_path TO {schema_name}, public")
    saver = PostgresSaver(psycopg_conn)
    saver.setup()
    psycopg_conn.close()

    # 4. Set password for runtime role bizcrew_app strictly from environment/settings (zero fallbacks)
    runtime_pwd = os.environ.get("APP_DB_PASSWORD") or settings.APP_DB_PASSWORD
    if not runtime_pwd:
        raise ValueError(
            "Clean bootstrap test configuration error: APP_DB_PASSWORD is missing from environment. "
            "No default credential fallback is permitted."
        )
    with admin_conn.begin():
        admin_conn.execute(text("ALTER ROLE bizcrew_app WITH PASSWORD :pwd"), {"pwd": runtime_pwd})

    # 5. Grant least-privilege permissions in isolated schema to bizcrew_app
    with admin_conn.begin():
        admin_conn.execute(text(f"GRANT USAGE ON SCHEMA {schema_name} TO bizcrew_app"))
        # Category A: Tenant operational tables (DML)
        admin_conn.execute(text(f"""
            GRANT SELECT, INSERT, UPDATE, DELETE ON
                {schema_name}.workflows,
                {schema_name}.workflow_tasks,
                {schema_name}.workflow_task_dependencies,
                {schema_name}.workflow_outputs,
                {schema_name}.workflow_checkpoints,
                {schema_name}.approvals,
                {schema_name}.approval_bindings,
                {schema_name}.idempotency_keys,
                {schema_name}.provider_ledger,
                {schema_name}.verification_results,
                {schema_name}.workflow_replans,
                {schema_name}.audit_events,
                {schema_name}.business_memory,
                {schema_name}.customers,
                {schema_name}.orders,
                {schema_name}.order_items,
                {schema_name}.invoices,
                {schema_name}.products
            TO bizcrew_app
        """))
        # Sequence
        admin_conn.execute(text(f"GRANT USAGE, SELECT ON SEQUENCE {schema_name}.audit_events_audit_id_seq TO bizcrew_app"))
        # Category B: Shared registry & reference tables (Read-Only)
        admin_conn.execute(text(f"""
            GRANT SELECT ON
                {schema_name}.agent_registry,
                {schema_name}.capability_registry,
                {schema_name}.tool_registry,
                {schema_name}.agent_capabilities,
                {schema_name}.capability_tools,
                {schema_name}.businesses,
                {schema_name}.users,
                {schema_name}.business_users
            TO bizcrew_app
        """))
        # Category D: LangGraph checkpoint tables
        admin_conn.execute(text(f"""
            GRANT SELECT, INSERT, UPDATE, DELETE ON
                {schema_name}.checkpoints,
                {schema_name}.checkpoint_blobs,
                {schema_name}.checkpoint_writes
            TO bizcrew_app
        """))
        admin_conn.execute(text(f"GRANT SELECT ON {schema_name}.checkpoint_migrations TO bizcrew_app"))

    yield schema_name

    # Teardown: Drop isolated schema
    try:
        admin_conn.execute(text(f"DROP SCHEMA {schema_name} CASCADE"))
        admin_conn.commit()
    finally:
        admin_conn.close()


def test_clean_bootstrap_schema_and_langgraph_parity(bootstrap_environment):
    """Verifies that all migrations and PostgresSaver.setup() created the expected tables and columns."""
    schema_name = bootstrap_environment
    with engine.connect() as conn:
        conn.execute(text(f"SET search_path TO {schema_name}, public"))
        tables = conn.execute(text("""
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = :s
        """), {"s": schema_name}).fetchall()
        table_names = {t[0] for t in tables}

        # Verify core application tables
        assert "workflows" in table_names
        assert "workflow_tasks" in table_names
        assert "capability_registry" in table_names
        assert "agent_registry" in table_names
        assert "customers" in table_names

        # Verify LangGraph checkpoint tables created by PostgresSaver.setup()
        assert "checkpoints" in table_names
        assert "checkpoint_blobs" in table_names
        assert "checkpoint_writes" in table_names
        assert "checkpoint_migrations" in table_names

        # Verify retry_at column in workflow_tasks
        cols = conn.execute(text("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = :s AND table_name = 'workflow_tasks'
        """), {"s": schema_name}).fetchall()
        col_names = {c[0] for c in cols}
        assert "retry_at" in col_names, "workflow_tasks.retry_at must exist in clean bootstrap"

        # Verify registries seeded from V002
        cap_count = conn.execute(text(f"SELECT count(*) FROM {schema_name}.capability_registry")).scalar()
        agent_count = conn.execute(text(f"SELECT count(*) FROM {schema_name}.agent_registry")).scalar()
        assert cap_count == 25, f"Expected 25 capabilities, got {cap_count}"
        assert agent_count == 6, f"Expected 6 agents, got {agent_count}"


def test_clean_bootstrap_runtime_role_execution(bootstrap_environment):
    """Proves the non-superuser bizcrew_app runtime role can connect and perform operations under RLS."""
    schema_name = bootstrap_environment
    r_eng = get_runtime_engine()

    tenant_a = uuid.uuid4()
    tenant_b = uuid.uuid4()
    user_a = uuid.uuid4()
    wf_a = uuid.uuid4()

    # Step 1: Admin seeds business and user in isolated schema
    with engine.connect() as admin_conn:
        admin_conn.execute(text(f"SET search_path TO {schema_name}, public"))
        admin_conn.execute(text(f"""
            INSERT INTO {schema_name}.businesses (business_id, name, slug)
            VALUES (:a, 'Store A', :sa), (:b, 'Store B', :sb)
        """), {"a": str(tenant_a), "sa": f"sa-{tenant_a.hex[:6]}", "b": str(tenant_b), "sb": f"sb-{tenant_b.hex[:6]}"})
        admin_conn.execute(text(f"""
            INSERT INTO {schema_name}.users (user_id, email, full_name, role)
            VALUES (:ua, 'user-a@store.local', 'User A', 'owner')
        """), {"ua": str(user_a)})
        admin_conn.commit()

    # Step 2: Runtime connection as bizcrew_app
    with r_eng.connect() as conn:
        conn.execute(text(f"SET search_path TO {schema_name}, public"))

        # Verify role attributes
        role_info = conn.execute(text("SELECT current_user, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")).fetchone()
        curr_user, rolsuper, rolbypassrls = role_info
        assert curr_user == "bizcrew_app"
        assert rolsuper is False
        assert rolbypassrls is False

        # Fail-closed: 0 rows returned when app.business_id is missing
        count_missing = conn.execute(text(f"SELECT count(*) FROM {schema_name}.workflows")).scalar()
        assert count_missing == 0, "Query without context must fail-closed and return 0 rows"

        # Tenant A transaction: set_config and insert workflow + task with retry_at
        conn.execute(
            text("SELECT set_config('app.business_id', :bid, true)"),
            {"bid": str(tenant_a)}
        )
        conn.execute(text(f"""
            INSERT INTO {schema_name}.workflows (workflow_id, business_id, natural_language_goal, status, registry_version, prompt_version, created_by_user_id)
            VALUES (:w, :b, 'Bootstrap Goal', 'CREATED', '1.0.0', '1.0.0', :u)
        """), {"w": str(wf_a), "b": str(tenant_a), "u": str(user_a)})

        # Insert task using new status domain ('DENIED') and retry_at
        conn.execute(text(f"""
            INSERT INTO {schema_name}.workflow_tasks (workflow_id, task_id, business_id, capability_id, agent_id, action_class, status, input_parameters, retry_at)
            VALUES (:w, 't1', :b, 'analyze_sales', 'finance_agent', 'read', 'DENIED', '{{}}'::jsonb, NOW())
        """), {"w": str(wf_a), "b": str(tenant_a)})
        conn.commit()

        # Step 3: Switch context to Tenant B -> Tenant A workflow invisible
        conn.execute(text(f"SET search_path TO {schema_name}, public"))
        conn.execute(
            text("SELECT set_config('app.business_id', :bid, true)"),
            {"bid": str(tenant_b)}
        )
        rows_b = conn.execute(text(f"SELECT workflow_id FROM {schema_name}.workflows WHERE workflow_id = :w"), {"w": str(wf_a)}).fetchall()
        assert len(rows_b) == 0, "Tenant B must NOT see Tenant A rows"
