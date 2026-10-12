import React, { useState } from 'react';
import {
  ViewMode,
  BusinessProfile,
  WorkflowPlan,
  ApprovalItem,
  TaskItem,
  LanguageMode
} from './types';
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

export function App() {
  const [currentView, setCurrentView] = useState<ViewMode>('overview');
  const [activeBusiness, setActiveBusiness] = useState<BusinessProfile | null>(null);
  const [language, setLanguage] = useState<LanguageMode>('en');
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  // State for data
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

  // Handler: Select a specific business to drill into
  const handleSelectBusiness = (business: BusinessProfile) => {
    setActiveBusiness(business);
    setCurrentView('business_detail');
  };

  // Handler: Clear business context back to global
  const handleClearActiveBusiness = () => {
    setActiveBusiness(null);
    setCurrentView('overview');
  };

  // Handler: Goal created (via text or voice)
  const handleGoalSubmit = (goalText: string, businessId: string) => {
    const targetBiz = businesses.find((b: BusinessProfile) => b.id === businessId) || businesses[0];

    const newPlan: WorkflowPlan = {
      id: `wf-${Date.now().toString().slice(-4)}`,
      business_id: targetBiz.id,
      business_name: targetBiz.name,
      goal: goalText,
      status: 'running',
      started_at: 'Just now',
      last_activity: 'Selected agents executing validated plan',
      affected_items_count: 142,
      affected_items_label: 'items',
      tasks: [
        {
          id: 't-new-1',
          task_number: 1,
          title: 'Understand request & identify customers',
          description: 'Queried recent buyers matching goal criteria from database repository.',
          status: 'completed',
          specialist_label: 'Customer Agent',
          result_summary: '142 customer accounts identified',
          verification_status: 'VERIFIED',
          verification_notes: ['Customer count matched database re-aggregation query'],
          technical: {
            agent: 'customer_agent',
            capability: 'segment_customers',
            action_class: 'read',
            tool: 'postgres_repo.customers',
            data_scope: `tenant:${targetBiz.id}:customers`,
            verification_method: 'ledger_reaggregation',
            execution_time_ms: 840,
            tenant_id: `biz_${targetBiz.id}_01`
          }
        },
        {
          id: 't-new-2',
          task_number: 2,
          title: 'Check inventory stock buffer',
          description: 'Checked current stock levels against safe sales velocity buffer.',
          status: 'completed',
          specialist_label: 'Inventory Agent',
          result_summary: '84 units available in store warehouse',
          verification_status: 'VERIFIED',
          verification_notes: ['Physical inventory counts matched warehouse database read'],
          technical: {
            agent: 'inventory_agent',
            capability: 'get_stock_level',
            action_class: 'read',
            tool: 'postgres_repo.inventory',
            data_scope: `tenant:${targetBiz.id}:stock`,
            verification_method: 'ledger_reaggregation',
            execution_time_ms: 920,
            tenant_id: `biz_${targetBiz.id}_01`
          }
        },
        {
          id: 't-new-3',
          task_number: 3,
          title: 'Review pricing and margin guardrails',
          description: 'Verified that proposed offer respects the 15% discount limit policy.',
          status: 'completed',
          specialist_label: 'Finance Agent',
          result_summary: 'Gross margin maintained at 34.2%',
          verification_status: 'VERIFIED',
          technical: {
            agent: 'finance_agent',
            capability: 'check_discount_guardrail',
            action_class: 'read',
            tool: 'policy_bound_checker',
            data_scope: `tenant:${targetBiz.id}:finance`,
            verification_method: 'deterministic_formula',
            execution_time_ms: 310,
            tenant_id: `biz_${targetBiz.id}_01`
          }
        },
        {
          id: 't-new-4',
          task_number: 4,
          title: 'Create offer and promotional template',
          description: 'Composed offer copy for WhatsApp broadcast.',
          status: 'completed',
          specialist_label: 'Marketing Agent',
          result_summary: 'Offer created: ₹250 flat off on bulk bundle',
          verification_status: 'VERIFIED',
        },
        {
          id: 't-new-5',
          task_number: 5,
          title: 'Request owner approval',
          description: 'Consequential action (SEND broadcast to 142 clients) halted at deterministic gate.',
          status: 'awaiting_approval',
          requires_approval: true,
          specialist_label: 'BizCrew Approval Gate',
          result_summary: 'Waiting for your authorization',
          technical: {
            agent: 'approval_gate',
            capability: 'verify_authorization_token',
            action_class: 'send',
            tool: 'hmac_sha256_verifier',
            data_scope: `tenant:${targetBiz.id}:approvals`,
            verification_method: 'single_use_nonce_validation',
            execution_time_ms: 120,
            tenant_id: `biz_${targetBiz.id}_01`
          }
        },
        {
          id: 't-new-6',
          task_number: 6,
          title: 'Publish and verify delivery',
          description: 'Transmit messages via WhatsApp connector and verify with delivery ledger.',
          status: 'pending',
          specialist_label: 'Communication Agent',
        }
      ]
    };

    setActiveWorkflow(newPlan);
    setShowVerifiedResult(false);
    setCurrentView('workflows');

    // Synchronize with backend dynamic workflow engine
    fetch('/workflows', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        goal: goalText,
        business_id: '00000000-0000-0000-0000-000000000001'
      })
    })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data && data.workflow_id) {
          localStorage.setItem('bizcrew_latest_workflow', JSON.stringify(data));
        }
      })
      .catch(() => {});
  };

  // Open Approval Modal
  const handleOpenApprovalModal = (approval: ApprovalItem) => {
    setActiveApprovalForModal(approval);
    setIsApprovalModalOpen(true);
  };

  // Handle Approval from Modal
  const handleApproveAction = (approvalId: string) => {
    setApprovals(approvals.filter((a: ApprovalItem) => a.id !== approvalId));

    // Update active workflow
    const updatedTasks = activeWorkflow.tasks.map((t: TaskItem) => {
      if (t.status === 'awaiting_approval') {
        return {
          ...t,
          status: 'completed' as const,
          result_summary: 'Approved by Hari (Owner) with single-use nonce'
        };
      }
      if (t.task_number === 6) {
        return {
          ...t,
          status: 'completed' as const,
          result_summary: '142 messages dispatched to WhatsApp connector · Reconciled in ledger',
          verification_status: 'VERIFIED' as const,
          verification_notes: ['Outbound delivery receipt matched cryptographic nonce hash']
        };
      }
      return t;
    });

    const completedWf: WorkflowPlan = {
      ...activeWorkflow,
      status: 'completed',
      last_activity: 'Completed & Independently Verified',
      result_summary: '142 recipients reached · Verified against WhatsApp delivery receipts',
      tasks: updatedTasks
    };

    setActiveWorkflow(completedWf);
    setShowVerifiedResult(true);
    setCurrentView('workflows');
  };

  const handleRejectAction = (approvalId: string) => {
    setApprovals(approvals.filter((a: ApprovalItem) => a.id !== approvalId));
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
                handleGoalSubmit(goal, 'biz-lakshmi');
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
                    id: 'app-auto',
                    workflow_id: activeWorkflow.id,
                    business_id: activeWorkflow.business_id,
                    business_name: activeWorkflow.business_name,
                    title: 'Supplier order authorization',
                    description: 'Authorization required before placing purchase order for 50 bags Ponni Rice.',
                    action_type: 'money',
                    action_label: 'Place supplier order',
                    supplier_name: 'Thanjavur Mills Co.',
                    amount_inr: 18500,
                    products_count: 1,
                    content_preview: 'Purchase Order PO-7821 for 50 bags Ponni Boiled Rice 25kg. Net 30 terms.',
                    recipient_hash: 'thanjavur_mills_nonce_hash',
                    expires_in: 'Today, 6:00 PM',
                    status: 'pending'
                  };
                  handleOpenApprovalModal(sampleApp);
                }}
                onViewVerifiedResult={() => setShowVerifiedResult(true)}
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
        businessName={activeBusiness?.name || 'Sri Lakshmi Stores'}
        businessId={activeBusiness?.id || '00000000-0000-0000-0000-000000000001'}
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
