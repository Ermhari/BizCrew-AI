import React, { useState } from 'react';
import { 
  ArrowLeft, 
  Cpu, 
  Coins, 
  Boxes, 
  Users, 
  Megaphone, 
  Mail, 
  CheckCircle2, 
  Clock, 
  AlertTriangle, 
  ShieldCheck, 
  ArrowRight, 
  ChevronRight, 
  X, 
  Database, 
  Sparkles,
  ChevronDown
} from 'lucide-react';
import { Button } from '../components/common/Button';

interface AgentNetworkPageProps {
  onBackToOverview?: () => void;
  onOpenApprovalModal?: () => void;
  onSelectWorkDetail?: (goalText: string) => void;
}

// Exactly 6 Predefined Agents (Section 14)
export interface AgentDefinition {
  id: 'orchestrator' | 'finance' | 'inventory' | 'customer' | 'marketing' | 'communication';
  name: string;
  roleDescription: string;
  icon: any;
  capabilities: string[];
  technicalCapabilities: string[];
}

export const PREDEFINED_AGENTS: Record<string, AgentDefinition> = {
  orchestrator: {
    id: 'orchestrator',
    name: 'Orchestrator Agent',
    roleDescription: 'Understands business goals, selects required predefined agents, coordinates DAG execution, and enforces recovery bounds.',
    icon: Cpu,
    capabilities: [
      'Goal understanding & planning',
      'Dynamic agent selection',
      'Workflow dependency checking',
      'Bounded error recovery',
      'Outcome verification synthesis'
    ],
    technicalCapabilities: [
      'orchestrate_workflow_dag',
      'validate_plan_schema',
      'enforce_deterministic_gate',
      'verify_outcome_ledger'
    ]
  },
  finance: {
    id: 'finance',
    name: 'Finance Agent',
    roleDescription: 'Financial analysis and insights. Calculates operating margins, monitors receivables, and validates budget authorization thresholds.',
    icon: Coins,
    capabilities: [
      'Sales & revenue trends',
      'Profit & margin calculation',
      'Pending payments & receivables',
      'Supplier pricing variance analysis'
    ],
    technicalCapabilities: [
      'calculate_profit_margin',
      'query_receivables_aging',
      'validate_expenditure_policy',
      'check_discount_guardrail'
    ]
  },
  inventory: {
    id: 'inventory',
    name: 'Inventory Agent',
    roleDescription: 'Practical stock monitoring, velocity predictions, safety buffer detection, and supplier replenishment drafting.',
    icon: Boxes,
    capabilities: [
      'Current stock level verification',
      'Low-stock detection',
      'Depletion risk prediction',
      'Supplier reorder drafting'
    ],
    technicalCapabilities: [
      'get_stock_level',
      'detect_low_stock',
      'predict_stockout_velocity',
      'draft_supplier_po'
    ]
  },
  customer: {
    id: 'customer',
    name: 'Customer Agent',
    roleDescription: 'Customer analysis and segmentation. Identifies purchase recency, lifetime spend tiers, and inactive accounts without exposing raw PII.',
    icon: Users,
    capabilities: [
      'Customer purchase recency analysis',
      'Inactive customer detection',
      'High-value patron segmentation',
      'Purchase history aggregation'
    ],
    technicalCapabilities: [
      'segment_customers_by_recency',
      'detect_inactive_customers',
      'aggregate_customer_ltv',
      'mask_pii_identifiers'
    ]
  },
  marketing: {
    id: 'marketing',
    name: 'Marketing Agent',
    roleDescription: 'Drafts promotional offers, seasonal campaign copy, and ad creatives strictly within business discount limit guardrails.',
    icon: Megaphone,
    capabilities: [
      'Seasonal promotional offer drafting',
      'Campaign copy generation',
      'Audience channel formatting',
      'Creative template composition'
    ],
    technicalCapabilities: [
      'draft_offer_parameters',
      'compose_campaign_template',
      'format_whatsapp_broadcast',
      'generate_ad_creative'
    ]
  },
  communication: {
    id: 'communication',
    name: 'Communication Agent',
    roleDescription: 'Dispatches emails, SMS, and WhatsApp messages via secure connectors with stable idempotency keys and single-use approval nonces.',
    icon: Mail,
    capabilities: [
      'Personalized message batch preparation',
      'WhatsApp message dispatch',
      'Email transmission via SMTP',
      'Delivery receipt reconciliation'
    ],
    technicalCapabilities: [
      'prepare_idempotent_batch',
      'dispatch_whatsapp_connector',
      'dispatch_smtp_mail',
      'reconcile_delivery_status'
    ]
  },
};

