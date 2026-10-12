/**
 * BizCrew AI — Frontend API Contract Types
 * Generated directly from OpenAPI Specification (contracts/openapi.json).
 * 
 * CRITICAL RULE: Frontend never hardcodes arbitrary technical states.
 * All states, actions, and schemas are derived from this contract.
 */

// =============================================================================
// Backend State Enums & Types
// =============================================================================

export type BackendWorkflowStatus =
  | 'PLANNING'
  | 'NEEDS_CLARIFICATION'
  | 'WAITING_APPROVAL'
  | 'RUNNING'
  | 'COMPLETED'
  | 'PARTIAL'
  | 'FAILED'
  | 'CANCELLED'
  | 'DENIED'
  | 'EXPIRED'
  | 'BLOCKED'
  | 'UNSUPPORTED'
  | 'PENDING_UNVERIFIED';

export type BackendTaskStatus =
  | 'PENDING'
  | 'READY'
  | 'RUNNING'
  | 'WAITING_APPROVAL'
  | 'COMPLETED'
  | 'FAILED'
  | 'BLOCKED'
  | 'RETRYING'
  | 'DENIED'
  | 'EXPIRED'
  | 'PENDING_UNVERIFIED';

export type ActionClass = 'read' | 'draft' | 'send' | 'money' | 'modify';

export type VerificationStatus =
  | 'VERIFIED_SUCCESS'
  | 'VERIFIED_PARTIAL'
  | 'VERIFIED_FAILURE'
  | 'PENDING_UNVERIFIED'
  | 'UNVERIFIED';

// =============================================================================
// Authentication & Tenancy Models
// =============================================================================

export interface UserProfile {
  user_id: string;
  email: string;
  full_name: string;
  role: string;
}

export interface BusinessSummary {
  id?: string;
  business_id: string;
  name: string;
  slug: string;
  role: string;
  location?: string;
  category?: string;
  statusText?: string;
  statusType?: 'action' | 'clear' | 'running';
  activeIssuesCount?: number;
  monthlyRevenueInr?: number;
  inventoryHealthPct?: number;
}

export interface LoginResponse {
  token: string;
  user: UserProfile;
  businesses: BusinessSummary[];
}

// =============================================================================
// Workflow & Task Models
// =============================================================================

export interface WorkflowTaskNode {
  task_id: string;
  capability_id: string;
  agent_id: string;
  action_class: ActionClass;
  status: BackendTaskStatus;
  input_parameters: Record<string, any>;
  retry_count: number;
  max_retries?: number;
  error_message?: string | null;
  approved_ref?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  depends_on?: string[];
  output?: Record<string, any>;
}

export interface WorkflowGraphResponse {
  workflow_id: string;
  business_id: string;
  status: BackendWorkflowStatus;
  natural_language_goal: string;
  model_name?: string;
  model_version?: string;
  validation_attempts?: number;
  created_at: string;
  completed_at?: string | null;
  nodes: WorkflowTaskNode[];
  edges: { from: string; to: string }[];
  outputs?: Record<string, Record<string, any>>;
  structured_goal?: Record<string, any>;
  approval_id?: string | null;
  pending_task?: string | null;
  clarification_question?: string | null;
  reason?: string | null;
}

// =============================================================================
// Approval Models
// =============================================================================

export interface ApprovalBindingDetail {
  channel: string;
  content_hash: string;
  recipient_list_hash?: string | null;
  single_use_nonce?: string;
  is_consumed: boolean;
}

export interface ApprovalDetailResponse {
  approval_id: string;
  workflow_id: string;
  task_id: string;
  business_id?: string;
  title?: string;
  description?: string;
  action_type?: string;
  action_label?: string;
  capability_id?: string;
  channel?: string;
  content_hash: string;
  recipient_hash?: string | null;
  preview_data?: Record<string, any>;
  status: string;
  expires_at?: string | null;
  is_consumed?: boolean;
  content_details?: {
    inputs: Record<string, any>;
    exact_hashed_content: string;
    recipient_count?: number;
  };
}

// =============================================================================
// Activity & Verification Records
// =============================================================================

export interface ActivityEventItem {
  id: string;
  time: string;
  date_label: string;
  business_name: string;
  event_type: string;
  actor: string;
  description: string;
  status?: string;
  is_verified: boolean;
  technical?: {
    audit_id: number;
    event_type: string;
    actor: string;
    step: number;
    workflow_id?: string | null;
  };
}

export interface VerificationRecord {
  verification_id: string;
  workflow_id: string;
  task_id: string;
  status: VerificationStatus;
  verification_source: string;
  expected_count?: number | null;
  verified_count?: number | null;
  discrepancy_details?: Record<string, any> | null;
  verified_at: string;
}
