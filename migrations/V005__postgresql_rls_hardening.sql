-- ==============================================================================
-- BizCrew AI: Migration V005__postgresql_rls_hardening.sql
-- Description: PostgreSQL Row-Level Security (RLS) & Least-Privilege Role Setup
-- ==============================================================================

-- 1. Create runtime application role with NOBYPASSRLS (if not exists)
-- NOTE: Credentials must come from environment/deployment configuration.
-- ZERO passwords hardcoded in migrations.
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'bizcrew_app') THEN
        CREATE ROLE bizcrew_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;
END
$$;

-- 2. Helper function to read tenant context from PostgreSQL session
-- When app.business_id is unset or empty, NULLIF returns NULL, causing fail-closed behavior.
CREATE OR REPLACE FUNCTION get_current_business_id() RETURNS UUID AS $$
BEGIN
    RETURN NULLIF(current_setting('app.business_id', true), '')::UUID;
EXCEPTION
    WHEN OTHERS THEN
        RETURN NULL;
END;
$$ LANGUAGE plpgsql STABLE;

-- 3. Enable and FORCE Row Level Security on directly tenant-scoped tables
ALTER TABLE workflows ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflows FORCE ROW LEVEL SECURITY;

ALTER TABLE workflow_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_tasks FORCE ROW LEVEL SECURITY;

ALTER TABLE workflow_task_dependencies ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_task_dependencies FORCE ROW LEVEL SECURITY;

ALTER TABLE workflow_outputs ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_outputs FORCE ROW LEVEL SECURITY;

ALTER TABLE workflow_checkpoints ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_checkpoints FORCE ROW LEVEL SECURITY;

ALTER TABLE approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE approvals FORCE ROW LEVEL SECURITY;

ALTER TABLE approval_bindings ENABLE ROW LEVEL SECURITY;
ALTER TABLE approval_bindings FORCE ROW LEVEL SECURITY;

ALTER TABLE idempotency_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE idempotency_keys FORCE ROW LEVEL SECURITY;

ALTER TABLE provider_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE provider_ledger FORCE ROW LEVEL SECURITY;

ALTER TABLE verification_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE verification_results FORCE ROW LEVEL SECURITY;

ALTER TABLE workflow_replans ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_replans FORCE ROW LEVEL SECURITY;

ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_events FORCE ROW LEVEL SECURITY;

ALTER TABLE business_memory ENABLE ROW LEVEL SECURITY;
ALTER TABLE business_memory FORCE ROW LEVEL SECURITY;

ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE customers FORCE ROW LEVEL SECURITY;

ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders FORCE ROW LEVEL SECURITY;

ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_items FORCE ROW LEVEL SECURITY;

ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices FORCE ROW LEVEL SECURITY;

ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE products FORCE ROW LEVEL SECURITY;

-- 4. Define Row-Level Security Policies for bizcrew_app runtime role
-- Using both USING (for reading/filtering) and WITH CHECK (for insert/update validation)

DROP POLICY IF EXISTS tenant_isolation_workflows ON workflows;
CREATE POLICY tenant_isolation_workflows ON workflows
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_tasks ON workflow_tasks;
CREATE POLICY tenant_isolation_tasks ON workflow_tasks
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_deps ON workflow_task_dependencies;
CREATE POLICY tenant_isolation_deps ON workflow_task_dependencies
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_outputs ON workflow_outputs;
CREATE POLICY tenant_isolation_outputs ON workflow_outputs
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_checkpoints ON workflow_checkpoints;
CREATE POLICY tenant_isolation_checkpoints ON workflow_checkpoints
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_approvals ON approvals;
CREATE POLICY tenant_isolation_approvals ON approvals
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_bindings ON approval_bindings;
CREATE POLICY tenant_isolation_bindings ON approval_bindings
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_idempotency ON idempotency_keys;
CREATE POLICY tenant_isolation_idempotency ON idempotency_keys
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_ledger ON provider_ledger;
CREATE POLICY tenant_isolation_ledger ON provider_ledger
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_verification ON verification_results;
CREATE POLICY tenant_isolation_verification ON verification_results
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_replans ON workflow_replans;
CREATE POLICY tenant_isolation_replans ON workflow_replans
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_audit ON audit_events;
CREATE POLICY tenant_isolation_audit ON audit_events
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_memory ON business_memory;
CREATE POLICY tenant_isolation_memory ON business_memory
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_customers ON customers;
CREATE POLICY tenant_isolation_customers ON customers
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_orders ON orders;
CREATE POLICY tenant_isolation_orders ON orders
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_order_items ON order_items;
CREATE POLICY tenant_isolation_order_items ON order_items
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_invoices ON invoices;
CREATE POLICY tenant_isolation_invoices ON invoices
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

DROP POLICY IF EXISTS tenant_isolation_products ON products;
CREATE POLICY tenant_isolation_products ON products
    FOR ALL TO bizcrew_app
    USING (business_id = get_current_business_id())
    WITH CHECK (business_id = get_current_business_id());

-- 5. Least-Privilege Grants to bizcrew_app
GRANT USAGE ON SCHEMA public TO bizcrew_app;

-- Category A: Tenant Operational Tables (DML allowed, protected by RLS)
GRANT SELECT, INSERT, UPDATE, DELETE ON
    workflows,
    workflow_tasks,
    workflow_task_dependencies,
    workflow_outputs,
    workflow_checkpoints,
    approvals,
    approval_bindings,
    idempotency_keys,
    provider_ledger,
    verification_results,
    workflow_replans,
    audit_events,
    business_memory,
    customers,
    orders,
    order_items,
    invoices,
    products
TO bizcrew_app;

GRANT USAGE, SELECT ON SEQUENCE audit_events_audit_id_seq TO bizcrew_app;

-- Category B: Shared Reference & Registry Tables (Strictly Read-Only)
GRANT SELECT ON
    agent_registry,
    capability_registry,
    tool_registry,
    agent_capabilities,
    capability_tools,
    businesses,
    users,
    business_users
TO bizcrew_app;

-- Category D: LangGraph Checkpoint Tables (if present at migration time)
DO $$
BEGIN
    IF EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'checkpoints') THEN
        GRANT SELECT, INSERT, UPDATE, DELETE ON checkpoints, checkpoint_blobs, checkpoint_writes TO bizcrew_app;
        GRANT SELECT ON checkpoint_migrations TO bizcrew_app;
    END IF;
END
$$;