interface WorkflowDemoScenario {
  id: string;
  name: string;
  goal: string;
  statusText: string;
  selectedAgentIds: Array<'orchestrator' | 'finance' | 'inventory' | 'customer' | 'marketing' | 'communication'>;
  steps: {
    agentId: 'orchestrator' | 'finance' | 'inventory' | 'customer' | 'marketing' | 'communication';
    title: string;
    status: 'completed' | 'working' | 'waiting' | 'error';
    summary: string;
    verificationText: string;
    startedAt: string;
  }[];
  resultSummary: string;
}

const DEMO_SCENARIOS: WorkflowDemoScenario[] = [
  {
    id: 'flow-rice',
    name: 'Rice Customer Offer (Current Active)',
    goal: 'Create an offer for recent rice customers',
    statusText: 'Running · 4 of 6 agents active',
    selectedAgentIds: ['orchestrator', 'customer', 'inventory', 'finance', 'marketing'],
    steps: [
      {
        agentId: 'orchestrator',
        title: 'Goal Understanding & Workflow Planning',
        status: 'completed',
        summary: 'Goal parsed; identified 4 required capabilities; proposed deterministic DAG order.',
        verificationText: 'DAG schema & tenant permission checks passed',
        startedAt: '10:30 AM',
      },
      {
        agentId: 'customer',
        title: 'Identify Rice Customers',
        status: 'completed',
        summary: 'Queried buyers of Ponni Rice in the last 45 days. 142 customer accounts identified.',
        verificationText: 'Customer count independently verified via SQL aggregate',
        startedAt: '10:31 AM',
      },
      {
        agentId: 'inventory',
        title: 'Check Rice Stock Levels',
        status: 'completed',
        summary: 'Available: 84 units in store warehouse. Stock is sufficient for promotional bundle.',
        verificationText: 'Stock count reread from database ledger',
        startedAt: '10:32 AM',
      },
      {
        agentId: 'finance',
        title: 'Review Margin Guardrails',
        status: 'completed',
        summary: 'Validated bundle pricing: gross margin remains 34.2%, well above the 25% minimum policy.',
        verificationText: 'Deterministic margin calculation bounds checked',
        startedAt: '10:33 AM',
      },
      {
        agentId: 'marketing',
        title: 'Draft Offer & Creative',
        status: 'working',
        summary: 'Drafting Deepavali Bulk Provisions Bundle (₹250 off on orders > ₹2,500).',
        verificationText: 'Waiting for final owner approval before publication',
        startedAt: '10:34 AM',
      },
    ],
    resultSummary: 'Consequential action (WhatsApp Broadcast to 142 clients) paused at approval gate.',
  },
  {
    id: 'flow-unpaid',
    name: 'Unpaid Reminders (Prompt Example)',
    goal: 'Find customers who haven’t paid this month and send them reminders',
    statusText: 'Waiting for approval',
    selectedAgentIds: ['orchestrator', 'finance', 'communication'],
    steps: [
      {
        agentId: 'orchestrator',
        title: 'Goal Understanding',
        status: 'completed',
        summary: 'Selected Finance Agent for ledger check, Communication Agent for message delivery.',
        verificationText: 'Validated DAG permissions',
        startedAt: '09:12 AM',
      },
      {
        agentId: 'finance',
        title: 'Filter Overdue Receivables',
        status: 'completed',
        summary: '8 customer accounts found with unpaid invoices past due date. Total: ₹56,500.',
        verificationText: 'Receivables ledger reconciled against bank statement feed',
        startedAt: '09:13 AM',
      },
      {
        agentId: 'communication',
        title: 'Prepare Polite Reminders',
        status: 'waiting',
        summary: 'Drafted 8 personalized WhatsApp messages with invoice details. Paused for owner authorization.',
        verificationText: 'Cryptographic HMAC content hash generated',
        startedAt: '09:14 AM',
      },
    ],
    resultSummary: 'Waiting for owner approval before sending 8 WhatsApp payment notices.',
  },
  {
    id: 'flow-reorder',
    name: 'Supplier Replenishment',
    goal: 'Check low-stock products and prepare supplier reorder',
    statusText: 'Waiting for approval',
    selectedAgentIds: ['orchestrator', 'inventory', 'finance', 'communication'],
    steps: [
      {
        agentId: 'orchestrator',
        title: 'Workflow Planning',
        status: 'completed',
        summary: 'Selected Inventory, Finance, and Communication agents.',
        verificationText: 'Plan schema validated',
        startedAt: '08:40 AM',
      },
      {
        agentId: 'inventory',
        title: 'Detect Low-Stock SKUs',
        status: 'completed',
        summary: '12 products below 5-day safety buffer. Drafted PO for 50 bags Ponni Rice with Thanjavur Mills.',
        verificationText: 'Physical counts matched database inventory read',
        startedAt: '08:41 AM',
      },
      {
        agentId: 'finance',
        title: 'Budget Clearance',
        status: 'completed',
        summary: 'Estimated total: ₹18,500. Exceeds ₹5,000 threshold; halts for owner approval.',
        verificationText: 'Monetary disbursement policy enforced',
        startedAt: '08:42 AM',
      },
      {
        agentId: 'communication',
        title: 'Transmit Supplier Purchase Order',
        status: 'waiting',
        summary: 'Awaiting owner approval nonce before dispatching official PO document.',
        verificationText: 'Tamper-proof payload hash locked',
        startedAt: '08:43 AM',
      },
    ],
    resultSummary: 'Supplier order for ₹18,500 waiting for owner review and confirmation.',
  },
];

