-- BizCrew AI: PostgreSQL Row-Level Security (RLS) Defense-in-Depth Script
-- Phase 4.1 Hardening
--
-- Notice:
-- In production, BizCrew operates an application-level tenant isolation model
-- enforced deterministically via TenantContext and Repository layer parameterization.
-- PostgreSQL RLS provides a secondary defense-in-depth layer when non-superuser
-- application roles connect with `app.current_business_id` set in session configuration.

-- 1. Helper function to read tenant context from PostgreSQL session
CREATE OR REPLACE FUNCTION get_current_business_id() RETURNS UUID AS $$
BEGIN
    RETURN NULLIF(current_setting('app.current_business_id', true), '')::UUID;
EXCEPTION
    WHEN OTHERS THEN
        RETURN NULL;
END;
$$ LANGUAGE plpgsql STABLE;

-- 2. Enable RLS on core tenant-scoped tables
ALTER TABLE workflows ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_task_dependencies ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE idempotency_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE provider_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE verification_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE approval_bindings ENABLE ROW LEVEL SECURITY;
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE inventory_levels ENABLE ROW LEVEL SECURITY;
ALTER TABLE campaign_records ENABLE ROW LEVEL SECURITY;

-- 3. Define Row Level Security Policies
-- Workflows Policy
DROP POLICY IF EXISTS tenant_isolation_workflows ON workflows;
CREATE POLICY tenant_isolation_workflows ON workflows
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Workflow Tasks Policy
DROP POLICY IF EXISTS tenant_isolation_tasks ON workflow_tasks;
CREATE POLICY tenant_isolation_tasks ON workflow_tasks
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Workflow Dependencies Policy
DROP POLICY IF EXISTS tenant_isolation_deps ON workflow_task_dependencies;
CREATE POLICY tenant_isolation_deps ON workflow_task_dependencies
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Audit Events Policy
DROP POLICY IF EXISTS tenant_isolation_audit ON audit_events;
CREATE POLICY tenant_isolation_audit ON audit_events
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Idempotency Keys Policy
DROP POLICY IF EXISTS tenant_isolation_idempotency ON idempotency_keys;
CREATE POLICY tenant_isolation_idempotency ON idempotency_keys
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Provider Ledger Policy
DROP POLICY IF EXISTS tenant_isolation_ledger ON provider_ledger;
CREATE POLICY tenant_isolation_ledger ON provider_ledger
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Verification Results Policy
DROP POLICY IF EXISTS tenant_isolation_verification ON verification_results;
CREATE POLICY tenant_isolation_verification ON verification_results
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Approvals Policy
DROP POLICY IF EXISTS tenant_isolation_approvals ON approvals;
CREATE POLICY tenant_isolation_approvals ON approvals
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Approval Bindings Policy
DROP POLICY IF EXISTS tenant_isolation_bindings ON approval_bindings;
CREATE POLICY tenant_isolation_bindings ON approval_bindings
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Customers Policy
DROP POLICY IF EXISTS tenant_isolation_customers ON customers;
CREATE POLICY tenant_isolation_customers ON customers
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Orders Policy
DROP POLICY IF EXISTS tenant_isolation_orders ON orders;
CREATE POLICY tenant_isolation_orders ON orders
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);

-- Products Policy
DROP POLICY IF EXISTS tenant_isolation_products ON products;
CREATE POLICY tenant_isolation_products ON products
    FOR ALL
    USING (business_id = get_current_business_id() OR get_current_business_id() IS NULL);
