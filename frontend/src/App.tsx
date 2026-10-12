import React, { useState, useEffect, useRef } from 'react';
import {
  ViewMode,
  BusinessProfile,
  WorkflowPlan,
  ApprovalItem,
  TaskItem,
  LanguageMode
} from './types';
import { UserProfile, BusinessSummary } from './types/api';
import { Sidebar } from './components/layout/Sidebar';
import { Topbar } from './components/layout/Topbar';
import { GlobalOverviewPage } from './pages/GlobalOverviewPage';
import { BusinessDashboardPage } from './pages/BusinessDashboardPage';
import { BusinessesDirectoryPage } from './pages/BusinessesDirectoryPage';
import { FinancePage } from './pages/FinancePage';
import { WorkflowsListPage } from './pages/WorkflowsListPage';
import { ApprovalsListPage } from './pages/ApprovalsListPage';
import { ActivityHistoryPage } from './pages/ActivityHistoryPage';
import { SettingsMemoryPage } from './pages/SettingsMemoryPage';
import { InventoryViewPage } from './pages/InventoryViewPage';
import { CustomersViewPage } from './pages/CustomersViewPage';
import { SuppliersViewPage } from './pages/SuppliersViewPage';
import { HowBizCrewWorksPage } from './pages/HowBizCrewWorksPage';
import { AgentNetworkPage } from './pages/AgentNetworkPage';
import { ReportsPage } from './pages/ReportsPage';
import { MarketingPage } from './pages/MarketingPage';
import { IntegrationsPage } from './pages/IntegrationsPage';
import { BusinessRulesPage } from './pages/BusinessRulesPage';

import { WorkflowTimeline } from './components/workflow/WorkflowTimeline';
import { VerifiedResultPanel } from './components/workflow/VerifiedResultPanel';
import { ApprovalModal } from './components/workflow/ApprovalModal';
import { VoiceAssistant } from './components/voice/VoiceAssistant';

import {
  BUSINESSES_LIST,
  INITIAL_APPROVALS,
  RUNNING_WORKFLOWS,
  COMPLETED_WORKFLOW
} from './data/mockData';
import { api } from './services/api';
import { convertBackendWorkflowToPlan } from './utils/workflowConverter';