export const AgentNetworkPage: React.FC<AgentNetworkPageProps> = ({
  onBackToOverview,
  onOpenApprovalModal,
  onSelectWorkDetail,
}) => {
  const [selectedScenarioIndex, setSelectedScenarioIndex] = useState(0);
  const [selectedAgentId, setSelectedAgentId] = useState<string>('finance');
  const [showTechnicalDetails, setShowTechnicalDetails] = useState(false);

  const scenario = DEMO_SCENARIOS[selectedScenarioIndex];
  const selectedAgent = PREDEFINED_AGENTS[selectedAgentId] || PREDEFINED_AGENTS.finance;

  // Find step information for the selected agent in this scenario
  const currentStep = scenario.steps.find((s) => s.agentId === selectedAgentId);

  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-16">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border-warm">
        <div className="space-y-1">
          {onBackToOverview && (
            <button
              onClick={onBackToOverview}
              className="text-xs text-ink-slate hover:text-brand-navy flex items-center gap-1 font-medium transition-colors mb-0.5"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back to Overview</span>
            </button>
          )}
          <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
            Workforce
          </h1>
          <p className="text-xs sm:text-sm text-ink-slate">
            Dynamic selection of predefined specialized agents for goal-driven small business operations.
          </p>
        </div>

        {/* Scenario Switcher */}
        <div className="flex items-center gap-2">
          <span className="text-[11px] text-ink-muted font-medium hidden sm:inline">Active Goal:</span>
          <select
            value={selectedScenarioIndex}
            onChange={(e) => setSelectedScenarioIndex(Number(e.target.value))}
            className="bg-bg-surface border border-border-warm rounded-btn px-3 py-1.5 text-xs font-semibold text-brand-navy focus:outline-none cursor-pointer shadow-subtle"
          >
            {DEMO_SCENARIOS.map((sc, idx) => (
              <option key={sc.id} value={idx}>
                {sc.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Goal & Architecture Principle Banner */}
      <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-action-teal">
              Current Business Goal
            </span>
            <h2 className="text-base sm:text-lg font-semibold text-brand-navy mt-0.5">
              “{scenario.goal}”
            </h2>
          </div>
          <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-bg-sage text-action-teal border border-action-teal/20 self-start sm:self-auto">
            {scenario.statusText}
          </span>
        </div>

        <div className="pt-3 border-t border-border-warm/60 flex flex-col sm:flex-row sm:items-center justify-between text-xs text-ink-slate gap-2">
          <div className="flex items-center gap-1.5 text-[11px]">
            <ShieldCheck className="w-3.5 h-3.5 text-action-teal" />
            <span>
              <strong>Deterministic Control: </strong>
              Agents communicate strictly through validated workflow state, not direct peer-to-peer messages.
            </span>
          </div>
          {onSelectWorkDetail && (
            <button
              onClick={() => onSelectWorkDetail(scenario.goal)}
              className="text-action-teal font-semibold hover:underline flex items-center gap-1 shrink-0"
            >
              <span>View detailed plan</span>
              <ArrowRight className="w-3 h-3" />
            </button>
          )}
        </div>
      </div>

      {/* Main Grid: Left-to-Right Workflow Graph + Right-Side Agent Details Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* LEFT / CENTER: THE MAIN WORKFLOW GRAPH (LEFT → RIGHT) */}
        <div className="lg:col-span-8 space-y-6">
          <div className="p-6 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-5">
            <div className="flex items-center justify-between border-b border-border-warm pb-3">
              <div>
                <h3 className="text-sm font-semibold text-brand-navy">
                  Execution Topology (Left → Right)
                </h3>
                <p className="text-[11px] text-ink-muted mt-0.5">
                  Dynamically selected execution path for this goal. Click any agent to inspect its capabilities and current work.
                </p>
              </div>
              <div className="flex items-center gap-2 text-[11px] text-ink-muted">
                <span className="w-2 h-2 rounded-full bg-status-green" /> Completed
                <span className="w-2 h-2 rounded-full bg-action-teal ml-2 animate-pulse" /> Working
                <span className="w-2 h-2 rounded-full bg-status-amber ml-2" /> Waiting Approval
              </div>
            </div>

            {/* Horizontal Scrollable Left-to-Right Flow Container */}
            <div className="overflow-x-auto pb-4 pt-2">
              <div className="flex items-center gap-3 min-w-[700px]">
                {/* 1. GOAL NODE */}
                <div className="w-36 p-3 rounded-btn bg-bg-ivory border border-border-warm text-center shrink-0">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-ink-muted">Start</div>
                  <div className="text-xs font-semibold text-brand-navy mt-1">Goal</div>
                  <div className="text-[10px] text-ink-slate mt-0.5 line-clamp-2 italic">“{scenario.goal}”</div>
                </div>

                {/* Connector Arrow */}
                <div className="flex items-center text-ink-muted shrink-0">
                  <svg width="24" height="12" viewBox="0 0 24 12" fill="none">
                    <path d="M 0 6 L 20 6 M 16 2 L 20 6 L 16 10" stroke="#CCD2CD" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </div>

                {/* DYNAMICALLY SELECTED AGENT NODES */}
                {scenario.steps.map((step, idx) => {
                  const agentDef = PREDEFINED_AGENTS[step.agentId];
                  const Icon = agentDef.icon;
                  const isSelected = selectedAgentId === step.agentId;

                  return (
                    <React.Fragment key={step.agentId}>
                      <div
                        onClick={() => setSelectedAgentId(step.agentId)}
                        className={`w-44 p-3.5 rounded-card border transition-all cursor-pointer shrink-0 shadow-subtle ${
                          isSelected
                            ? 'bg-bg-surface border-action-teal ring-2 ring-action-teal/20'
                            : 'bg-bg-surface border-border-warm hover:border-action-teal/40'
                        }`}
                      >
                        <div className="flex items-center justify-between mb-2">
                          <div className="w-7 h-7 rounded-btn bg-bg-ivory flex items-center justify-center text-brand-navy">
                            <Icon className="w-3.5 h-3.5 text-action-teal" />
                          </div>
                          <div className="flex items-center gap-1.5">
                            <span
                              className={`w-2 h-2 rounded-full ${
                                step.status === 'completed'
                                  ? 'bg-status-green'
                                  : step.status === 'working'
                                  ? 'bg-action-teal animate-pulse'
                                  : 'bg-status-amber'
                              }`}
                            />
                            <span className="text-[10px] capitalize text-ink-slate font-medium">
                              {step.status === 'completed' ? 'Done' : step.status === 'working' ? 'Working' : 'Waiting'}
                            </span>
                          </div>
                        </div>

                        <div className="text-xs font-semibold text-brand-navy truncate">
                          {agentDef.name}
                        </div>
                        <p className="text-[11px] text-ink-slate mt-1 line-clamp-2">
                          {step.title}
                        </p>

                        <div className="mt-2.5 pt-2 border-t border-border-warm/60 flex items-center justify-between text-[10px] text-ink-muted">
                          <span>{step.startedAt}</span>
                          <span className="text-action-teal font-medium">Details →</span>
                        </div>
                      </div>

                      {/* Connector Arrow to next or to Result */}
                      <div className="flex items-center text-ink-muted shrink-0">
                        <svg width="24" height="12" viewBox="0 0 24 12" fill="none">
                          <path d="M 0 6 L 20 6 M 16 2 L 20 6 L 16 10" stroke="#CCD2CD" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                        </svg>
                      </div>
                    </React.Fragment>
                  );
                })}

                {/* RESULT NODE */}
                <div className="w-36 p-3 rounded-btn bg-status-greenBg border border-status-greenBorder text-center shrink-0">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-status-green">Outcome</div>
                  <div className="text-xs font-semibold text-status-green mt-1">Verified Result</div>
                  <div className="text-[10px] text-ink-slate mt-0.5">Independent check</div>
                </div>
              </div>
            </div>
          </div>

          {/* MUTED WORKFORCE AREA: ALL 6 PREDEFINED AGENTS POOL */}
          <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-brand-navy">
                  Fixed Predefined Workforce (6 Specialized Agents)
                </h3>
                <p className="text-[11px] text-ink-muted">
                  BizCrew dynamically selects from these exact 6 agents based on the high-level goal.
                </p>
              </div>
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-bg-ivory border border-border-warm text-ink-slate">
                Fixed Taxonomy
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-1">
              {Object.values(PREDEFINED_AGENTS).map((ag) => {
                const Icon = ag.icon;
                const isSelectedForFlow = scenario.selectedAgentIds.includes(ag.id);
                const isInspecting = selectedAgentId === ag.id;

                return (
                  <div
                    key={ag.id}
                    onClick={() => setSelectedAgentId(ag.id)}
                    className={`p-3 rounded-card border transition-all cursor-pointer flex items-start gap-2.5 ${
                      isInspecting
                        ? 'border-action-teal bg-bg-sage/40 ring-1 ring-action-teal'
                        : isSelectedForFlow
                        ? 'border-border-warm bg-bg-surface hover:border-action-teal/40'
                        : 'border-border-warm/60 bg-bg-ivory/50 opacity-60 hover:opacity-100'
                    }`}
                  >
                    <div className="w-6 h-6 rounded-btn bg-white border border-border-warm flex items-center justify-center shrink-0 mt-0.5">
                      <Icon className="w-3.5 h-3.5 text-brand-navy" />
                    </div>
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-brand-navy truncate">
                        {ag.name}
                      </div>
                      <span className={`text-[10px] font-medium block mt-0.5 ${
                        isSelectedForFlow ? 'text-action-teal' : 'text-ink-muted'
                      }`}>
                        {isSelectedForFlow ? '● Active in workflow' : '○ Standby / Not required'}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* RIGHT: AGENT DETAILS PANEL (Section 16) */}
        <div className="lg:col-span-4 p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-4 sticky top-20">
          {/* Header */}
          <div className="pb-3 border-b border-border-warm">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-bold uppercase tracking-wider text-ink-muted">
                Agent Details
              </span>
              <div className="flex items-center gap-1.5">
                <span className={`w-2 h-2 rounded-full ${
                  currentStep ? (currentStep.status === 'completed' ? 'bg-status-green' : 'bg-action-teal animate-pulse') : 'bg-ink-muted'
                }`} />
                <span className="text-xs font-medium text-brand-navy">
                  {currentStep ? (currentStep.status === 'completed' ? 'Completed' : currentStep.status === 'working' ? 'Working' : 'Waiting') : 'Standby'}
                </span>
              </div>
            </div>

            <h3 className="text-lg font-semibold text-brand-navy mt-1">
              {selectedAgent.name}
            </h3>
            <p className="text-xs text-ink-slate mt-1 leading-relaxed">
              {selectedAgent.roleDescription}
            </p>
          </div>

          {/* Current Task if participating */}
          {currentStep && (
            <div className="p-3 rounded-btn bg-bg-sage border border-action-teal/20 space-y-1">
              <span className="text-[10px] font-bold uppercase tracking-wider text-action-teal">
                Current Task in Workflow
              </span>
              <div className="text-xs font-semibold text-brand-navy">
                “{currentStep.title}”
              </div>
              <p className="text-[11px] text-ink-slate leading-relaxed">
                {currentStep.summary}
              </p>
              <div className="pt-1.5 flex items-center gap-1 text-[11px] text-status-green font-medium">
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>{currentStep.verificationText}</span>
              </div>
            </div>
          )}

          {/* Declared Business Capabilities */}
          <div className="space-y-2">
            <span className="text-xs font-semibold text-brand-navy uppercase tracking-wider text-[11px]">
              Registered Business Capabilities
            </span>
            <ul className="space-y-1.5 text-xs text-ink-slate">
              {selectedAgent.capabilities.map((cap, i) => (
                <li key={i} className="flex items-center gap-2 bg-bg-ivory p-2 rounded border border-border-warm">
                  <span className="w-1.5 h-1.5 rounded-full bg-action-teal shrink-0" />
                  <span>{cap}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Recent Activity */}
          <div className="space-y-1 text-xs">
            <span className="text-[11px] font-semibold text-ink-muted uppercase tracking-wider">
              Recent Activity
            </span>
            <div className="text-ink-slate bg-bg-ivory p-2.5 rounded border border-border-warm">
              Started {currentStep ? currentStep.startedAt : '08:42 PM'} · Checked tenant authorization scope
            </div>
          </div>

          {/* Section 16 Progressive Disclosure: View Technical Details */}
          <div className="pt-2 border-t border-border-warm/60">
            <button
              onClick={() => setShowTechnicalDetails(!showTechnicalDetails)}
              className="text-xs font-semibold text-action-teal hover:underline flex items-center gap-1"
            >
              <span>{showTechnicalDetails ? 'Hide technical details' : 'View technical details →'}</span>
              <ChevronDown className={`w-3.5 h-3.5 transition-transform ${showTechnicalDetails ? 'rotate-180' : ''}`} />
            </button>

            {showTechnicalDetails && (
              <div className="mt-2.5 p-3 rounded-btn bg-brand-navy/5 border border-border-warm text-[11px] space-y-2 font-mono text-ink-charcoal">
                <div>
                  <span className="text-ink-muted block text-[10px] uppercase">Agent Identifier:</span>
                  <span>{selectedAgent.id}_agent_v1</span>
                </div>
                <div>
                  <span className="text-ink-muted block text-[10px] uppercase">Action Classes:</span>
                  <span className="text-action-teal">read, draft, send (approval-gated)</span>
                </div>
                <div>
                  <span className="text-ink-muted block text-[10px] uppercase">Technical Capabilities:</span>
                  <ul className="list-disc list-inside text-[10px] text-ink-slate space-y-0.5 mt-0.5">
                    {selectedAgent.technicalCapabilities.map((tc, idx) => (
                      <li key={idx}>{tc}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <span className="text-ink-muted block text-[10px] uppercase">Tenant Isolation Key:</span>
                  <span>tenant:biz_lakshmi:active_session</span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
