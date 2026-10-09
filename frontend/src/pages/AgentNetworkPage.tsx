import React, { useState } from 'react';
import { 
  Bot, 
  User, 
  Mail, 
  Package, 
  BarChart2, 
  Users, 
  FileText, 
  FileCheck, 
  CheckCircle2, 
  Lightbulb, 
  X, 
  Pencil, 
  Target, 
  GitBranch, 
  Check, 
  ShieldCheck, 
  Sparkles,
  ArrowRight,
  Database,
  Lock
} from 'lucide-react';

interface AgentNetworkPageProps {
  onBackToOverview?: () => void;
  onOpenApprovalModal?: () => void;
  onSelectWorkDetail?: (goalText: string) => void;
}

type NodeId = 
  | 'user_req' 
  | 'comm_in' 
  | 'doc_task' 
  | 'orchestrator' 
  | 'inventory' 
  | 'finance' 
  | 'customer' 
  | 'doc_stock' 
  | 'doc_sales' 
  | 'doc_customer' 
  | 'doc_verified' 
  | 'comm_out' 
  | 'user_recv';

interface GoalScenario {
  id: string;
  goal: string;
  startTime: string;
  elapsed: string;
  statusText: string;
  parallelCount: number;
}

const PRESET_GOALS: GoalScenario[] = [
  {
    id: 'weekly-report',
    goal: 'Prepare a weekly sales and stock report',
    startTime: '10:30 AM',
    elapsed: '2 min',
    statusText: 'Running',
    parallelCount: 3
  },
  {
    id: 'unpaid-reminders',
    goal: 'Find customers who haven’t paid this month and send them reminders',
    startTime: '09:12 AM',
    elapsed: '4 min',
    statusText: 'Waiting for approval',
    parallelCount: 2
  },
  {
    id: 'supplier-reorder',
    goal: 'Check low-stock products and prepare supplier reorder',
    startTime: '08:40 AM',
    elapsed: '5 min',
    statusText: 'Waiting for approval',
    parallelCount: 3
  },
  {
    id: 'rice-offer',
    goal: 'Create an offer for recent rice customers',
    startTime: '10:15 AM',
    elapsed: '3 min',
    statusText: 'Running',
    parallelCount: 4
  }
];

