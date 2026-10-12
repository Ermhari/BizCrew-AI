import {
  LoginResponse,
  UserProfile,
  BusinessSummary,
  WorkflowGraphResponse,
  ApprovalDetailResponse,
  ActivityEventItem
} from '../types/api';
import {
  BUSINESSES_LIST,
  INITIAL_APPROVALS,
  RUNNING_WORKFLOWS,
  COMPLETED_WORKFLOW,
  ACTIVITY_HISTORY
} from '../data/mockData';

const TOKEN_KEY = 'bizcrew_auth_token';
const USER_KEY = 'bizcrew_user_profile';
const ACTIVE_BIZ_KEY = 'bizcrew_active_business_id';

export class ApiClient {
  private isDemoMode: boolean;

  constructor() {
    this.isDemoMode = import.meta.env.VITE_DEMO_MODE === 'true';
  }

  public getIsDemoMode(): boolean {
    return this.isDemoMode;
  }

  public setDemoMode(val: boolean) {
    this.isDemoMode = val;
  }

  public getToken(): string | null {
    return localStorage.getItem(TOKEN_KEY);
  }

  public setToken(token: string) {
    localStorage.setItem(TOKEN_KEY, token);
  }

  public getStoredUser(): UserProfile | null {
    const raw = localStorage.getItem(USER_KEY);
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  }

  public setStoredUser(user: UserProfile) {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  public getActiveBusinessId(): string | null {
    return localStorage.getItem(ACTIVE_BIZ_KEY);
  }

  public setActiveBusinessId(bizId: string | null) {
    if (bizId) {
      localStorage.setItem(ACTIVE_BIZ_KEY, bizId);
    } else {
      localStorage.removeItem(ACTIVE_BIZ_KEY);
    }
  }

  private getHeaders(): HeadersInit {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json'
    };

    const token = this.getToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const bizId = this.getActiveBusinessId();
    if (bizId) {
      headers['X-Business-ID'] = bizId;
    }

    const user = this.getStoredUser();
    if (user?.user_id) {
      headers['X-User-ID'] = user.user_id;
    }

    return headers;
  }

  /**
   * Real Authentication: POST /auth/login
   */
  public async login(email: string = 'owner@srilakshmi.in'): Promise<LoginResponse> {
    if (this.isDemoMode) {
      const demoUser: UserProfile = {
        user_id: '00000000-0000-0000-0000-000000000002',
        email,
        full_name: 'Hariharan S. (Demo Owner)',
        role: 'owner'
      };
      const demoBusinesses: BusinessSummary[] = BUSINESSES_LIST.map((b) => ({
        business_id: b.id,
        name: b.name,
        slug: b.id,
        role: 'owner',
        location: b.location,
        category: b.category,
        statusText: b.statusText,
        statusType: b.statusType,
        activeIssuesCount: b.activeIssuesCount,
        monthlyRevenueInr: b.monthlyRevenueInr,
        inventoryHealthPct: b.inventoryHealthPct
      }));

      const res: LoginResponse = {
        token: 'demo_token_mock',
        user: demoUser,
        businesses: demoBusinesses
      };
      this.setToken(res.token);
      this.setStoredUser(res.user);
      if (res.businesses.length > 0) {
        this.setActiveBusinessId(res.businesses[0].business_id);
      }
      return res;
    }

    const response = await fetch('/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email })
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Login failed' }));
      throw new Error(err.detail || 'Authentication failed');
    }

    const data: LoginResponse = await response.json();
    this.setToken(data.token);
    this.setStoredUser(data.user);
    if (data.businesses && data.businesses.length > 0 && !this.getActiveBusinessId()) {
      this.setActiveBusinessId(data.businesses[0].business_id);
    }
    return data;
  }

  /**
   * Session verification: GET /auth/me
   */
  public async getCurrentUser(): Promise<LoginResponse> {
    if (this.isDemoMode) {
      const u = this.getStoredUser() || {
        user_id: '00000000-0000-0000-0000-000000000002',
        email: 'owner@srilakshmi.in',
        full_name: 'Hariharan S. (Owner)',
        role: 'owner'
      };
      return {
        token: this.getToken() || 'demo_token',
        user: u,
        businesses: []
      };
    }

    const response = await fetch('/auth/me', {
      headers: this.getHeaders()
    });

    if (!response.ok) {
      throw new Error('Failed to verify session');
    }

    return response.json();
  }

