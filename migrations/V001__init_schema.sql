-- ==============================================================================
-- BizCrew AI: Migration V001__init_schema.sql
-- Description: Baseline PostgreSQL Relational Schema
-- Tables: 21 Tables covering Multi-Tenancy, Registries, Memory, Workflows, 
--         Approvals, Idempotency, Provider Ledger, Verification, and Audit.
-- Database Decision: PostgreSQL (RLS Deferred for MVP)
-- ==============================================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ------------------------------------------------------------------------------
-- 1. TENANCY & AUTHENTICATION
-- ------------------------------------------------------------------------------

CREATE TABLE businesses (
    business_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) NOT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL CHECK (role IN ('owner', 'manager', 'operator', 'auditor')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE business_users (
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    tenant_role VARCHAR(50) NOT NULL CHECK (tenant_role IN ('owner', 'admin', 'operator', 'viewer')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (business_id, user_id)
);

CREATE INDEX idx_business_users_user ON business_users(user_id);

-- ------------------------------------------------------------------------------
-- 2. BUSINESS MEMORY (Persistent Tenant Scoped Rules)
-- ------------------------------------------------------------------------------

CREATE TABLE business_memory (
    memory_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    category VARCHAR(50) NOT NULL CHECK (category IN ('rule', 'discount_limit', 'supplier', 'communication', 'preference')),
    key VARCHAR(100) NOT NULL,
    value_text TEXT NULL,
    value_numeric NUMERIC(12, 4) NULL,
    value_json JSONB NULL,
    confirmed_by_user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    version INTEGER NOT NULL DEFAULT 1,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_business_memory_key UNIQUE (business_id, category, key, version)
);

CREATE INDEX idx_business_memory_lookup ON business_memory(business_id, category, is_active);

-- ------------------------------------------------------------------------------
-- 3. STATIC PLATFORM REGISTRIES
-- ------------------------------------------------------------------------------

CREATE TABLE agent_registry (
    agent_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    layer VARCHAR(30) NOT NULL CHECK (layer IN ('control_plane', 'worker_agent')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    registry_version VARCHAR(20) NOT NULL DEFAULT '1.0.0',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE capability_registry (
    capability_id VARCHAR(50) PRIMARY KEY,
    action_class VARCHAR(20) NOT NULL CHECK (action_class IN ('read', 'draft', 'send', 'money', 'modify')),
    description TEXT NOT NULL,
    requires_approval BOOLEAN NOT NULL,
    input_schema JSONB NOT NULL,
    output_schema JSONB NOT NULL,
    data_scopes TEXT[] NOT NULL,
    verification_rule VARCHAR(100) NOT NULL,
    registry_version VARCHAR(20) NOT NULL DEFAULT '1.0.0',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE agent_capabilities (
    agent_id VARCHAR(50) NOT NULL REFERENCES agent_registry(agent_id),
    capability_id VARCHAR(50) NOT NULL REFERENCES capability_registry(capability_id),
    registry_version VARCHAR(20) NOT NULL DEFAULT '1.0.0',
    PRIMARY KEY (agent_id, capability_id, registry_version)
);

CREATE TABLE tool_registry (
    tool_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    connector_type VARCHAR(30) NOT NULL CHECK (connector_type IN ('database', 'calculation', 'synthesis', 'ui', 'email', 'messaging', 'social', 'supply_chain', 'file')),
    is_simulated BOOLEAN NOT NULL DEFAULT FALSE,
    supports_failure_injection BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE capability_tools (
    capability_id VARCHAR(50) NOT NULL REFERENCES capability_registry(capability_id),
    tool_id VARCHAR(50) NOT NULL REFERENCES tool_registry(tool_id),
    is_default BOOLEAN NOT NULL DEFAULT TRUE,
    registry_version VARCHAR(20) NOT NULL DEFAULT '1.0.0',
    PRIMARY KEY (capability_id, tool_id, registry_version)
);

-- ------------------------------------------------------------------------------
-- 4. WORKFLOW CORE & EXECUTION GRAPH
-- ------------------------------------------------------------------------------

CREATE TABLE workflows (
    workflow_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    created_by_user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    natural_language_goal TEXT NOT NULL,
    structured_goal JSONB NULL,
    status VARCHAR(30) NOT NULL CHECK (status IN (
        'CREATED', 'PLANNING', 'VALIDATING', 'READY', 'RUNNING',
        'WAITING_APPROVAL', 'VERIFYING', 'COMPLETED', 'FAILED',
        'PARTIAL', 'BLOCKED', 'NEEDS_CLARIFICATION', 'CANCELLED'
    )),
    validation_attempts INTEGER NOT NULL DEFAULT 0 CHECK (validation_attempts <= 2),
    replan_count INTEGER NOT NULL DEFAULT 0 CHECK (replan_count <= 1),
    registry_version VARCHAR(20) NOT NULL,
    model_version VARCHAR(50) NOT NULL DEFAULT 'glm-5.3-flash',
    prompt_version VARCHAR(20) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ NULL
);

CREATE INDEX idx_workflows_tenant_status ON workflows(business_id, status, created_at DESC);

CREATE TABLE workflow_tasks (
    workflow_id UUID NOT NULL REFERENCES workflows(workflow_id) ON DELETE RESTRICT,
    task_id VARCHAR(50) NOT NULL,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    capability_id VARCHAR(50) NOT NULL REFERENCES capability_registry(capability_id),
    agent_id VARCHAR(50) NOT NULL REFERENCES agent_registry(agent_id),
    action_class VARCHAR(20) NOT NULL CHECK (action_class IN ('read', 'draft', 'send', 'money', 'modify')),
    status VARCHAR(30) NOT NULL CHECK (status IN (
        'PENDING', 'READY', 'RUNNING', 'WAITING_APPROVAL', 'RETRYING',
        'COMPLETED', 'FAILED', 'BLOCKED', 'SKIPPED', 'CANCELLED'
    )),
    input_parameters JSONB NOT NULL,
    retry_count INTEGER NOT NULL DEFAULT 0,
    max_retries INTEGER NOT NULL DEFAULT 3,
    error_message TEXT NULL,
    approved_ref VARCHAR(100) NULL,
    started_at TIMESTAMPTZ NULL,
    completed_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (workflow_id, task_id)
);

CREATE INDEX idx_workflow_tasks_lookup ON workflow_tasks(workflow_id, status);

CREATE TABLE workflow_task_dependencies (
    workflow_id UUID NOT NULL REFERENCES workflows(workflow_id) ON DELETE RESTRICT,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    task_id VARCHAR(50) NOT NULL,
    depends_on_task_id VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (workflow_id, task_id, depends_on_task_id),
    CONSTRAINT chk_no_self_dependency CHECK (task_id <> depends_on_task_id),
    FOREIGN KEY (workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id) ON DELETE RESTRICT,
    FOREIGN KEY (workflow_id, depends_on_task_id) REFERENCES workflow_tasks(workflow_id, task_id) ON DELETE RESTRICT
);

CREATE INDEX idx_task_deps_lookup ON workflow_task_dependencies(workflow_id, depends_on_task_id);

CREATE TABLE workflow_outputs (
    output_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workflow_id UUID NOT NULL,
    task_id VARCHAR(50) NOT NULL,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    field_name VARCHAR(100) NOT NULL,
    output_data JSONB NOT NULL,
    item_count INTEGER NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id) ON DELETE RESTRICT,
    CONSTRAINT uq_workflow_output_field UNIQUE (workflow_id, task_id, field_name)
);

CREATE TABLE workflow_checkpoints (
    checkpoint_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workflow_id UUID NOT NULL REFERENCES workflows(workflow_id) ON DELETE RESTRICT,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    step_number INTEGER NOT NULL,
    last_completed_task_id VARCHAR(50) NOT NULL,
    snapshot_state JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_workflow_checkpoint_step UNIQUE (workflow_id, step_number)
);

-- ------------------------------------------------------------------------------
-- 5. SAFETY & APPROVAL GATES
-- ------------------------------------------------------------------------------

CREATE TABLE approvals (
    approval_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    workflow_id UUID NOT NULL REFERENCES workflows(workflow_id) ON DELETE RESTRICT,
    task_id VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('WAITING_APPROVAL', 'APPROVED', 'DENIED', 'EXPIRED')),
    decided_by_user_id UUID NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    decision_reason TEXT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    decided_at TIMESTAMPTZ NULL,
    FOREIGN KEY (workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id) ON DELETE RESTRICT
);

CREATE INDEX idx_approvals_pending ON approvals(business_id, status, expires_at);

CREATE TABLE approval_bindings (
    binding_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    approval_id UUID NOT NULL UNIQUE REFERENCES approvals(approval_id) ON DELETE RESTRICT,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    workflow_id UUID NOT NULL,
    task_id VARCHAR(50) NOT NULL,
    capability_id VARCHAR(50) NOT NULL REFERENCES capability_registry(capability_id),
    channel VARCHAR(50) NOT NULL,
    content_hash CHAR(64) NOT NULL,
    recipient_list_hash CHAR(64) NULL,
    single_use_nonce VARCHAR(64) NOT NULL UNIQUE,
    is_consumed BOOLEAN NOT NULL DEFAULT FALSE,
    consumed_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id) ON DELETE RESTRICT
);

CREATE INDEX idx_approval_bindings_nonce ON approval_bindings(single_use_nonce);

-- ------------------------------------------------------------------------------
-- 6. EXECUTION TRACKING, RELIABILITY & IDEMPOTENCY
-- ------------------------------------------------------------------------------

CREATE TABLE idempotency_keys (
    idempotency_key VARCHAR(255) PRIMARY KEY,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    workflow_id UUID NOT NULL REFERENCES workflows(workflow_id) ON DELETE RESTRICT,
    task_id VARCHAR(50) NOT NULL,
    recipient_id VARCHAR(100) NULL,
    operation_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('INTENT_RECORDED', 'EXECUTED', 'FAILED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    executed_at TIMESTAMPTZ NULL,
    FOREIGN KEY (workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id) ON DELETE RESTRICT
);

CREATE INDEX idx_idempotency_lookup ON idempotency_keys(business_id, idempotency_key);

CREATE TABLE provider_ledger (
    ledger_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    workflow_id UUID NOT NULL REFERENCES workflows(workflow_id) ON DELETE RESTRICT,
    task_id VARCHAR(50) NOT NULL,
    tool_id VARCHAR(50) NOT NULL REFERENCES tool_registry(tool_id),
    idempotency_key VARCHAR(255) NOT NULL REFERENCES idempotency_keys(idempotency_key),
    recipient_identifier VARCHAR(150) NULL,
    dispatch_status VARCHAR(20) NOT NULL CHECK (dispatch_status IN ('PENDING', 'ACCEPTED', 'DELIVERED', 'FAILED', 'UNKNOWN', 'UNVERIFIED')),
    external_reference_id VARCHAR(255) NULL,
    response_payload JSONB NULL,
    error_details TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id) ON DELETE RESTRICT
);

CREATE INDEX idx_provider_ledger_key ON provider_ledger(idempotency_key, dispatch_status);

-- ------------------------------------------------------------------------------
-- 7. INDEPENDENT VERIFICATION & RE-PLANNING
-- ------------------------------------------------------------------------------

CREATE TABLE verification_results (
    verification_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    workflow_id UUID NOT NULL REFERENCES workflows(workflow_id) ON DELETE RESTRICT,
    task_id VARCHAR(50) NULL,
    verification_rule VARCHAR(100) NOT NULL,
    source_type VARCHAR(50) NOT NULL CHECK (source_type IN (
        'database_reread', 'simulator_ledger', 'supplier_ledger', 'provider_status_feed', 
        'sql_reaggregation', 'business_rule_validation', 'deterministic_calculation',
        'schema_validation', 'ui_response_received'
    )),
    status VARCHAR(30) NOT NULL CHECK (status IN ('VERIFIED_SUCCESS', 'VERIFIED_PARTIAL', 'VERIFIED_FAILURE', 'PENDING_UNVERIFIED')),
    expected_count INTEGER NULL,
    verified_count INTEGER NULL,
    discrepancy_details JSONB NULL,
    verified_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_verification_wf ON verification_results(workflow_id, status);

CREATE TABLE workflow_replans (
    replan_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    workflow_id UUID NOT NULL UNIQUE REFERENCES workflows(workflow_id) ON DELETE RESTRICT,
    triggering_task_id VARCHAR(50) NOT NULL,
    triggering_error TEXT NOT NULL,
    preserved_task_ids TEXT[] NOT NULL,
    new_task_ids TEXT[] NOT NULL,
    replan_rationale TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 8. APPEND-ONLY AUDIT EVENT LOG
-- ------------------------------------------------------------------------------

CREATE TABLE audit_events (
    audit_id BIGSERIAL PRIMARY KEY,
    business_id UUID NOT NULL REFERENCES businesses(business_id) ON DELETE RESTRICT,
    workflow_id UUID NULL REFERENCES workflows(workflow_id) ON DELETE RESTRICT,
    step INTEGER NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    actor VARCHAR(100) NOT NULL,
    payload_json JSONB NOT NULL,
    prompt_hash CHAR(64) NULL,
    response_hash CHAR(64) NULL,
    registry_version VARCHAR(20) NOT NULL,
    model_version VARCHAR(50) NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_events_wf_step ON audit_events(workflow_id, step);
CREATE INDEX idx_audit_events_tenant_time ON audit_events(business_id, timestamp DESC);