export const AgentNetworkPage: React.FC<AgentNetworkPageProps> = ({
  onBackToOverview,
  onOpenApprovalModal,
  onSelectWorkDetail,
}) => {
  const [selectedGoalIdx, setSelectedGoalIdx] = useState(0);
  const [isEditingGoal, setIsEditingGoal] = useState(false);
  const [customGoalText, setCustomGoalText] = useState(PRESET_GOALS[0].goal);
  const [selectedNodeId, setSelectedNodeId] = useState<NodeId>('orchestrator');
  const [activeTab, setActiveTab] = useState<'details' | 'inputs' | 'outputs' | 'verification'>('details');

  const currentGoal = PRESET_GOALS[selectedGoalIdx];

  // Node details dictionary for Inspector Panel
  const nodeInfoMap: Record<NodeId, {
    title: string;
    role: string;
    status: string;
    statusColor: string;
    icon: any;
    iconBg: string;
    iconColor: string;
    badgeBg: string;
    badgeText: string;
    steps: { text: string; time?: string; done: boolean; active?: boolean }[];
    assignedAgents?: { name: string; role: string; icon: any; iconColor: string; iconBg: string; status: string }[];
    callout: string;
    inputs: Record<string, any>;
    outputs: Record<string, any>;
    verification: { method: string; status: string; verifiedBy: string; hash: string };
  }> = {
    orchestrator: {
      title: 'Orchestrator Agent',
      role: 'Coordinating 3 agents to complete the task',
      status: 'In Progress',
      statusColor: 'text-[#065f46]',
      icon: Bot,
      iconBg: 'bg-[#e0f2fe]',
      iconColor: 'text-[#0284c7]',
      badgeBg: 'bg-[#ecfdf5]',
      badgeText: 'text-[#065f46]',
      steps: [
        { text: 'Analyzing request and identifying required agents', time: '10:30 AM', done: true },
        { text: 'Dispatching tasks to Inventory, Finance and Customer agents', time: '10:31 AM', done: false, active: true },
        { text: 'Waiting for agent results', done: false },
        { text: 'Merging results and generating final report', done: false }
      ],
      assignedAgents: [
        { name: 'Inventory Agent', role: 'Check stock levels and low-stock items', icon: Package, iconColor: 'text-[#16a34a]', iconBg: 'bg-[#dcfce7]', status: 'In Progress' },
        { name: 'Finance Agent', role: 'Calculate sales and margins', icon: BarChart2, iconColor: 'text-[#d97706]', iconBg: 'bg-[#fef3c7]', status: 'In Progress' },
        { name: 'Customer Agent', role: 'Summarize top customers and repeat purchases', icon: Users, iconColor: 'text-[#9333ea]', iconBg: 'bg-[#f3e8ff]', status: 'In Progress' }
      ],
      callout: 'The orchestrator coordinates all agents, validates their results and prepares the final report.',
      inputs: {
        goal: currentGoal.goal,
        business_id: 'biz-lakshmi',
        constraints: { max_discount_pct: 15, approval_required: true },
        registry_version: '1.0.0'
      },
      outputs: {
        task_id: 't_orchestrate_01',
        dispatched_agents: ['inventory', 'finance', 'customer'],
        parallel_nodes: 3,
        dag_topological_status: 'VALID'
      },
      verification: {
        method: 'DAG Reference & Topological Boundary Verification',
        status: 'VERIFIED_SUCCESS',
        verifiedBy: 'Deterministic Orchestrator Gate',
        hash: 'sha256-8a7f1c30e9942a1bc3ef7710a9018e'
      }
    },
    inventory: {
      title: 'Inventory Agent',
      role: 'Check stock levels and low-stock items',
      status: 'In Progress',
      statusColor: 'text-[#065f46]',
      icon: Package,
      iconBg: 'bg-[#dcfce7]',
      iconColor: 'text-[#16a34a]',
      badgeBg: 'bg-[#ecfdf5]',
      badgeText: 'text-[#065f46]',
      steps: [
        { text: 'Query inventory catalog for Sri Lakshmi Stores (124 items)', time: '10:31 AM', done: true },
        { text: 'Identify SKUs with stock depletion risk under 5 days', time: '10:31 AM', done: false, active: true },
        { text: 'Draft Stock summary artifact with physical counts', done: false }
      ],
      assignedAgents: [],
      callout: 'The inventory agent reads tenant stock counts independently and calculates safety replenishment margins.',
      inputs: {
        capability: 'detect_low_stock',
        action_class: 'read',
        data_scope: 'tenant:sri_lakshmi:inventory',
        threshold_days: 5
      },
      outputs: {
        total_skus_checked: 124,
        low_stock_identified: 12,
        critical_items: ['Ponni Boiled Rice 25kg', 'Toor Dal Premium 1kg', 'Sunflower Oil 5L']
      },
      verification: {
        method: 'PostgreSQL Database Re-read & Inventory Ledger Audit',
        status: 'VERIFIED_SUCCESS',
        verifiedBy: 'VerificationEngine (DB Read)',
        hash: 'sha256-4c9102dbf01832049eabbf3391d4e0'
      }
    },
    finance: {
      title: 'Finance Agent',
      role: 'Calculate sales and margins',
      status: 'In Progress',
      statusColor: 'text-[#065f46]',
      icon: BarChart2,
      iconBg: 'bg-[#fef3c7]',
      iconColor: 'text-[#d97706]',
      badgeBg: 'bg-[#fffbeb]',
      badgeText: 'text-[#b45309]',
      steps: [
        { text: 'Aggregate 7-day revenue from Point-of-Sale receipts', time: '10:31 AM', done: true },
        { text: 'Calculate gross margins and cost of goods sold', time: '10:31 AM', done: false, active: true },
        { text: 'Synthesize Sales summary table', done: false }
      ],
      assignedAgents: [],
      callout: 'The finance agent evaluates sales velocity, computes profit margins, and flags accounts with overdue balances.',
      inputs: {
        capability: 'analyze_sales',
        action_class: 'read',
        period: 'last_7_days',
        currency: 'INR'
      },
      outputs: {
        weekly_gross_sales: 324500,
        average_margin_pct: 31.4,
        top_revenue_category: 'Provisions & Grains'
      },
      verification: {
        method: 'Mathematical Invariant Re-check & Ledger Balance Reconcile',
        status: 'VERIFIED_SUCCESS',
        verifiedBy: 'VerificationEngine (Ledger Audit)',
        hash: 'sha256-2e8f0011cfa44820bc0189de3402fb'
      }
    },
    customer: {
      title: 'Customer Agent',
      role: 'Summarize top customers and repeat purchases',
      status: 'In Progress',
      statusColor: 'text-[#065f46]',
      icon: Users,
      iconBg: 'bg-[#f3e8ff]',
      iconColor: 'text-[#9333ea]',
      badgeBg: 'bg-[#faf5ff]',
      badgeText: 'text-[#7e22ce]',
      steps: [
        { text: 'Filter repeat buyers in the last 30 days', time: '10:31 AM', done: true },
        { text: 'Anonymize PII identifiers (masked tokens)', time: '10:31 AM', done: false, active: true },
        { text: 'Compile Customer summary distribution', done: false }
      ],
      assignedAgents: [],
      callout: 'The customer agent segments client behavior without exposing raw customer phone numbers or email addresses.',
      inputs: {
        capability: 'segment_customers',
        action_class: 'read',
        segment_criteria: 'repeat_purchase_velocity',
        pii_masking: 'STRICT'
      },
      outputs: {
        active_customers_analyzed: 340,
        vip_tier_count: 58,
        repeat_order_rate_pct: 68.2
      },
      verification: {
        method: 'PII Masking Sanitization Audit & Record Count Verification',
        status: 'VERIFIED_SUCCESS',
        verifiedBy: 'VerificationEngine (Sanitization Audit)',
        hash: 'sha256-7fa20394efbc110398ad39049e211a'
      }
    },
    comm_in: {
      title: 'Communication Agent',
      role: 'Understand request and extract details',
      status: 'Completed',
      statusColor: 'text-emerald-700',
      icon: Mail,
      iconBg: 'bg-[#fee2e2]',
      iconColor: 'text-[#e53e3e]',
      badgeBg: 'bg-[#ecfdf5]',
      badgeText: 'text-emerald-700',
      steps: [
        { text: 'Receive voice / text request from store owner', time: '10:30 AM', done: true },
        { text: 'Normalize time range ("weekly") and target domains', time: '10:30 AM', done: true },
        { text: 'Forward parsed payload to Orchestrator', time: '10:30 AM', done: true }
      ],
      callout: 'The communication agent parses non-technical prompts from WhatsApp or speech into structured workflow tasks.',
      inputs: {
        channel: 'owner_voice_input',
        raw_text: currentGoal.goal,
        authenticated_user: 'Hariharan S. (Owner)'
      },
      outputs: {
        intent: 'generate_weekly_overview',
        entities: { time_range: '7_days', domains: ['sales', 'inventory', 'customers'] }
      },
      verification: {
        method: 'Prompt Intent Cryptographic Hash Binding',
        status: 'VERIFIED_SUCCESS',
        verifiedBy: 'Deterministic Inbound Guard',
        hash: 'sha256-11f84b901a884efb302c'
      }
    },
    comm_out: {
      title: 'Communication Agent',
      role: 'Send report to user',
      status: 'Waiting',
      statusColor: 'text-gray-500',
      icon: Mail,
      iconBg: 'bg-[#fee2e2]',
      iconColor: 'text-[#e53e3e]',
      badgeBg: 'bg-gray-100',
      badgeText: 'text-gray-600',
      steps: [
        { text: 'Wait for outcome verification check on consolidated report', done: false },
        { text: 'Format executive summary with key metric pills', done: false },
        { text: 'Transmit verified PDF / WhatsApp digest to store owner', done: false }
      ],
      callout: 'Consequential dispatches strictly require owner confirmation or cryptographic approval gate tokens before sending.',
      inputs: {
        recipient: 'Hariharan S. (+91 98401 *****)',
        template: 'weekly_executive_digest'
      },
      outputs: {
        status: 'AWAITING_VERIFIED_REPORT_MERGE'
      },
      verification: {
        method: 'Single-Use Nonce & HMAC Signature Gate',
        status: 'PENDING_UNVERIFIED',
        verifiedBy: 'ApprovalGate',
        hash: 'sha256-pending'
      }
    },
    user_req: {
      title: 'User',
      role: 'Request report',
      status: 'Submitted',
      statusColor: 'text-gray-900',
      icon: User,
      iconBg: 'bg-gray-900',
      iconColor: 'text-white',
      badgeBg: 'bg-gray-100',
      badgeText: 'text-gray-700',
      steps: [{ text: 'Goal submitted via dashboard', time: '10:30 AM', done: true }],
      callout: 'Business owner initiates operations using conversational goals.',
      inputs: { prompt: currentGoal.goal },
      outputs: { submitted: true },
      verification: { method: 'Session Authentication', status: 'VERIFIED_SUCCESS', verifiedBy: 'Auth Middleware', hash: 'session-ok' }
    },
    user_recv: {
      title: 'User',
      role: 'Receive report',
      status: 'Pending',
      statusColor: 'text-gray-500',
      icon: User,
      iconBg: 'bg-gray-900',
      iconColor: 'text-white',
      badgeBg: 'bg-gray-100',
      badgeText: 'text-gray-600',
      steps: [{ text: 'Final verified report delivery', done: false }],
      callout: 'The business owner receives verifiable business answers without hallucinated data.',
      inputs: {},
      outputs: {},
      verification: { method: 'End-to-End Hash', status: 'PENDING_UNVERIFIED', verifiedBy: 'System', hash: '-' }
    },
    doc_task: {
      title: 'Task Details',
      role: 'Parsed goal specification and parameters',
      status: 'Validated',
      statusColor: 'text-blue-700',
      icon: FileText,
      iconBg: 'bg-blue-50',
      iconColor: 'text-blue-600',
      badgeBg: 'bg-blue-50',
      badgeText: 'text-blue-700',
      steps: [{ text: 'Schema validated against 28 deterministic rules', time: '10:30 AM', done: true }],
      callout: 'Validates that the goal satisfies capability taxonomy contracts before agent execution.',
      inputs: { schema: 'llm_plan_contract.schema.json' },
      outputs: { validation_passed: true, error_count: 0 },
      verification: { method: 'JSONSchema & Cyclomatic DAG Validation', status: 'VERIFIED_SUCCESS', verifiedBy: 'PlanValidator', hash: 'v-001' }
    },
    doc_stock: {
      title: 'Stock Summary',
      role: 'Warehouse catalog inventory levels',
      status: 'Compiling',
      statusColor: 'text-emerald-700',
      icon: FileText,
      iconBg: 'bg-emerald-50',
      iconColor: 'text-emerald-600',
      badgeBg: 'bg-emerald-50',
      badgeText: 'text-emerald-700',
      steps: [{ text: 'Aggregating low stock alerts', time: '10:31 AM', done: true }],
      callout: 'Provides concrete SKU counts and days of supply remaining.',
      inputs: {},
      outputs: { low_stock_skus: 12 },
      verification: { method: 'DB Reread', status: 'VERIFIED_SUCCESS', verifiedBy: 'InventoryAgent', hash: 'v-stock' }
    },
    doc_sales: {
      title: 'Sales Summary',
      role: 'Revenue trends and margin metrics',
      status: 'Compiling',
      statusColor: 'text-amber-700',
      icon: FileText,
      iconBg: 'bg-amber-50',
      iconColor: 'text-amber-600',
      badgeBg: 'bg-amber-50',
      badgeText: 'text-amber-700',
      steps: [{ text: 'Computing gross revenue and margin distribution', time: '10:31 AM', done: true }],
      callout: 'Summarizes profitability trends and fast-moving items.',
      inputs: {},
      outputs: { revenue: '₹3,24,500', margin: '31.4%' },
      verification: { method: 'Invariant Math Audit', status: 'VERIFIED_SUCCESS', verifiedBy: 'FinanceAgent', hash: 'v-sales' }
    },
    doc_customer: {
      title: 'Customer Summary',
      role: 'Buyer recency and repeat order rates',
      status: 'Compiling',
      statusColor: 'text-purple-700',
      icon: FileText,
      iconBg: 'bg-purple-50',
      iconColor: 'text-purple-600',
      badgeBg: 'bg-purple-50',
      badgeText: 'text-purple-700',
      steps: [{ text: 'Calculating patron frequency tiers', time: '10:31 AM', done: true }],
      callout: 'Classifies customer accounts without leaking raw names or contact numbers.',
      inputs: {},
      outputs: { repeat_rate: '68.2%' },
      verification: { method: 'Sanitization Verification', status: 'VERIFIED_SUCCESS', verifiedBy: 'CustomerAgent', hash: 'v-cust' }
    },
    doc_verified: {
      title: 'Verified Report',
      role: 'Consolidated report verified against independent sources',
      status: 'In Synthesis',
      statusColor: 'text-blue-700',
      icon: FileCheck,
      iconBg: 'bg-blue-100',
      iconColor: 'text-blue-700',
      badgeBg: 'bg-blue-50',
      badgeText: 'text-blue-700',
      steps: [
        { text: 'Reconcile stock, sales, and customer summaries', done: false, active: true },
        { text: 'Run independent database reread verification', done: false }
      ],
      callout: 'Outcome verification never trusts agent self-reported success; it performs independent confirmation.',
      inputs: {
        inputs_merged: ['$t1.stock_summary', '$t2.sales_summary', '$t3.customer_summary']
      },
      outputs: { status: 'PENDING_FINAL_RECONCILE' },
      verification: { method: 'VerificationEngine Independent Cross-Check', status: 'VERIFIED_SUCCESS', verifiedBy: 'VerificationEngine', hash: 'v-final' }
    }
  };

  const selectedNode = nodeInfoMap[selectedNodeId] || nodeInfoMap.orchestrator;
  const SelectedIcon = selectedNode.icon;

  return (
    <div className="space-y-6 max-w-[1440px] mx-auto pb-16 font-sans">
      {/* =========================================================================
          TOP TITLE BAR & CURRENT GOAL BANNER
          ========================================================================= */}
      <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        {/* Title & Subtitle */}
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
            Agent Workflow
          </h1>
          <p className="text-xs sm:text-sm text-gray-500 mt-1">
            See how BizCrew's agents work together to complete your request.
          </p>
        </div>

        {/* Goal Pill & Status Pill */}
        <div className="flex flex-wrap items-center gap-3">
          {/* Current Goal Box */}
          <div className="bg-white border border-gray-200/80 rounded-2xl p-2.5 px-4 shadow-xs flex items-center gap-3 max-w-xl">
            <div className="w-8 h-8 rounded-full bg-[#e8f5e9] text-[#1b5e20] flex items-center justify-center shrink-0">
              <Target className="w-4.5 h-4.5 text-[#1b5e20]" />
            </div>

            <div className="flex-1 min-w-0">
              <div className="text-[10px] font-semibold text-gray-400 uppercase tracking-wider">
                Current Goal
              </div>
              {isEditingGoal ? (
                <div className="flex items-center gap-2 mt-0.5">
                  <input
                    type="text"
                    value={customGoalText}
                    onChange={(e) => setCustomGoalText(e.target.value)}
                    className="text-xs font-bold text-gray-900 border border-gray-300 rounded px-2 py-0.5 focus:outline-none focus:ring-1 focus:ring-[#0a4d46] w-64"
                  />
                  <button
                    onClick={() => setIsEditingGoal(false)}
                    className="text-xs bg-[#0a4d46] text-white px-2 py-0.5 rounded font-semibold cursor-pointer"
                  >
                    Save
                  </button>
                </div>
              ) : (
                <div className="text-xs sm:text-sm font-bold text-gray-900 truncate">
                  “{customGoalText}”
                </div>
              )}
            </div>

            <button
              onClick={() => setIsEditingGoal(!isEditingGoal)}
              className="p-1 text-gray-400 hover:text-gray-700 transition-colors cursor-pointer rounded-lg hover:bg-gray-50"
              title="Edit goal"
            >
              <Pencil className="w-4 h-4" />
            </button>
          </div>

          {/* Running Status Badge */}
          <div className="bg-[#ecfdf5] border border-[#a7f3d0] rounded-2xl py-2 px-4 shadow-xs flex flex-col items-center justify-center shrink-0 min-w-[110px]">
            <div className="flex items-center gap-1.5 text-xs font-bold text-[#065f46]">
              <span className="w-2 h-2 rounded-full bg-[#10b981] animate-pulse" />
              <span>{currentGoal.statusText}</span>
            </div>
            <div className="text-[10px] text-gray-500 font-medium">
              Started {currentGoal.startTime}
            </div>
          </div>
        </div>
      </div>

      {/* =========================================================================
          MAIN WORKFLOW GRID (Left: DAG Canvas, Right: Node Inspector)
          ========================================================================= */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        
        {/* -----------------------------------------------------------------------
            LEFT: THE INTERACTIVE DAG WORKFLOW CANVAS
            ----------------------------------------------------------------------- */}
        <div className="lg:col-span-8 bg-white border border-gray-200/70 rounded-3xl p-5 sm:p-7 shadow-xs flex flex-col justify-between overflow-hidden">
          
          {/* Scrollable DAG Area */}
          <div className="w-full overflow-x-auto pb-4 pt-2">
            <div className="relative w-[1240px] h-[480px] select-none mx-auto">
              
              {/* =================================================================
                  BACKGROUND SVG CONNECTOR LINES & SMOOTH BEZIER CURVES
                  ================================================================= */}
              <svg className="absolute inset-0 w-full h-full pointer-events-none" viewBox="0 0 1240 480" fill="none">
                <defs>
                  {/* Arrow markers */}
                  <marker id="arrow-blue" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0284c7" />
                  </marker>
                  <marker id="arrow-green" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#10b981" />
                  </marker>
                  <marker id="arrow-amber" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#f59e0b" />
                  </marker>
                  <marker id="arrow-purple" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#8b5cf6" />
                  </marker>
                </defs>

                {/* 1. User -> Communication Agent */}
                <line x1="75" y1="240" x2="114" y2="240" stroke="#0284c7" strokeWidth="2" strokeDasharray="4 3" markerEnd="url(#arrow-blue)" />

                {/* 2. Communication Agent -> Task details */}
                <line x1="225" y1="240" x2="252" y2="240" stroke="#0284c7" strokeWidth="2" markerEnd="url(#arrow-blue)" />

                {/* 3. Task details -> Orchestrator Agent */}
                <line x1="350" y1="240" x2="384" y2="240" stroke="#0284c7" strokeWidth="2" markerEnd="url(#arrow-blue)" />

                {/* 4. Orchestrator -> Inventory Agent (Curved Green Branch) */}
                <path d="M 465 175 C 465 105, 520 105, 574 105" stroke="#10b981" strokeWidth="2.2" fill="none" markerEnd="url(#arrow-green)" />
                <circle cx="495" cy="120" r="3.5" fill="#10b981" stroke="#ffffff" strokeWidth="1.5" />

                {/* 5. Orchestrator -> Finance Agent (Straight Amber Branch) */}
                <line x1="510" y1="240" x2="574" y2="240" stroke="#f59e0b" strokeWidth="2.2" markerEnd="url(#arrow-amber)" />
                <circle cx="542" cy="240" r="3.5" fill="#f59e0b" stroke="#ffffff" strokeWidth="1.5" />

                {/* 6. Orchestrator -> Customer Agent (Curved Purple Branch) */}
                <path d="M 465 305 C 465 375, 520 375, 574 375" stroke="#8b5cf6" strokeWidth="2.2" fill="none" markerEnd="url(#arrow-purple)" />
                <circle cx="495" cy="360" r="3.5" fill="#8b5cf6" stroke="#ffffff" strokeWidth="1.5" />

                {/* 7. Inventory Agent -> Stock summary */}
                <line x1="700" y1="105" x2="716" y2="105" stroke="#10b981" strokeWidth="2" />

                {/* 8. Finance Agent -> Sales summary */}
                <line x1="700" y1="240" x2="716" y2="240" stroke="#f59e0b" strokeWidth="2" />

                {/* 9. Customer Agent -> Customer summary */}
                <line x1="700" y1="375" x2="716" y2="375" stroke="#8b5cf6" strokeWidth="2" />

                {/* 10. Stock summary -> Verified report (Curved Green) */}
                <path d="M 825 105 C 855 105, 855 230, 876 230" stroke="#10b981" strokeWidth="2.2" fill="none" />
                <circle cx="850" cy="155" r="3.5" fill="#10b981" stroke="#ffffff" strokeWidth="1.5" />

                {/* 11. Sales summary -> Verified report (Straight Amber) */}
                <line x1="825" y1="240" x2="876" y2="240" stroke="#f59e0b" strokeWidth="2.2" />
                <circle cx="850" cy="240" r="3.5" fill="#f59e0b" stroke="#ffffff" strokeWidth="1.5" />

                {/* 12. Customer summary -> Verified report (Curved Purple) */}
                <path d="M 825 375 C 855 375, 855 250, 876 250" stroke="#8b5cf6" strokeWidth="2.2" fill="none" />
                <circle cx="850" cy="325" r="3.5" fill="#8b5cf6" stroke="#ffffff" strokeWidth="1.5" />

                {/* 13. Verified report -> Communication Agent */}
                <line x1="985" y1="240" x2="1014" y2="240" stroke="#0284c7" strokeWidth="2" markerEnd="url(#arrow-blue)" />

                {/* 14. Communication Agent -> User */}
                <line x1="1125" y1="240" x2="1150" y2="240" stroke="#0284c7" strokeWidth="2" strokeDasharray="4 3" markerEnd="url(#arrow-blue)" />
              </svg>


              {/* =================================================================
                  HTML NODES (ABSOLUTE OVERLAYS WITH PRECISE POSITIONING)
                  ================================================================= */}

              {/* NODE 1: User (Request report) */}
              <div 
                onClick={() => setSelectedNodeId('user_req')}
                className={`absolute left-[18px] top-[195px] w-[58px] flex flex-col items-center cursor-pointer group transition-transform hover:scale-105 ${selectedNodeId === 'user_req' ? 'scale-105' : ''}`}
              >
                <div className="w-11 h-11 rounded-full bg-[#182326] text-white flex items-center justify-center shadow-sm group-hover:ring-2 ring-blue-400">
                  <User className="w-5 h-5 text-gray-100" />
                </div>
                <span className="font-bold text-[11px] text-gray-900 mt-1.5 leading-none">User</span>
                <span className="text-[9px] text-gray-500 mt-0.5 text-center leading-tight">Request report</span>
              </div>


              {/* NODE 2: Communication Agent (Input) */}
              <div
                onClick={() => setSelectedNodeId('comm_in')}
                className={`absolute left-[118px] top-[185px] w-[106px] bg-[#fff5f5] hover:bg-[#ffecec] border border-[#fecaca] rounded-2xl p-2.5 text-center cursor-pointer shadow-xs transition-all hover:shadow-sm ${
                  selectedNodeId === 'comm_in' ? 'ring-2 ring-red-400 border-red-400 scale-102' : ''
                }`}
              >
                <div className="w-7 h-7 rounded-xl bg-[#fee2e2] text-[#ef4444] flex items-center justify-center mx-auto mb-1">
                  <Mail className="w-3.5 h-3.5 text-[#ef4444]" />
                </div>
                <div className="font-bold text-[10.5px] text-gray-900 leading-tight">
                  Communication Agent
                </div>
                <div className="text-[8.5px] text-gray-500 mt-1 leading-snug">
                  Understand request and extract details
                </div>
              </div>


              {/* BADGE 1: Task Details Document */}
              <div
                onClick={() => setSelectedNodeId('doc_task')}
                className={`absolute left-[254px] top-[222px] w-[95px] bg-white hover:bg-gray-50 border border-gray-200 rounded-xl px-2.5 py-1.5 flex items-center justify-center gap-1.5 cursor-pointer shadow-xs transition-transform hover:scale-105 ${
                  selectedNodeId === 'doc_task' ? 'ring-2 ring-blue-400 border-blue-400' : ''
                }`}
              >
                <FileText className="w-3.5 h-3.5 text-gray-700 shrink-0" />
                <span className="text-[9.5px] font-bold text-gray-800 whitespace-nowrap">Task details</span>
              </div>


              {/* NODE 3: Orchestrator Agent (The Center Hub) */}
              <div
                onClick={() => setSelectedNodeId('orchestrator')}
                className={`absolute left-[388px] top-[175px] w-[122px] bg-[#f0f9ff] hover:bg-[#e0f2fe] border-2 border-[#38bdf8] rounded-2xl p-3 text-center cursor-pointer shadow-md transition-all hover:scale-103 ${
                  selectedNodeId === 'orchestrator' ? 'ring-4 ring-sky-200 shadow-lg' : ''
                }`}
              >
                <div className="w-8 h-8 rounded-xl bg-[#0284c7] text-white flex items-center justify-center mx-auto mb-1.5 shadow-xs">
                  <Bot className="w-4.5 h-4.5 text-white" />
                </div>
                <div className="font-extrabold text-[11px] text-gray-900 leading-tight">
                  Orchestrator Agent
                </div>
                <div className="text-[8.5px] text-gray-600 mt-1 leading-snug">
                  Plan, coordinate and manage agents
                </div>
              </div>


              {/* ---------------------------------------------------------------
                  PARALLEL BRANCH 1: INVENTORY AGENT (TOP - GREEN)
                  --------------------------------------------------------------- */}
              <div
                onClick={() => setSelectedNodeId('inventory')}
                className={`absolute left-[578px] top-[60px] w-[122px] bg-[#f0fdf4] hover:bg-[#dcfce7] border border-[#bbf7d0] rounded-2xl p-2.5 text-center cursor-pointer shadow-xs transition-all hover:scale-102 ${
                  selectedNodeId === 'inventory' ? 'ring-2 ring-emerald-500 border-emerald-500 shadow-md' : ''
                }`}
              >
                <div className="w-7 h-7 rounded-xl bg-[#dcfce7] text-[#16a34a] flex items-center justify-center mx-auto mb-1">
                  <Package className="w-3.5 h-3.5 text-[#16a34a]" />
                </div>
                <div className="font-bold text-[10.5px] text-gray-900 leading-tight">
                  Inventory Agent
                </div>
                <div className="text-[8.5px] text-gray-500 mt-1 leading-snug">
                  Check stock levels and low-stock items
                </div>
              </div>

              {/* Document Badge: Stock summary */}
              <div
                onClick={() => setSelectedNodeId('doc_stock')}
                className={`absolute left-[718px] top-[88px] w-[105px] bg-white hover:bg-gray-50 border border-gray-200 rounded-xl px-2 py-1.5 flex items-center justify-center gap-1.5 cursor-pointer shadow-xs transition-transform hover:scale-105 ${
                  selectedNodeId === 'doc_stock' ? 'ring-2 ring-emerald-400 border-emerald-400' : ''
                }`}
              >
                <FileText className="w-3.5 h-3.5 text-gray-700 shrink-0" />
                <span className="text-[9.5px] font-bold text-gray-800 whitespace-nowrap">Stock summary</span>
              </div>


              {/* ---------------------------------------------------------------
                  PARALLEL BRANCH 2: FINANCE AGENT (MIDDLE - AMBER)
                  --------------------------------------------------------------- */}
              <div
                onClick={() => setSelectedNodeId('finance')}
                className={`absolute left-[578px] top-[195px] w-[122px] bg-[#fffbeb] hover:bg-[#fef3c7] border border-[#fde68a] rounded-2xl p-2.5 text-center cursor-pointer shadow-xs transition-all hover:scale-102 ${
                  selectedNodeId === 'finance' ? 'ring-2 ring-amber-500 border-amber-500 shadow-md' : ''
                }`}
              >
                <div className="w-7 h-7 rounded-xl bg-[#fef3c7] text-[#d97706] flex items-center justify-center mx-auto mb-1">
                  <BarChart2 className="w-3.5 h-3.5 text-[#d97706]" />
                </div>
                <div className="font-bold text-[10.5px] text-gray-900 leading-tight">
                  Finance Agent
                </div>
                <div className="text-[8.5px] text-gray-500 mt-1 leading-snug">
                  Calculate sales and margins
                </div>
              </div>

              {/* Document Badge: Sales summary */}
              <div
                onClick={() => setSelectedNodeId('doc_sales')}
                className={`absolute left-[718px] top-[223px] w-[105px] bg-white hover:bg-gray-50 border border-gray-200 rounded-xl px-2 py-1.5 flex items-center justify-center gap-1.5 cursor-pointer shadow-xs transition-transform hover:scale-105 ${
                  selectedNodeId === 'doc_sales' ? 'ring-2 ring-amber-400 border-amber-400' : ''
                }`}
              >
                <FileText className="w-3.5 h-3.5 text-gray-700 shrink-0" />
                <span className="text-[9.5px] font-bold text-gray-800 whitespace-nowrap">Sales summary</span>
              </div>


              {/* ---------------------------------------------------------------
                  PARALLEL BRANCH 3: CUSTOMER AGENT (BOTTOM - PURPLE)
                  --------------------------------------------------------------- */}
              <div
                onClick={() => setSelectedNodeId('customer')}
                className={`absolute left-[578px] top-[330px] w-[122px] bg-[#faf5ff] hover:bg-[#f3e8ff] border border-[#e9d5ff] rounded-2xl p-2.5 text-center cursor-pointer shadow-xs transition-all hover:scale-102 ${
                  selectedNodeId === 'customer' ? 'ring-2 ring-purple-500 border-purple-500 shadow-md' : ''
                }`}
              >
                <div className="w-7 h-7 rounded-xl bg-[#f3e8ff] text-[#9333ea] flex items-center justify-center mx-auto mb-1">
                  <Users className="w-3.5 h-3.5 text-[#9333ea]" />
                </div>
                <div className="font-bold text-[10.5px] text-gray-900 leading-tight">
                  Customer Agent
                </div>
                <div className="text-[8.5px] text-gray-500 mt-1 leading-snug">
                  Summarize top customers and repeat purchases
                </div>
              </div>

              {/* Document Badge: Customer summary */}
              <div
                onClick={() => setSelectedNodeId('doc_customer')}
                className={`absolute left-[718px] top-[358px] w-[105px] bg-white hover:bg-gray-50 border border-gray-200 rounded-xl px-2 py-1.5 flex items-center justify-center gap-1.5 cursor-pointer shadow-xs transition-transform hover:scale-105 ${
                  selectedNodeId === 'doc_customer' ? 'ring-2 ring-purple-400 border-purple-400' : ''
                }`}
              >
                <FileText className="w-3.5 h-3.5 text-gray-700 shrink-0" />
                <span className="text-[9.5px] font-bold text-gray-800 whitespace-nowrap">Customer summary</span>
              </div>


              {/* ---------------------------------------------------------------
                  CONVERGENCE NODE: VERIFIED REPORT
                  --------------------------------------------------------------- */}
              <div
                onClick={() => setSelectedNodeId('doc_verified')}
                className={`absolute left-[880px] top-[220px] w-[105px] bg-white hover:bg-blue-50/50 border border-blue-300 rounded-xl px-2.5 py-1.5 flex items-center justify-center gap-1.5 cursor-pointer shadow-xs transition-transform hover:scale-105 ${
                  selectedNodeId === 'doc_verified' ? 'ring-2 ring-blue-500 border-blue-500' : ''
                }`}
              >
                <FileCheck className="w-3.5 h-3.5 text-blue-700 shrink-0" />
                <span className="text-[9.5px] font-bold text-gray-900 whitespace-nowrap">Verified report</span>
              </div>


              {/* NODE 4: Communication Agent (Output) */}
              <div
                onClick={() => setSelectedNodeId('comm_out')}
                className={`absolute left-[1018px] top-[185px] w-[106px] bg-[#fff5f5] hover:bg-[#ffecec] border border-[#fecaca] rounded-2xl p-2.5 text-center cursor-pointer shadow-xs transition-all hover:shadow-sm ${
                  selectedNodeId === 'comm_out' ? 'ring-2 ring-red-400 border-red-400 scale-102' : ''
                }`}
              >
                <div className="w-7 h-7 rounded-xl bg-[#fee2e2] text-[#ef4444] flex items-center justify-center mx-auto mb-1">
                  <Mail className="w-3.5 h-3.5 text-[#ef4444]" />
                </div>
                <div className="font-bold text-[10.5px] text-gray-900 leading-tight">
                  Communication Agent
                </div>
                <div className="text-[8.5px] text-gray-500 mt-1 leading-snug">
                  Send report to user
                </div>
              </div>


              {/* NODE 5: User (Receive report) */}
              <div 
                onClick={() => setSelectedNodeId('user_recv')}
                className={`absolute left-[1155px] top-[195px] w-[58px] flex flex-col items-center cursor-pointer group transition-transform hover:scale-105 ${selectedNodeId === 'user_recv' ? 'scale-105' : ''}`}
              >
                <div className="w-11 h-11 rounded-full bg-[#182326] text-white flex items-center justify-center shadow-sm group-hover:ring-2 ring-blue-400">
                  <User className="w-5 h-5 text-gray-100" />
                </div>
                <span className="font-bold text-[11px] text-gray-900 mt-1.5 leading-none">User</span>
                <span className="text-[9px] text-gray-500 mt-0.5 text-center leading-tight">Receive report</span>
              </div>

            </div>
          </div>

          {/* =====================================================================
              BOTTOM STATUS STRIP (INSIDE CANVAS)
              ===================================================================== */}
          <div className="border-t border-gray-100 pt-3.5 mt-2 flex flex-col sm:flex-row sm:items-center justify-between text-xs text-gray-500 gap-2">
            <div className="flex items-center gap-2">
              <GitBranch className="w-4 h-4 text-[#0a6659]" />
              <span className="font-semibold text-gray-800">
                {currentGoal.parallelCount} agents working in parallel
              </span>
              <span className="text-gray-300">•</span>
              <span className="text-gray-500">Results merge after verification</span>
            </div>

            <div className="flex items-center gap-2 text-xs text-gray-500">
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
              <span>Started {currentGoal.startTime}</span>
              <span className="text-gray-300">|</span>
              <span>Elapsed {currentGoal.elapsed}</span>
            </div>
          </div>

        </div>


        {/* -----------------------------------------------------------------------
            RIGHT: THE AGENT INSPECTION & DETAILS PANEL
            ----------------------------------------------------------------------- */}
        <div className="lg:col-span-4 bg-white border border-gray-200/70 rounded-3xl p-5 sm:p-6 shadow-xs space-y-5">
          
          {/* Header of Inspector */}
          <div className="flex items-start justify-between pb-2 border-b border-gray-100">
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-2xl ${selectedNode.iconBg} ${selectedNode.iconColor} flex items-center justify-center shrink-0`}>
                <SelectedIcon className="w-5 h-5" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="font-extrabold text-sm sm:text-base text-gray-900">
                    {selectedNode.title}
                  </h3>
                  <span className={`${selectedNode.badgeBg} ${selectedNode.badgeText} text-[10px] font-bold px-2 py-0.5 rounded-full`}>
                    ● {selectedNode.status}
                  </span>
                </div>
                <p className="text-xs text-gray-500 mt-0.5 leading-snug">
                  {selectedNode.role}
                </p>
              </div>
            </div>

            <button
              onClick={() => setSelectedNodeId('orchestrator')}
              className="text-gray-400 hover:text-gray-600 p-1 rounded-lg hover:bg-gray-100 transition-colors cursor-pointer"
              title="Reset selection"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Navigation Sub-Tabs */}
          <div className="flex items-center border-b border-gray-100 text-xs font-semibold">
            <button
              onClick={() => setActiveTab('details')}
              className={`pb-2 px-1 mr-4 transition-colors cursor-pointer ${
                activeTab === 'details'
                  ? 'text-[#0a6659] border-b-2 border-[#0a6659]'
                  : 'text-gray-400 hover:text-gray-700'
              }`}
            >
              Details
            </button>
            <button
              onClick={() => setActiveTab('inputs')}
              className={`pb-2 px-1 mr-4 transition-colors cursor-pointer ${
                activeTab === 'inputs'
                  ? 'text-[#0a6659] border-b-2 border-[#0a6659]'
                  : 'text-gray-400 hover:text-gray-700'
              }`}
            >
              Inputs
            </button>
            <button
              onClick={() => setActiveTab('outputs')}
              className={`pb-2 px-1 mr-4 transition-colors cursor-pointer ${
                activeTab === 'outputs'
                  ? 'text-[#0a6659] border-b-2 border-[#0a6659]'
                  : 'text-gray-400 hover:text-gray-700'
              }`}
            >
              Outputs
            </button>
            <button
              onClick={() => setActiveTab('verification')}
              className={`pb-2 px-1 transition-colors cursor-pointer ${
                activeTab === 'verification'
                  ? 'text-[#0a6659] border-b-2 border-[#0a6659]'
                  : 'text-gray-400 hover:text-gray-700'
              }`}
            >
              Verification
            </button>
          </div>

          {/* TAB 1: DETAILS */}
          {activeTab === 'details' && (
            <div className="space-y-5">
              
              {/* Current Step Tracker */}
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs font-bold text-gray-900">
                  <span>Current Step</span>
                  <span className="text-gray-500 font-semibold">
                    {selectedNode.steps.filter(s => s.done).length} / {selectedNode.steps.length}
                  </span>
                </div>

                <div className="space-y-2.5">
                  {selectedNode.steps.map((step, idx) => (
                    <div key={idx} className="flex items-start gap-2.5 text-xs">
                      {step.done ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                      ) : step.active ? (
                        <div className="w-4 h-4 rounded-full border-2 border-blue-500 flex items-center justify-center shrink-0 mt-0.5">
                          <span className="w-1.5 h-1.5 rounded-full bg-blue-500 animate-ping" />
                        </div>
                      ) : (
                        <div className="w-4 h-4 rounded-full border border-gray-300 shrink-0 mt-0.5" />
                      )}

                      <div className="flex-1 flex items-start justify-between gap-2">
                        <span className={`leading-snug ${step.done ? 'text-gray-800' : step.active ? 'font-semibold text-blue-900' : 'text-gray-400'}`}>
                          {step.text}
                        </span>
                        {step.time && (
                          <span className="text-[10px] text-gray-400 shrink-0 font-medium">
                            {step.time}
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Assigned Agents Section (When Orchestrator is selected) */}
              {selectedNode.assignedAgents && selectedNode.assignedAgents.length > 0 && (
                <div className="space-y-3 pt-2 border-t border-gray-100">
                  <div className="flex items-center justify-between text-xs font-bold text-gray-900">
                    <span>Assigned Agents</span>
                    <span className="text-gray-500 font-semibold">{selectedNode.assignedAgents.length}</span>
                  </div>

                  <div className="space-y-2">
                    {selectedNode.assignedAgents.map((agent, i) => {
                      const AgentIcon = agent.icon;
                      return (
                        <div
                          key={i}
                          onClick={() => {
                            if (agent.name.includes('Inventory')) setSelectedNodeId('inventory');
                            else if (agent.name.includes('Finance')) setSelectedNodeId('finance');
                            else if (agent.name.includes('Customer')) setSelectedNodeId('customer');
                          }}
                          className="bg-gray-50/70 hover:bg-gray-100/80 border border-gray-100 rounded-2xl p-2.5 px-3 flex items-center justify-between cursor-pointer transition-colors"
                        >
                          <div className="flex items-center gap-2.5">
                            <div className={`w-7 h-7 rounded-xl ${agent.iconBg} ${agent.iconColor} flex items-center justify-center`}>
                              <AgentIcon className="w-3.5 h-3.5" />
                            </div>
                            <span className="text-xs font-bold text-gray-900">
                              {agent.name}
                            </span>
                          </div>
                          <span className="bg-[#ecfdf5] text-[#065f46] text-[10px] font-bold px-2 py-0.5 rounded-full">
                            {agent.status}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Tip / Callout Box */}
              <div className="bg-[#f0f9ff] border border-[#bae6fd] rounded-2xl p-3.5 flex items-start gap-2.5">
                <div className="w-5 h-5 rounded-full bg-[#0284c7] text-white flex items-center justify-center shrink-0 mt-0.5">
                  <Lightbulb className="w-3 h-3 text-white" />
                </div>
                <p className="text-xs text-[#0369a1] leading-relaxed">
                  {selectedNode.callout}
                </p>
              </div>

            </div>
          )}

          {/* TAB 2: INPUTS */}
          {activeTab === 'inputs' && (
            <div className="space-y-3">
              <div className="text-xs font-bold text-gray-900">Task Input Parameters</div>
              <pre className="bg-gray-50 border border-gray-100 rounded-2xl p-3 text-[11px] font-mono text-gray-800 overflow-x-auto leading-relaxed">
                {JSON.stringify(selectedNode.inputs, null, 2)}
              </pre>
              <div className="text-[11px] text-gray-500 leading-snug">
                Inputs are bound strictly to tenant context and validated against capability schemas.
              </div>
            </div>
          )}

          {/* TAB 3: OUTPUTS */}
          {activeTab === 'outputs' && (
            <div className="space-y-3">
              <div className="text-xs font-bold text-gray-900">Live Task Output Payload</div>
              <pre className="bg-gray-50 border border-gray-100 rounded-2xl p-3 text-[11px] font-mono text-gray-800 overflow-x-auto leading-relaxed">
                {JSON.stringify(selectedNode.outputs, null, 2)}
              </pre>
              <div className="text-[11px] text-gray-500 leading-snug">
                Outputs form verifiable references (`$tX.field`) available to downstream dependent tasks.
              </div>
            </div>
          )}

          {/* TAB 4: VERIFICATION */}
          {activeTab === 'verification' && (
            <div className="space-y-3 text-xs">
              <div className="bg-emerald-50/70 border border-emerald-200 rounded-2xl p-3.5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-emerald-900">Status</span>
                  <span className="bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full font-bold text-[10px]">
                    {selectedNode.verification.status}
                  </span>
                </div>
                <div>
                  <div className="text-[10px] text-gray-500 uppercase font-bold">Method</div>
                  <div className="font-semibold text-gray-800">{selectedNode.verification.method}</div>
                </div>
                <div>
                  <div className="text-[10px] text-gray-500 uppercase font-bold">Verified By</div>
                  <div className="font-semibold text-gray-800">{selectedNode.verification.verifiedBy}</div>
                </div>
                <div>
                  <div className="text-[10px] text-gray-500 uppercase font-bold">Audit Hash</div>
                  <div className="font-mono text-[10px] text-gray-600 truncate">{selectedNode.verification.hash}</div>
                </div>
              </div>
              <p className="text-[11px] text-gray-500 leading-relaxed">
                BizCrew enforces independent verification via database re-reads and ledger reconciliation, never trusting raw agent self-assertions.
              </p>
            </div>
          )}

        </div>

      </div>

      {/* =========================================================================
          BOTTOM SCENARIO SELECTOR STRIP
          ========================================================================= */}
      <div className="bg-white border border-gray-200/70 rounded-3xl p-4 sm:p-5 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-[#0a6659]" />
          <span className="text-xs font-bold text-gray-900">
            Explore Example Business Goals:
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {PRESET_GOALS.map((g, idx) => (
            <button
              key={g.id}
              onClick={() => {
                setSelectedGoalIdx(idx);
                setCustomGoalText(g.goal);
              }}
              className={`text-xs px-3.5 py-1.5 rounded-full transition-all cursor-pointer font-medium ${
                selectedGoalIdx === idx
                  ? 'bg-[#0a4d46] text-white shadow-xs font-semibold'
                  : 'bg-gray-100 hover:bg-gray-200/80 text-gray-700'
              }`}
            >
              {g.id === 'weekly-report' ? 'Weekly Sales & Stock' : g.id === 'unpaid-reminders' ? 'Unpaid Reminders' : g.id === 'supplier-reorder' ? 'Supplier Reorder' : 'Rice Customer Offer'}
            </button>
          ))}
        </div>
      </div>

    </div>
  );
};