  /**
   * List authorized businesses: GET /businesses
   */
  public async listBusinesses(): Promise<BusinessSummary[]> {
    if (this.isDemoMode) {
      return BUSINESSES_LIST.map((b) => ({
        business_id: b.id,
        name: b.name,
        slug: b.id,
        role: 'owner',
        location: b.location,
        category: b.category,
        statusText: b.statusText,
        statusType: b.statusType,
        activeIssuesCount: b.activeIssuesCount,
        monthlyRevenueInr: b.monthlyRevenueInr,
        inventoryHealthPct: b.inventoryHealthPct
      }));
    }

    const response = await fetch('/businesses', {
      headers: this.getHeaders()
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Failed to list businesses' }));
      throw new Error(err.detail || `Error fetching businesses: ${response.status}`);
    }

    return response.json();
  }

  /**
   * Fetch specific business: GET /businesses/{id}
   */
  public async getBusiness(businessId: string): Promise<BusinessSummary> {
    const response = await fetch(`/businesses/${businessId}`, {
      headers: this.getHeaders()
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Business not found' }));
      throw new Error(err.detail || `Error fetching business ${businessId}`);
    }

    return response.json();
  }

  /**
   * Submit goal: POST /workflows
   */
  public async submitGoal(goal: string, businessId?: string): Promise<WorkflowGraphResponse> {
    if (this.isDemoMode) {
      return {
        workflow_id: `wf-demo-${Date.now()}`,
        business_id: businessId || '00000000-0000-0000-0000-000000000001',
        status: 'RUNNING',
        natural_language_goal: goal,
        created_at: new Date().toISOString(),
        nodes: [],
        edges: []
      };
    }

    const targetBiz = businessId || this.getActiveBusinessId() || '00000000-0000-0000-0000-000000000001';
    const headers = {
      ...this.getHeaders(),
      'X-Business-ID': targetBiz
    };

    const response = await fetch('/workflows', {
      method: 'POST',
      headers,
      body: JSON.stringify({ goal })
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Goal submission failed' }));
      throw new Error(err.detail || `Goal submission error (${response.status})`);
    }

    return response.json();
  }

  /**
   * Get workflow by ID: GET /workflows/{id}
   */
  public async getWorkflow(workflowId: string): Promise<WorkflowGraphResponse> {
    if (this.isDemoMode) {
      return {
        workflow_id: workflowId,
        business_id: this.getActiveBusinessId() || '00000000-0000-0000-0000-000000000001',
        status: 'COMPLETED',
        natural_language_goal: 'Demo Workflow',
        created_at: new Date().toISOString(),
        nodes: [],
        edges: []
      };
    }

    const response = await fetch(`/workflows/${workflowId}`, {
      headers: this.getHeaders()
    });

    if (!response.ok) {
      throw new Error(`Failed to load workflow ${workflowId} (${response.status})`);
    }

    return response.json();
  }

  /**
   * Get latest workflow: GET /workflows/latest
   */
  public async getLatestWorkflow(): Promise<WorkflowGraphResponse | null> {
    if (this.isDemoMode) return null;

    const response = await fetch('/workflows/latest', {
      headers: this.getHeaders()
    });

    if (!response.ok) return null;
    const data = await response.json();
    return data.workflow_id ? data : null;
  }

  /**
   * List workflows: GET /workflows
   */
  public async listWorkflows(limit: number = 20): Promise<any> {
    if (this.isDemoMode) {
      return { total: RUNNING_WORKFLOWS.length, workflows: RUNNING_WORKFLOWS };
    }

    const response = await fetch(`/workflows?limit=${limit}`, {
      headers: this.getHeaders()
    });

    if (!response.ok) {
      throw new Error('Failed to list workflows');
    }

    return response.json();
  }

  /**
   * List pending approvals: GET /approvals
   */
  public async listApprovals(): Promise<ApprovalDetailResponse[]> {
    if (this.isDemoMode) {
      return INITIAL_APPROVALS.map((a) => ({
        approval_id: a.id,
        workflow_id: a.workflow_id,
        task_id: 't-demo',
        business_id: a.business_id,
        title: a.title,
        description: a.description,
        action_type: a.action_type,
        action_label: a.action_label,
        content_hash: a.recipient_hash || 'hash_demo_123',
        status: a.status,
        expires_at: a.expires_in
      }));
    }

    const response = await fetch('/approvals', {
      headers: this.getHeaders()
    });

    if (!response.ok) {
      throw new Error(`Failed to fetch approvals (${response.status})`);
    }

    return response.json();
  }

  /**
   * Get approval detail: GET /approvals/{id}
   */
  public async getApproval(approvalId: string): Promise<ApprovalDetailResponse> {
    const response = await fetch(`/approvals/${approvalId}`, {
      headers: this.getHeaders()
    });

    if (!response.ok) {
      throw new Error(`Failed to fetch approval ${approvalId}`);
    }

    return response.json();
  }

  /**
   * Approve consequential action: POST /approvals/{id}/approve
   */
  public async approveAction(approvalId: string, notes?: string): Promise<any> {
    if (this.isDemoMode) {
      return { success: true, message: 'Approved in demo mode' };
    }

    const response = await fetch(`/approvals/${approvalId}/approve`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify({ approver_notes: notes || 'Approved by store owner' })
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Approval failed' }));
      throw new Error(err.detail || 'Approval request failed');
    }

    return response.json();
  }

  /**
   * Deny consequential action: POST /approvals/{id}/deny
   */
  public async denyAction(approvalId: string, reason?: string): Promise<any> {
    if (this.isDemoMode) {
      return { success: true, message: 'Denied in demo mode' };
    }

    const response = await fetch(`/approvals/${approvalId}/deny`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify({ reason: reason || 'Declined by business owner' })
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Denial failed' }));
      throw new Error(err.detail || 'Denial request failed');
    }

    return response.json();
  }

  /**
   * Get activity history: GET /activity
   */
  public async listActivity(): Promise<ActivityEventItem[]> {
    if (this.isDemoMode) {
      return ACTIVITY_HISTORY.map((a) => ({
        id: a.id,
        time: a.time,
        date_label: a.date_label,
        business_name: a.business_name,
        event_type: a.description,
        actor: 'Agent',
        description: a.description,
        status: a.result,
        is_verified: !!a.is_verified,
        technical: a.technical
          ? {
              audit_id: 1,
              event_type: a.description,
              actor: a.technical.agent,
              step: 1,
              workflow_id: null
            }
          : undefined
      }));
    }

    const response = await fetch('/activity', {
      headers: this.getHeaders()
    });

    if (!response.ok) {
      throw new Error(`Failed to fetch activity history (${response.status})`);
    }

    return response.json();
  }

  public logout() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    localStorage.removeItem(ACTIVE_BIZ_KEY);
  }
}

export const api = new ApiClient();