export function App() {
  const initialView = (typeof window !== 'undefined' ? new URLSearchParams(window.location.search).get('view') as ViewMode : null) || 'overview';
  const [currentView, setCurrentView] = useState<ViewMode>(initialView);
  const [activeBusiness, setActiveBusiness] = useState<BusinessProfile | null>(null);
  const [language, setLanguage] = useState<LanguageMode>('en');
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  // Authentication & Session
  const [currentUser, setCurrentUser] = useState<UserProfile | null>(api.getStoredUser());

  // Data state
  const [businesses, setBusinesses] = useState<BusinessProfile[]>(BUSINESSES_LIST);
  const [approvals, setApprovals] = useState<ApprovalItem[]>(INITIAL_APPROVALS);
  const [runningWorkflows, setRunningWorkflows] = useState<WorkflowPlan[]>(RUNNING_WORKFLOWS);
  const [activeWorkflow, setActiveWorkflow] = useState<WorkflowPlan>(COMPLETED_WORKFLOW);
  const [showVerifiedResult, setShowVerifiedResult] = useState(false);

  // Approval Modal State
  const [activeApprovalForModal, setActiveApprovalForModal] = useState<ApprovalItem | null>(null);
  const [isApprovalModalOpen, setIsApprovalModalOpen] = useState(false);

  // Alerts
  const [importantAlerts, setImportantAlerts] = useState([
    { id: 'al-1', business: 'Sri Lakshmi Stores', text: 'Supplier catalog synchronization delayed (3 retries capped)' }
  ]);

  const pollIntervalRef = useRef<any>(null);

  const stopPolling = () => {
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = null;
    }
  };

  useEffect(() => {
    return () => stopPolling();
  }, []);

  // Fetch real approvals from backend
  const refreshApprovals = async () => {
    try {
      const data = await api.listApprovals();
      if (data && Array.isArray(data)) {
        const mapped: ApprovalItem[] = data.map((a) => ({
          id: a.approval_id,
          workflow_id: a.workflow_id,
          business_id: a.business_id || activeBusiness?.id || '00000000-0000-0000-0000-000000000001',
          business_name: activeBusiness?.name || 'Sri Lakshmi Stores',
          title: a.title || 'Authorization Required',
          description: a.description || 'Consequential action requiring deterministic authorization.',
          action_type: (a.action_type || 'send') as any,
          action_label: a.action_label || 'Authorize Action',
          channel: a.channel,
          content_preview: a.content_details?.exact_hashed_content || (a.preview_data && JSON.stringify(a.preview_data)) || undefined,
          content_hash: a.content_hash,
          recipient_hash: a.recipient_hash || a.content_hash,
          expires_in: a.expires_at ? new Date(a.expires_at).toLocaleTimeString() : '15 mins',
          status: a.status as any,
          customer_count: a.content_details?.recipient_count,
          amount_inr: a.preview_data?.amount_inr
        }));
        setApprovals(mapped);
      }
    } catch (e) {
      console.warn('Approvals fetch skipped:', e);
    }
  };

  // Initial App Startup & Session Bootstrap
  useEffect(() => {
    const bootstrap = async () => {
      try {
        let user = api.getStoredUser();
        if (!user || !api.getToken()) {
          const authRes = await api.login('owner@srilakshmi.in');
          user = authRes.user;
          setCurrentUser(user);
        } else {
          setCurrentUser(user);
        }

        // Fetch real authorized businesses
        const bizList = await api.listBusinesses();
        if (bizList && bizList.length > 0) {
          const mappedBiz: BusinessProfile[] = bizList.map((b: any) => ({
            id: b.business_id || b.id || '00000000-0000-0000-0000-000000000001',
            name: b.name,
            location: b.location || 'Chennai, Tamil Nadu',
            category: b.category || 'Retail Store',
            statusText: b.statusText || 'Active Operations',
            statusType: b.statusType || 'clear',
            activeIssuesCount: b.activeIssuesCount || 0,
            monthlyRevenueInr: b.monthlyRevenueInr || 284500,
            inventoryHealthPct: b.inventoryHealthPct || 94.2
          }));
          setBusinesses(mappedBiz);

          const storedBizId = api.getActiveBusinessId();
          const targetBiz = mappedBiz.find((b: BusinessProfile) => b.id === storedBizId) || mappedBiz[0];
          setActiveBusiness(targetBiz);
          api.setActiveBusinessId(targetBiz.id);
        }

        // Refresh approvals
        await refreshApprovals();

        // Check latest workflow
        const latestWf = await api.getLatestWorkflow();
        if (latestWf) {
          const plan = convertBackendWorkflowToPlan(latestWf, activeBusiness?.name || 'Sri Lakshmi Stores');
          setActiveWorkflow(plan);
          if (latestWf.status === 'COMPLETED') setShowVerifiedResult(true);
        }
      } catch (err) {
        console.warn('Backend bootstrap fallback to mock mode:', err);
      }
    };

    bootstrap();
  }, []);

  const startPolling = (wfId: string, bizName: string) => {
    stopPolling();
    let pollCount = 0;
    pollIntervalRef.current = setInterval(async () => {
      pollCount++;
      try {
        const wf = await api.getWorkflow(wfId);
        const plan = convertBackendWorkflowToPlan(wf, bizName);
        setActiveWorkflow(plan);

        if (wf.status === 'COMPLETED') {
          stopPolling();
          setShowVerifiedResult(true);
          refreshApprovals();
        } else if (wf.status === 'WAITING_APPROVAL') {
          stopPolling();
          refreshApprovals();
        } else if (
          ['FAILED', 'DENIED', 'EXPIRED', 'CANCELLED', 'NEEDS_CLARIFICATION', 'PARTIAL'].includes(wf.status)
        ) {
          stopPolling();
          refreshApprovals();
        }
      } catch {
        if (pollCount > 20) stopPolling();
      }
    }, 1500);
  };

  // Handler: Select a specific business to drill into
  const handleSelectBusiness = (business: BusinessProfile) => {
    setActiveBusiness(business);
    api.setActiveBusinessId(business.id);
    refreshApprovals();
    setCurrentView('business_detail');
  };

  // Handler: Clear business context back to global
  const handleClearActiveBusiness = () => {
    setActiveBusiness(null);
    api.setActiveBusinessId(null);
    refreshApprovals();
    setCurrentView('overview');
  };

  // Handler: Goal created (via text or voice)
  const handleGoalSubmit = async (goalText: string, businessId?: string) => {
    const targetBiz = businesses.find((b: BusinessProfile) => b.id === businessId) || activeBusiness || businesses[0];
    setShowVerifiedResult(false);
    setCurrentView('workflows');

    try {
      const data = await api.submitGoal(goalText, targetBiz.id);
      const plan = convertBackendWorkflowToPlan(data, targetBiz.name);
      setActiveWorkflow(plan);

      if (data.status === 'COMPLETED') {
        setShowVerifiedResult(true);
        refreshApprovals();
      } else if (data.status === 'WAITING_APPROVAL') {
        refreshApprovals();
      } else if (data.status === 'RUNNING' || data.status === 'PLANNING') {
        startPolling(data.workflow_id, targetBiz.name);
      }
    } catch (err: any) {
      console.error('Goal submission error:', err);
    }
  };

  // Open Approval Modal
  const handleOpenApprovalModal = (approval: ApprovalItem) => {
    setActiveApprovalForModal(approval);
    setIsApprovalModalOpen(true);
  };

  // Handle Approval from Modal
  const handleApproveAction = async (approvalId: string) => {
    try {
      await api.approveAction(approvalId);
      setApprovals((prev) => prev.filter((a) => a.id !== approvalId));
      if (activeWorkflow && activeWorkflow.id) {
        startPolling(activeWorkflow.id, activeBusiness?.name || 'Sri Lakshmi Stores');
      }
    } catch (err) {
      console.error('Approve failed:', err);
    }
  };

  const handleRejectAction = async (approvalId: string) => {
    try {
      await api.denyAction(approvalId, 'Declined by business owner');
      setApprovals((prev) => prev.filter((a) => a.id !== approvalId));
      setActiveWorkflow((prev) => ({
        ...prev,
        status: 'denied',
        raw_status: 'DENIED',
        last_activity: 'Operation Declined'
      }));
    } catch (err) {
      console.error('Deny failed:', err);
    }
  };

  const handleClarificationSubmit = (clarificationText: string) => {
    const enrichedGoal = `${activeWorkflow.goal}. (Clarification: ${clarificationText})`;
    handleGoalSubmit(enrichedGoal, activeBusiness?.id);
  };

  const handleLogin = async (email: string) => {
    const res = await api.login(email);
    setCurrentUser(res.user);
    if (res.businesses && res.businesses.length > 0) {
      const mappedBiz: BusinessProfile[] = res.businesses.map((b: any) => ({
        id: b.business_id,
        name: b.name,
        location: b.location || 'Chennai, Tamil Nadu',
        category: b.category || 'Retail Store',
        statusText: b.statusText || 'Active Operations',
        statusType: b.statusType || 'clear',
        activeIssuesCount: b.activeIssuesCount || 0,
        monthlyRevenueInr: b.monthlyRevenueInr || 284500,
        inventoryHealthPct: b.inventoryHealthPct || 94.2
      }));
      setBusinesses(mappedBiz);
      setActiveBusiness(mappedBiz[0]);
      api.setActiveBusinessId(mappedBiz[0].id);
      refreshApprovals();
    }
  };

  const handleLogout = () => {
    api.logout();
    setCurrentUser(null);
  };

  const pendingApprovalsCount = approvals.filter((a: ApprovalItem) => a.status === 'pending').length;

  return (
    <div className="min-h-screen bg-[#fafcfb] text-gray-900 flex font-sans">
      {/* 1. Sidebar (Persistent on Desktop, Drawer on Mobile) */}
      <Sidebar
        currentView={currentView}
        onSelectView={(view) => {
          setCurrentView(view);
          if (view === 'overview') setActiveBusiness(null);
        }}
        activeBusiness={activeBusiness}
        onClearActiveBusiness={handleClearActiveBusiness}
        pendingApprovalsCount={pendingApprovalsCount}
        isMobileOpen={isSidebarOpen}
        onCloseMobile={() => setIsSidebarOpen(false)}
      />

      {/* Main Container */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* 2. Topbar (Store switcher, connected badge, date, notifications, profile) */}
        <Topbar
          activeBusiness={activeBusiness}
          businesses={businesses}
          onSelectBusiness={(biz) => {
            if (biz) {
              handleSelectBusiness(biz);
            } else {
              handleClearActiveBusiness();
            }
          }}
          pendingApprovalsCount={pendingApprovalsCount}
          onNavigateToApprovals={() => setCurrentView('approvals')}
          onToggleSidebar={() => setIsSidebarOpen(!isSidebarOpen)}
          isSidebarOpen={isSidebarOpen}
          onNavigateToSettings={() => setCurrentView('settings')}
          currentUser={currentUser}
          onLogin={handleLogin}
          onLogout={handleLogout}
        />

        {/* 3. Main Dynamic Content Area */}
        <main className="flex-1 p-4 sm:p-6 lg:p-7 overflow-y-auto">
          {/* Global Overview (Section 7) */}
          {currentView === 'overview' && (
            <GlobalOverviewPage
              businesses={businesses}
              pendingApprovals={approvals}
              runningWorkflows={runningWorkflows}
              importantAlerts={importantAlerts}
              onSelectBusiness={handleSelectBusiness}
              onOpenApproval={handleOpenApprovalModal}
              onSelectWorkflow={(wf) => {
                setActiveWorkflow(wf);
                setShowVerifiedResult(wf.status === 'completed');
                setCurrentView('workflows');
              }}
              onSubmitGoal={handleGoalSubmit}
              onNavigateToBusinesses={() => setCurrentView('businesses')}
              onNavigateToInventory={() => setCurrentView('inventory')}
              onNavigateToFinance={() => setCurrentView('finance')}
              onNavigateToMarketing={() => setCurrentView('marketing')}
              onNavigateToCustomers={() => setCurrentView('customers')}
              onNavigateToApprovals={() => setCurrentView('approvals')}
              language={language}
            />
          )}

          {/* Contextual Business Dashboard */}
          {currentView === 'business_detail' && activeBusiness && (
            <BusinessDashboardPage
              business={activeBusiness}
              approvals={approvals}
              runningWorkflows={runningWorkflows}
              onOpenApproval={handleOpenApprovalModal}
              onSelectWorkflow={(wf) => {
                setActiveWorkflow(wf);
                setShowVerifiedResult(wf.status === 'completed');
                setCurrentView('workflows');
              }}
              onSubmitGoal={handleGoalSubmit}
              onQuickAction={(action) => handleGoalSubmit(action, activeBusiness.id)}
            />
          )}

          {/* Businesses Directory (Section 8) */}
          {currentView === 'businesses' && (
            <BusinessesDirectoryPage
              businesses={businesses}
              onSelectBusiness={handleSelectBusiness}
              onAddBusiness={() => { }}
            />
          )}

          {/* Finance Analytics (Section 9) */}
          {currentView === 'finance' && (
            <FinancePage
              onTriggerGoal={(goal, bizId) => handleGoalSubmit(goal, bizId)}
            />
          )}

          {/* Inventory (Section 10) */}
          {currentView === 'inventory' && (
            <InventoryViewPage
              onPrepareReorder={(bizId) => handleGoalSubmit('Check low-stock products and prepare supplier reorder', bizId)}
            />
          )}

          {/* Customers (Section 11) */}
          {currentView === 'customers' && (
            <CustomersViewPage
              onWinbackAction={(bizId) => handleGoalSubmit('Find customers inactive over 60 days and prepare a 10% return offer', bizId)}
            />
          )}

          {/* Marketing (Section 12: Primary Sidebar Page) */}
          {currentView === 'marketing' && (
            <MarketingPage
              onTriggerGoal={(goal, bizId) => handleGoalSubmit(goal, bizId)}
              onOpenApprovalModal={() => {
                const sampleApp: ApprovalItem = approvals[0];
                if (sampleApp) handleOpenApprovalModal(sampleApp);
              }}
            />
          )}

          {/* Agents (Section 13-16: Left-to-Right Topology & 6 Fixed Agents) */}
          {currentView === 'agents' && (
            <AgentNetworkPage
              onBackToOverview={() => setCurrentView('overview')}
              onOpenApprovalModal={() => {
                const sampleApp: ApprovalItem = approvals[0];
                if (sampleApp) handleOpenApprovalModal(sampleApp);
              }}
              onSelectWorkDetail={(goal) => {
                handleGoalSubmit(goal, activeBusiness?.id || '00000000-0000-0000-0000-000000000001');
              }}
            />
          )}

          {/* Contextual Work / Task Detail Page (Section 17-19) */}
          {currentView === 'workflows' && (
            showVerifiedResult ? (
              <VerifiedResultPanel
                plan={activeWorkflow}
                onBack={() => setShowVerifiedResult(false)}
                onStartNewGoal={() => setCurrentView('overview')}
              />
            ) : (
              <WorkflowTimeline
                plan={activeWorkflow}
                onBack={() => setCurrentView('overview')}
                onOpenApprovalModal={() => {
                  const sampleApp: ApprovalItem = approvals[0] || {
                    id: activeWorkflow.approval_id || 'app-auto',
                    workflow_id: activeWorkflow.id,
                    business_id: activeWorkflow.business_id,
                    business_name: activeWorkflow.business_name,
                    title: 'Consequential Action Authorization',
                    description: 'Authorization required before proceeding with consequential action.',
                    action_type: 'send',
                    action_label: 'Authorize Consequential Action',
                    content_preview: 'Consequential action payload held at approval gate.',
                    recipient_hash: 'sha256_mock_nonce_binding',
                    expires_in: '15 mins',
                    status: 'pending'
                  };
                  handleOpenApprovalModal(sampleApp);
                }}
                onViewVerifiedResult={() => setShowVerifiedResult(true)}
                onSubmitClarification={handleClarificationSubmit}
                onRetry={() => handleGoalSubmit(activeWorkflow.goal, activeWorkflow.business_id)}
                onStartNewGoal={() => setCurrentView('overview')}
              />
            )
          )}

          {/* Approvals (Section 20) */}
          {currentView === 'approvals' && (
            <ApprovalsListPage
              approvals={approvals}
              onOpenApproval={handleOpenApprovalModal}
              onApproveDirect={handleApproveAction}
              onRejectDirect={handleRejectAction}
            />
          )}

          {/* Reports */}
          {currentView === 'reports' && (
            <ReportsPage
              onTriggerGoal={(goal, bizId) => handleGoalSubmit(goal, bizId)}
            />
          )}

          {/* Activity Log (Section 24) */}
          {currentView === 'activity' && (
            <ActivityHistoryPage />
          )}

          {/* Integrations (Connected Data Sources & Simulators) */}
          {currentView === 'integrations' && (
            <IntegrationsPage />
          )}

          {/* Business Rules (Section 25: Business Memory) */}
          {currentView === 'business_rules' && (
            <BusinessRulesPage />
          )}

          {/* Settings */}
          {currentView === 'settings' && (
            <SettingsMemoryPage />
          )}

          {/* Suppliers */}
          {currentView === 'suppliers' && (
            <SuppliersViewPage />
          )}

          {/* How BizCrew Works */}
          {currentView === 'how_it_works' && (
            <HowBizCrewWorksPage />
          )}
        </main>
      </div>

      {/* 4. Global Voice Assistant Widget (Section 22: Voice interface layer) */}
      <VoiceAssistant
        language={language}
        onPlanCreated={(goal, bizId) => handleGoalSubmit(goal, bizId)}
      />

      {/* 5. Consequential Action Approval Modal (Section 20) */}
      <ApprovalModal
        approval={activeApprovalForModal}
        isOpen={isApprovalModalOpen}
        onClose={() => setIsApprovalModalOpen(false)}
        onApprove={handleApproveAction}
        onReject={handleRejectAction}
      />
    </div>
  );
}

export default App;
