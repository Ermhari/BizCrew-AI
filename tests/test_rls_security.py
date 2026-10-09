import uuid
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import ProgrammingError

from backend.app.db.session import engine, get_runtime_engine, set_transaction_tenant_context, tenant_transaction
from backend.app.core.tenant import TenantContext
from backend.app.db.models.core import Business, User
from backend.app.db.repositories.workflow_repo import WorkflowRepository


@pytest.fixture
def runtime_engine():
    """Provides an engine authenticated as the non-superuser bizcrew_app role."""
    return get_runtime_engine()


@pytest.fixture
def admin_engine():
    """Provides an administrative engine for setup and inspection."""
    return engine


# ==============================================================================
# Correction 2: Role Attributes Verification
# ==============================================================================
def test_runtime_role_attributes(admin_engine):
    """Proves bizcrew_app exists, has LOGIN, is NOT superuser, and has NOBYPASSRLS."""
    with admin_engine.connect() as conn:
        query = text("SELECT rolname, rolsuper, rolbypassrls, rolcanlogin FROM pg_roles WHERE rolname = :r")
        row = conn.execute(query, {"r": "bizcrew_app"}).fetchone()
        assert row is not None, "bizcrew_app role must exist in pg_roles"
        rolname, rolsuper, rolbypassrls, rolcanlogin = row
        assert rolname == "bizcrew_app"
        assert rolsuper is False, "bizcrew_app MUST NOT be a superuser"
        assert rolbypassrls is False, "bizcrew_app MUST NOT have BYPASSRLS"
        assert rolcanlogin is True, "bizcrew_app must be permitted to log in"


# ==============================================================================
# Correction 1: Transaction-Scoped Tenant Context Lifecycle
# ==============================================================================
def test_transaction_scoped_tenant_context_lifecycle(runtime_engine):
    """Proves set_config('app.business_id', :bid, true) is strictly transaction-local."""
    tenant_id = uuid.uuid4()

    with runtime_engine.connect() as conn:
        # Step 1: Outside transaction / prior to setting -> empty
        val_before = conn.execute(text("SELECT current_setting('app.business_id', true)")).scalar()
        assert val_before in ("", None), "Context must be empty initially"

        # Step 2: Inside transaction -> set and verify
        conn.execute(
            text("SELECT set_config('app.business_id', :bid, true)"),
            {"bid": str(tenant_id)}
        )
        val_inside = conn.execute(text("SELECT current_setting('app.business_id', true)")).scalar()
        assert val_inside == str(tenant_id), "Setting must match inside active transaction"
        conn.rollback()

        # Step 3: After rollback -> automatically cleared
        val_after_rollback = conn.execute(text("SELECT current_setting('app.business_id', true)")).scalar()
        assert val_after_rollback in ("", None), "Setting must be completely cleared after rollback"

        # Step 4: Inside another transaction -> set and commit
        conn.execute(
            text("SELECT set_config('app.business_id', :bid, true)"),
            {"bid": str(tenant_id)}
        )
        conn.commit()

        # Step 5: After commit -> also automatically cleared
        val_after_commit = conn.execute(text("SELECT current_setting('app.business_id', true)")).scalar()
        assert val_after_commit in ("", None), "Setting must be completely cleared after commit"


def test_no_tenant_context_leak_across_pooled_connections(runtime_engine):
    """Proves subsequent transactions on the same connection do not inherit previous tenant context."""
    tenant_a = uuid.uuid4()

    with runtime_engine.connect() as conn:
        # Trans 1: sets Tenant A and commits
        conn.execute(
            text("SELECT set_config('app.business_id', :bid, true)"),
            {"bid": str(tenant_a)}
        )
        conn.commit()

        # Trans 2: new query without setting -> must NOT see Tenant A
        current = conn.execute(text("SELECT current_setting('app.business_id', true)")).scalar()
        assert current in ("", None), "Subsequent transaction must NOT inherit previous context"


# ==============================================================================
# Correction 1 & 4: RLS Enforcement & Fail-Closed Behavior
# ==============================================================================
def test_missing_tenant_context_fails_closed(runtime_engine):
    """Proves querying tenant tables under bizcrew_app without app.business_id returns 0 rows."""
    with runtime_engine.connect() as conn:
        count = conn.execute(text("SELECT count(*) FROM workflows")).scalar()
        assert count == 0, "Query without tenant context must fail closed and return 0 rows"


