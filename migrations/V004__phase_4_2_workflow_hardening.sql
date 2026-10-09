-- ==============================================================================
-- BizCrew AI: Migration V004__phase_4_2_workflow_hardening.sql
-- Description: Workflow Task State Hardening (retry_at column and complete deterministic status domain)
-- ==============================================================================

-- 1. Add missing retry_at column for bounded exponential backoff scheduling
ALTER TABLE workflow_tasks ADD COLUMN IF NOT EXISTS retry_at TIMESTAMPTZ NULL;

-- 2. Drop legacy status check constraint if present and enforce complete 13-status domain
ALTER TABLE workflow_tasks DROP CONSTRAINT IF EXISTS workflow_tasks_status_check;
ALTER TABLE workflow_tasks ADD CONSTRAINT workflow_tasks_status_check CHECK (status IN (
    'PENDING', 'READY', 'RUNNING', 'WAITING_APPROVAL', 'RETRYING',
    'COMPLETED', 'FAILED', 'BLOCKED', 'SKIPPED', 'CANCELLED',
    'DENIED', 'EXPIRED', 'PENDING_UNVERIFIED'
));
