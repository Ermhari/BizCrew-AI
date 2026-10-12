-- ==============================================================================
-- BizCrew AI: Migration V006__workflow_status_domain_expansion.sql
-- Description: Expand workflow status check constraint to include DENIED, UNSUPPORTED, EXPIRED, PENDING_UNVERIFIED
-- ==============================================================================

ALTER TABLE workflows DROP CONSTRAINT IF EXISTS workflows_status_check;
ALTER TABLE workflows ADD CONSTRAINT workflows_status_check CHECK (status IN (
    'CREATED', 'PLANNING', 'VALIDATING', 'READY', 'RUNNING',
    'WAITING_APPROVAL', 'VERIFYING', 'COMPLETED', 'FAILED',
    'PARTIAL', 'BLOCKED', 'NEEDS_CLARIFICATION', 'CANCELLED',
    'DENIED', 'UNSUPPORTED', 'EXPIRED', 'PENDING_UNVERIFIED'
));