def test_tenant_isolation_reads_and_writes(runtime_engine, admin_engine):
    """Proves Tenant A can read/write Tenant A data, but cannot read or modify Tenant B data."""
    tenant_a = uuid.uuid4()
    tenant_b = uuid.uuid4()
    user_a = uuid.uuid4()
    user_b = uuid.uuid4()
    wf_a_id = uuid.uuid4()
    wf_b_id = uuid.uuid4()

    # Admin setup: seed businesses and users
    with admin_engine.connect() as conn:
        conn.execute(
            text("INSERT INTO businesses (business_id, name, slug) VALUES (:a, 'Store A', :sa), (:b, 'Store B', :sb) ON CONFLICT DO NOTHING"),
            {"a": str(tenant_a), "sa": f"store-a-{tenant_a.hex[:6]}", "b": str(tenant_b), "sb": f"store-b-{tenant_b.hex[:6]}"}
        )
        conn.execute(
            text("INSERT INTO users (user_id, email, full_name, role) VALUES (:ua, :ea, 'User A', 'owner'), (:ub, :eb, 'User B', 'owner') ON CONFLICT DO NOTHING"),
            {"ua": str(user_a), "ea": f"user-a-{tenant_a.hex[:6]}@store.local", "ub": str(user_b), "eb": f"user-b-{tenant_b.hex[:6]}@store.local"}
        )
        conn.commit()

    # Tenant A session: insert workflow for Tenant A
    with runtime_engine.connect() as conn:
        conn.execute(
            text("SELECT set_config('app.business_id', :bid, true)"),
            {"bid": str(tenant_a)}
        )
        conn.execute(
            text("""
                INSERT INTO workflows (workflow_id, business_id, natural_language_goal, status, registry_version, prompt_version, created_by_user_id)
                VALUES (:w, :b, 'Goal A', 'CREATED', '1.0.0', '1.0.0', :u)
            """),
            {"w": str(wf_a_id), "b": str(tenant_a), "u": str(user_a)}
        )
        conn.commit()

        # Verify Tenant A can read own workflow
        conn.execute(
            text("SELECT set_config('app.business_id', :bid, true)"),
            {"bid": str(tenant_a)}
        )
        rows = conn.execute(text("SELECT workflow_id FROM workflows WHERE workflow_id = :w"), {"w": str(wf_a_id)}).fetchall()
        assert len(rows) == 1

    # Admin: insert workflow for Tenant B
    with admin_engine.connect() as conn:
        conn.execute(
            text("""
                INSERT INTO workflows (workflow_id, business_id, natural_language_goal, status, registry_version, prompt_version, created_by_user_id)
                VALUES (:w, :b, 'Goal B', 'CREATED', '1.0.0', '1.0.0', :u)
            """),
            {"w": str(wf_b_id), "b": str(tenant_b), "u": str(user_b)}
        )
        conn.commit()

    # Tenant A session: cannot read Tenant B workflow
    with runtime_engine.connect() as conn:
        conn.execute(
            text("SELECT set_config('app.business_id', :bid, true)"),
            {"bid": str(tenant_a)}
        )
        # Attempt to select Tenant B workflow
        rows_b = conn.execute(text("SELECT workflow_id FROM workflows WHERE workflow_id = :w"), {"w": str(wf_b_id)}).fetchall()
        assert len(rows_b) == 0, "Tenant A MUST NOT be able to view Tenant B workflow"

        # Attempt to insert claiming Tenant B business_id -> WITH CHECK must block
        with pytest.raises(Exception):
            conn.execute(
                text("""
                    INSERT INTO workflows (workflow_id, business_id, natural_language_goal, status, registry_version, prompt_version, created_by_user_id)
                    VALUES (:w, :b, 'Malicious Goal', 'CREATED', '1.0.0', '1.0.0', :u)
                """),
                {"w": str(uuid.uuid4()), "b": str(tenant_b), "u": str(user_a)}
            )


# ==============================================================================
# Correction 3: Least Privilege on Shared Registries
# ==============================================================================
def test_least_privilege_grants_shared_registries_read_only(runtime_engine):
    """Proves bizcrew_app can SELECT shared registries, but write operations are denied."""
    with runtime_engine.connect() as conn:
        # 1. SELECT is permitted
        rows = conn.execute(text("SELECT capability_id FROM capability_registry LIMIT 5")).fetchall()
        assert len(rows) > 0, "bizcrew_app must be able to read shared capability_registry"

        # 2. INSERT is denied by PostgreSQL permissions
        with pytest.raises(ProgrammingError) as exc_info:
            conn.execute(
                text("INSERT INTO agent_registry (agent_id, name, description) VALUES ('fake', 'Fake', 'Fake')")
            )
        assert "permission denied" in str(exc_info.value).lower()

