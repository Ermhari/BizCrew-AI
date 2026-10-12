import { BackendWorkflowStatus, BackendTaskStatus } from '../types/api';

export interface StateMappingEntry {
  status: BackendWorkflowStatus;
  plainLabel: string;
  badgeVariant: 'green' | 'amber' | 'red' | 'blue' | 'purple' | 'gray';
  availableActions: string[];
  description: string;
}

export const WORKFLOW_STATE_MAP: Record<BackendWorkflowStatus, StateMappingEntry> = {
  NEEDS_CLARIFICATION: {
    status: 'NEEDS_CLARIFICATION',
    plainLabel: 'More Information Needed',
    badgeVariant: 'purple',
    availableActions: ['provide_clarification', 'cancel'],
    description: 'BizCrew needs additional details before building a safe execution plan.'
  },
  WAITING_APPROVAL: {
    status: 'WAITING_APPROVAL',
    plainLabel: 'Waiting for Your Authorization',
    badgeVariant: 'amber',
    availableActions: ['review_and_approve', 'deny'],
    description: 'A consequential action (message broadcast, financial order, or state modification) requires your explicit sign-off.'
  },
  DENIED: {
    status: 'DENIED',
    plainLabel: 'Operation Declined',
    badgeVariant: 'red',
    availableActions: ['try_new_goal'],
    description: 'The requested action was denied and safely terminated without external side effects.'
  },
  EXPIRED: {
    status: 'EXPIRED',
    plainLabel: 'Authorization Timed Out',
    badgeVariant: 'amber',
    availableActions: ['retry', 'try_new_goal'],
    description: 'The authorization window expired. Sensitive consequential tokens are deterministically invalidated.'
  },
  CANCELLED: {
    status: 'CANCELLED',
    plainLabel: 'Cancelled',
    badgeVariant: 'gray',
    availableActions: ['try_new_goal'],
    description: 'Workflow was cancelled by user request.'
  },
  FAILED: {
    status: 'FAILED',
    plainLabel: 'Unable to Complete',
    badgeVariant: 'red',
    availableActions: ['retry', 'try_new_goal'],
    description: 'The workflow encountered an unrecoverable failure or exhausted allowed retries.'
  },
  PARTIAL: {
    status: 'PARTIAL',
    plainLabel: 'Partially Completed',
    badgeVariant: 'amber',
    availableActions: ['view_results', 'retry_remaining'],
    description: 'Some tasks finished successfully, but recovery bounds were reached for remaining actions.'
  },
  PENDING_UNVERIFIED: {
    status: 'PENDING_UNVERIFIED',
    plainLabel: 'Pending Delivery Confirmation',
    badgeVariant: 'blue',
    availableActions: ['check_status'],
    description: 'Outbound dispatch completed; awaiting external provider webhook or status reconciliation.'
  },
  COMPLETED: {
    status: 'COMPLETED',
    plainLabel: 'Completed & Verified',
    badgeVariant: 'green',
    availableActions: ['view_results', 'try_new_goal'],
    description: 'All steps executed successfully and verified against independent ledger records.'
  },
  PLANNING: {
    status: 'PLANNING',
    plainLabel: 'Planning Workflow',
    badgeVariant: 'blue',
    availableActions: ['cancel'],
    description: 'Reasoning model is formulating an authorized DAG plan.'
  },
  RUNNING: {
    status: 'RUNNING',
    plainLabel: 'In Progress',
    badgeVariant: 'blue',
    availableActions: ['cancel'],
    description: 'Specialist agents are actively executing tasks according to topological order.'
  },
  BLOCKED: {
    status: 'BLOCKED',
    plainLabel: 'Blocked by Dependency',
    badgeVariant: 'amber',
    availableActions: ['cancel'],
    description: 'Task is waiting for prerequisite outputs to complete.'
  },
  UNSUPPORTED: {
    status: 'UNSUPPORTED',
    plainLabel: 'Goal Not Supported',
    badgeVariant: 'gray',
    availableActions: ['try_new_goal'],
    description: 'The requested goal cannot be fulfilled by available registered capabilities.'
  }
};

export interface TaskStateMappingEntry {
  status: BackendTaskStatus;
  plainLabel: string;
  badgeVariant: 'green' | 'amber' | 'red' | 'blue' | 'gray';
  icon: string;
}

export const TASK_STATE_MAP: Record<BackendTaskStatus, TaskStateMappingEntry> = {
  PENDING: {
    status: 'PENDING',
    plainLabel: 'Queued',
    badgeVariant: 'gray',
    icon: '○'
  },
  READY: {
    status: 'READY',
    plainLabel: 'Ready to Run',
    badgeVariant: 'blue',
    icon: '→'
  },
  RUNNING: {
    status: 'RUNNING',
    plainLabel: 'Executing',
    badgeVariant: 'blue',
    icon: '⏳'
  },
  WAITING_APPROVAL: {
    status: 'WAITING_APPROVAL',
    plainLabel: 'Authorization Needed',
    badgeVariant: 'amber',
    icon: '🔒'
  },
  COMPLETED: {
    status: 'COMPLETED',
    plainLabel: 'Completed & Verified',
    badgeVariant: 'green',
    icon: '✓'
  },
  FAILED: {
    status: 'FAILED',
    plainLabel: 'Failed',
    badgeVariant: 'red',
    icon: '✗'
  },
  BLOCKED: {
    status: 'BLOCKED',
    plainLabel: 'Waiting on Previous Step',
    badgeVariant: 'gray',
    icon: '○'
  },
  RETRYING: {
    status: 'RETRYING',
    plainLabel: 'Retrying Recovery',
    badgeVariant: 'amber',
    icon: '🔄'
  },
  DENIED: {
    status: 'DENIED',
    plainLabel: 'Declined by Owner',
    badgeVariant: 'red',
    icon: '✗'
  },
  EXPIRED: {
    status: 'EXPIRED',
    plainLabel: 'Approval Expired',
    badgeVariant: 'amber',
    icon: '⏰'
  },
  PENDING_UNVERIFIED: {
    status: 'PENDING_UNVERIFIED',
    plainLabel: 'Awaiting External Confirmation',
    badgeVariant: 'blue',
    icon: '⏳'
  }
};

export function getWorkflowStateMeta(status: BackendWorkflowStatus | string): StateMappingEntry {
  const norm = (status || '').toUpperCase() as BackendWorkflowStatus;
  return (
    WORKFLOW_STATE_MAP[norm] || {
      status: 'RUNNING',
      plainLabel: status || 'In Progress',
      badgeVariant: 'blue',
      availableActions: ['cancel'],
      description: 'Workflow execution in progress.'
    }
  );
}

export function getTaskStateMeta(status: BackendTaskStatus | string): TaskStateMappingEntry {
  const norm = (status || '').toUpperCase() as BackendTaskStatus;
  return (
    TASK_STATE_MAP[norm] || {
      status: 'PENDING',
      plainLabel: status || 'Queued',
      badgeVariant: 'gray',
      icon: '○'
    }
  );
}
