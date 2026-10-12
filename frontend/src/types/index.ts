// BizCrew AI: Core Types
// Architecture: Quiet luxury + intelligent business software + autonomous operations

export type ViewMode = 
  | 'overview'
  | 'businesses'
  | 'business_detail'
  | 'finance'
  | 'inventory'
  | 'sales'
  | 'customers'
  | 'marketing'
  | 'agents'
  | 'workflows'
  | 'approvals'
  | 'reports'
  | 'activity'
  | 'integrations'
  | 'business_rules'
  | 'settings'
  | 'suppliers'
  | 'how_it_works';

export type LanguageMode = 'en' | 'ta' | 'thanglish';

export interface MarketingOffer {
  id: string;
  title: string;
  promotion: string;
  validity: string;
  products: string;
  status: 'Draft' | 'Ready' | 'Waiting approval' | 'Active' | 'Expired' | 'Archived';
  claimedCount?: number;
  revenueGeneratedInr?: number;
}

export interface MarketingCampaign {
  id: string;
  name: string;
  platform: 'WhatsApp' | 'Instagram' | 'SMS' | 'Facebook';
  audience: string;
  offer: string;
  status: 'Draft' | 'Scheduled' | 'Waiting approval' | 'Active' | 'Completed';
  budgetInr?: number;
  reach?: number;
}

export interface PostedAd {
  id: string;
  title: string;
  creativeUrl?: string;
  creativePlaceholderBg: string;
  platform: 'Instagram' | 'Facebook' | 'WhatsApp';
  postedDate: string;
  caption: string;
  publicationStatus: 'Published' | 'Pending Verification' | 'Archived';
  metrics?: {
    impressions: number;
    clicks: number;
    verifiedOrders: number;
  };
}

export interface BusinessProfile {
  id: string;
  name: string;
  location: string;
  category: string;
  statusText: string;
  statusType: 'action' | 'clear' | 'running';
  activeIssuesCount: number;
  monthlyRevenueInr: number;
  inventoryHealthPct: number;
}

export interface TaskItem {
  id: string;
  task_number: number;
  title: string;
  description: string;
  status: 'pending' | 'running' | 'completed' | 'awaiting_approval' | 'failed';
  specialist_label: string;
  result_summary?: string;
  data_used?: string;
  requires_approval?: boolean;
  approval_status?: 'pending' | 'approved' | 'rejected';
  verification_status?: 'VERIFIED' | 'VERIFIED_PARTIAL' | 'PENDING_VERIFICATION' | 'UNVERIFIED';
  verification_notes?: string[];
  // Technical details (for progressive disclosure)
  technical?: {
    agent: string;
    capability: string;
    action_class: 'read' | 'draft' | 'send' | 'money' | 'modify';
    tool: string;
    data_scope: string;
    verification_method: string;
    execution_time_ms: number;
    tenant_id: string;
  };
}

export interface WorkflowPlan {
  id: string;
  business_id: string;
  business_name: string;
  goal: string;
  status: 'running' | 'needs_approval' | 'completed' | 'partial' | 'failed' | 'planning' | 'needs_clarification' | 'denied' | 'expired' | 'cancelled' | string;
  raw_status?: string;
  started_at: string;
  last_activity: string;
  tasks: TaskItem[];
  result_summary?: string;
  affected_items_label?: string;
  affected_items_count?: number;
  clarification_question?: string | null;
  approval_id?: string | null;
}

export interface ApprovalItem {
  id: string;
  workflow_id: string;
  business_id: string;
  business_name: string;
  title: string;
  description: string;
  action_type: 'money' | 'send' | 'modify' | string;
  action_label: string;
  supplier_name?: string;
  amount_inr?: number;
  products_count?: number;
  customer_count?: number;
  channel?: string;
  content_preview?: string;
  content_hash?: string;
  recipient_hash: string;
  expires_in: string;
  status: 'pending' | 'approved' | 'rejected' | string;
  content_details?: {
    inputs: Record<string, any>;
    exact_hashed_content: string;
    recipient_count?: number;
  };
}

export interface ReceivableItem {
  id: string;
  customer: string;
  amount_inr: number;
  due_date: string;
  overdue_days: number;
  status: 'overdue' | 'pending';
}

export interface ProductProfitabilityItem {
  id: string;
  name: string;
  revenue: number;
  cost: number;
  gross_profit: number;
  margin_pct: number;
  units: number;
  is_deteriorating?: boolean;
}

export interface SupplierItem {
  id: string;
  name: string;
  purchase_volume: number;
  avg_cost: number;
  cost_change_pct: number;
  products: string[];
}

export interface FinanceData {
  revenue_inr: number;
  revenue_change_pct: number;
  expenses_inr: number;
  expenses_change_pct: number;
  profit_inr: number;
  profit_change_pct: number;
  profit_margin_pct: number;
  margin_change_pp: number;
  cash_in: number;
  cash_out: number;
  net_cash_flow: number;
  cash_position: number;
  expense_categories: { name: string; pct: number; amount_inr: number }[];
  profit_structure: {
    revenue: number;
    cogs: number;
    gross_profit: number;
    opex: number;
    net_profit: number;
    margin_pct: number;
  };
  receivables: ReceivableItem[];
  products: ProductProfitabilityItem[];
  suppliers: SupplierItem[];
  bizcrew_noticed: {
    id: string;
    observation: string;
    evidence: string;
    suggested_action: string;
    action_goal: string;
  }[];
  profit_improvement: {
    id: string;
    category: string;
    problem: string;
    evidence: string;
    potential_action: string;
    goal: string;
  }[];
}

export interface ActivityEvent {
  id: string;
  time: string;
  date_label: string;
  business_name: string;
  description: string;
  result?: string;
  is_verified?: boolean;
  technical?: {
    agent: string;
    capability: string;
    tool: string;
    execution_ms: number;
  };
}

export interface VoiceAssistantState {
  status: 'idle' | 'listening' | 'processing' | 'understood';
  transcript: string;
  target_business_name: string;
  tasks_count: number;
  approval_needed: boolean;
}
