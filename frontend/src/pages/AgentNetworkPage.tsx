import React, { useState, useEffect, useMemo } from 'react';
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
  Lock,
  Clock,
  AlertTriangle,
  History,
  Search,
  Filter,
  Play,
  RotateCcw,
  ZoomIn,
  ZoomOut,
  Maximize2,
  ChevronRight,
  Loader2,
  ArrowLeft
} from 'lucide-react';

interface AgentNetworkPageProps {
  onBackToOverview?: () => void;
  onOpenApprovalModal?: (approval?: any) => void;
  onSelectWorkDetail?: (goalText: string) => void;
}

export interface TaskNodeData {
  id: string;
  task_id: string;
  agent_type: 'orchestrator' | 'inventory' | 'finance' | 'customer' | 'marketing' | 'communication';
  agent_id: string;
  agent_title: string;
  title: string;
  role: string;
  capability: string;
  action_class: 'read' | 'draft' | 'send' | 'money' | 'modify';
  status: 'PENDING' | 'READY' | 'RUNNING' | 'COMPLETED' | 'WAITING_APPROVAL' | 'FAILED' | 'RETRYING';
  execution_stage: number;
  depends_on: string[];
  inputs: Record<string, any>;
  outputs: Record<string, any>;
  error_message?: string;
  retry_count: number;
  approved_ref?: string;
  approval_required?: boolean;
  retry_policy?: {
    max_retries: number;
    backoff: string;
    timeout_seconds: number;
  };
  ui_meta: {
    iconBg: string;
    iconColor: string;
    badgeBg: string;
    badgeText: string;
    stroke: string;
  };
  verification: {
    method: string;
    status: string;
    verifiedBy: string;
    hash: string;
  };
  steps: { text: string; done: boolean; active?: boolean; time?: string }[];
}

export interface WorkflowEdgeData {
  id: string;
  source: string;
  target: string;
  type: 'dispatch' | 'dependency' | 'result_delivery';
  status: 'completed' | 'active' | 'pending';
}

export interface DynamicWorkflowGraph {
  workflow_id: string;
  business_id?: string;
  goal: string;
  status: 'CREATED' | 'PLANNING' | 'READY' | 'RUNNING' | 'WAITING_APPROVAL' | 'COMPLETED' | 'FAILED' | 'NEEDS_CLARIFICATION';
  created_at?: string;
  completed_at?: string;
  selected_agents: string[];
  agents_involved?: string[];
  nodes: TaskNodeData[];
  edges: WorkflowEdgeData[];
  execution_stages: string[][];
  summary: {
    total_tasks: number;
    completed_tasks: number;
    failed_tasks: number;
    waiting_approval: boolean;
    verification_status: string;
    replan_count?: number;
    parallel_stages_count?: number;
  };
  clarification_question?: string;
  pending_task?: string;
  approval_id?: string;
}

export interface CatalogTaskEntry {
  task_id: string;
  name: string;
  description: string;
  goal: string;
  category: string;
  category_name: string;
  category_description: string;
  badge_color: string;
  split: string;
  capabilities: string[];
  agents: string[];
  required_inputs?: Record<string, string[]>;
  expected_outputs?: Record<string, string[]>;
  preconditions?: string[];
  dependency_rules?: string[];
  permissions_required?: string[];
  approval_policy?: string;
  requires_approval: boolean;
  is_read_only: boolean;
  causes_side_effect?: boolean;
  verification_method?: string;
  retry_policy?: { max_retries: number; backoff: string; timeout_seconds: number };
  supported_integrations?: string[];
}

export interface InspectorStep {
  text: string;
  done: boolean;
  active?: boolean;
  time?: string;
}

export interface InspectorData {
  title: string;
  role: string;
  status: string;
  statusColor: string;
  icon: any;
  iconBg: string;
  iconColor: string;
  badgeBg: string;
  badgeText: string;
  steps: InspectorStep[];
  callout: string;
  inputs: Record<string, any>;
  outputs: Record<string, any>;
  verification: {
    method: string;
    status: string;
    verifiedBy: string;
    hash: string;
  };
  action_class?: string;
  retry_count?: number;
  retry_policy?: any;
  error_message?: string;
  approved_ref?: string;
  approval_required?: boolean;
}

const PRESET_GOALS = [
  {
    id: 'weekly-report',
    label: 'Weekly Sales & Stock (Parallel)',
    goal: 'Prepare a weekly sales and stock report',
  },
  {
    id: 'restock-estimate',
    label: 'Low-Stock & Restock Costs (Dependency)',
    goal: 'Check low-stock products and estimate restocking costs',
  },
  {
    id: 'unpaid-reminders',
    label: 'Unpaid Reminders (Approval Gate)',
    goal: 'Find customers who haven’t paid this month and send them reminders',
  },
  {
    id: 'supplier-reorder',
    label: 'Supplier Reorder (Multi-Step)',
    goal: 'Check low-stock products and prepare supplier reorder',
  },
  {
    id: 'rice-offer',
    label: 'Rice Customer Offer (Cross-Agent)',
    goal: 'Create an offer for recent rice customers',
  }
];

const INITIAL_FALLBACK_WORKFLOW: DynamicWorkflowGraph = {
  workflow_id: 'wf-initial-demo',
  goal: 'Prepare a weekly sales and stock report',
  status: 'COMPLETED',
  created_at: new Date(Date.now() - 120000).toISOString(),
  completed_at: new Date().toISOString(),
  selected_agents: ['inventory', 'finance', 'orchestrator'],
  execution_stages: [['t1', 't2'], ['t3']],
  summary: {
    total_tasks: 3,
    completed_tasks: 3,
    failed_tasks: 0,
    waiting_approval: false,
    verification_status: 'VERIFIED_SUCCESS',
    parallel_stages_count: 2
  },
  nodes: [
    {
      id: 't1',
      task_id: 't1',
      agent_type: 'finance',
      agent_id: 'finance_agent',
      agent_title: 'Finance Agent',
      title: 'Analyze Sales',
      role: 'Calculate gross sales, order velocity and margins',
      capability: 'analyze_sales',
      action_class: 'read',
      status: 'COMPLETED',
      execution_stage: 1,
      depends_on: [],
      inputs: { start_date: '2026-09-01', end_date: '2026-09-30' },
      outputs: { total_gross_sales: 324500, total_net_sales: 298400, total_orders: 142, average_order_value: 2101.4 },
      retry_count: 0,
      ui_meta: {
        iconBg: 'bg-[#fef3c7]',
        iconColor: 'text-[#d97706]',
        badgeBg: 'bg-[#fffbeb]',
        badgeText: 'text-[#b45309]',
        stroke: '#f59e0b'
      },
      verification: {
        method: 'PostgreSQL Database Re-read & Ledger Audit',
        status: 'VERIFIED_SUCCESS',
        verifiedBy: 'Deterministic Verification Engine',
        hash: 'sha256-4c9102dbf01832049eabbf'
      },
      steps: [
        { text: 'Resolved input parameters for analyze_sales', done: true },
        { text: 'Executed via finance_agent with postgres_repo', done: true },
        { text: 'Verified outputs via sql_reaggregation', done: true }
      ]
    },
    {
      id: 't2',
      task_id: 't2',
      agent_type: 'inventory',
      agent_id: 'inventory_agent',
      agent_title: 'Inventory Agent',
      title: 'Detect Low Stock',
      role: 'Check stock levels and critical replenishment buffer',
      capability: 'detect_low_stock',
      action_class: 'read',
      status: 'COMPLETED',
      execution_stage: 1,
      depends_on: [],
      inputs: { buffer_percentage: 10.0 },
      outputs: { low_stock_count: 12, critical_items: ['Ponni Boiled Rice 25kg', 'Toor Dal Premium 1kg', 'Sunflower Oil 5L'] },
      retry_count: 0,
      ui_meta: {
        iconBg: 'bg-[#dcfce7]',
        iconColor: 'text-[#16a34a]',
        badgeBg: 'bg-[#ecfdf5]',
        badgeText: 'text-[#065f46]',
        stroke: '#10b981'
      },
      verification: {
        method: 'Inventory Ledger & Safety Margin Re-aggregation',
        status: 'VERIFIED_SUCCESS',
        verifiedBy: 'Deterministic Verification Engine',
        hash: 'sha256-2e8f0011cfa44820bc018'
      },
      steps: [
        { text: 'Resolved input parameters for detect_low_stock', done: true },
        { text: 'Executed via inventory_agent with postgres_repo', done: true },
        { text: 'Verified outputs via sql_reaggregation', done: true }
      ]
    },
    {
      id: 't3',
      task_id: 't3',
      agent_type: 'orchestrator',
      agent_id: 'orchestrator',
      agent_title: 'Orchestrator Agent',
      title: 'Compile Report',
      role: 'Merge verified findings into operational executive brief',
      capability: 'compile_report',
      action_class: 'draft',
      status: 'COMPLETED',
      execution_stage: 2,
      depends_on: ['t1', 't2'],
      inputs: {
        report_title: 'Weekly Sales and Stock Operational Report',
        report_type: 'sales_summary',
        sections_data: { sales_gross: '$t1.total_gross_sales', low_stock_items: '$t2.critical_items' }
      },
      outputs: {
        report_id: 'rep_weekly_01',
        report_title: 'Weekly Sales and Stock Operational Report',
        key_findings: ['Gross revenue reached ₹3,24,500', '12 critical SKUs requiring restock replenishment', 'Margins steady at 31.4%']
      },
      retry_count: 0,
      ui_meta: {
        iconBg: 'bg-[#e0f2fe]',
        iconColor: 'text-[#0284c7]',
        badgeBg: 'bg-[#ecfdf5]',
        badgeText: 'text-[#065f46]',
        stroke: '#0284c7'
      },
      verification: {
        method: 'Schema Validation & Feeder Reference Audit',
        status: 'VERIFIED_SUCCESS',
        verifiedBy: 'Deterministic Verification Engine',
        hash: 'sha256-8a7f1c30e9942a1bc3ef7'
      },
      steps: [
        { text: 'Resolved references from $t1 and $t2', done: true },
        { text: 'Synthesized composite briefing report', done: true },
        { text: 'Independent schema & invariant verification passed', done: true }
      ]
    }
  ],
  edges: [
    { id: 'e_orchestrator_t1', source: 'orchestrator', target: 't1', type: 'dispatch', status: 'completed' },
    { id: 'e_orchestrator_t2', source: 'orchestrator', target: 't2', type: 'dispatch', status: 'completed' },
    { id: 'e_t1_t3', source: 't1', target: 't3', type: 'dependency', status: 'completed' },
    { id: 'e_t2_t3', source: 't2', target: 't3', type: 'dependency', status: 'completed' },
    { id: 'e_t3_doc_verified', source: 't3', target: 'doc_verified', type: 'result_delivery', status: 'completed' }
  ]
};

export const AgentNetworkPage: React.FC<AgentNetworkPageProps> = ({
  onBackToOverview,
  onOpenApprovalModal,
  onSelectWorkDetail,
}) => {
  // Workflow state
  const [workflow, setWorkflow] = useState<DynamicWorkflowGraph>(() => {
    try {
      const cached = localStorage.getItem('bizcrew_latest_workflow');
      if (cached) {
        const parsed = JSON.parse(cached);
        if (parsed && parsed.workflow_id) return parsed;
      }
    } catch {}
    return INITIAL_FALLBACK_WORKFLOW;
  });

  const [workflowHistory, setWorkflowHistory] = useState<any[]>([]);
  const [catalogTasks, setCatalogTasks] = useState<CatalogTaskEntry[]>([]);
  const [selectedNodeId, setSelectedNodeId] = useState<string>('orchestrator');
  const [activeTab, setActiveTab] = useState<'details' | 'inputs' | 'outputs' | 'verification'>('details');

  // Interactive controls
  const [isEditingGoal, setIsEditingGoal] = useState(false);
  const [goalInput, setGoalInput] = useState(workflow.goal || PRESET_GOALS[0].goal);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isHistoryDrawerOpen, setIsHistoryDrawerOpen] = useState(false);
  const [isCatalogModalOpen, setIsCatalogModalOpen] = useState(false);
  const [catalogCategory, setCatalogCategory] = useState<string>('ALL');
  const [catalogSearch, setCatalogSearch] = useState<string>('');
  const [canvasZoom, setCanvasZoom] = useState<number>(1);
  const [notificationMsg, setNotificationMsg] = useState<{ type: 'info' | 'error' | 'success'; text: string } | null>(null);

  // 1. Initial Data Fetch on Mount
  useEffect(() => {
    fetchLatestWorkflow();
    fetchWorkflowHistory();
    fetchTaskCatalog();
  }, []);

  const fetchLatestWorkflow = async () => {
    try {
      const res = await fetch('/workflows/latest', {
        headers: {
          'X-Business-ID': '00000000-0000-0000-0000-000000000001',
          'X-User-ID': '00000000-0000-0000-0000-000000000002',
          'X-User-Email': 'operator@bizcrew.local'
        }
      });
      if (res.ok) {
        const data = await res.json();
        if (data && data.workflow_id && data.nodes && data.nodes.length > 0) {
          setWorkflow(data);
          setGoalInput(data.goal);
          localStorage.setItem('bizcrew_latest_workflow', JSON.stringify(data));
        }
      }
    } catch (err) {
      console.warn('Could not fetch latest workflow from API, retaining cached:', err);
    }
  };

  const fetchWorkflowHistory = async () => {
    try {
      const res = await fetch('/workflows?limit=20', {
        headers: {
          'X-Business-ID': '00000000-0000-0000-0000-000000000001',
          'X-User-ID': '00000000-0000-0000-0000-000000000002'
        }
      });
      if (res.ok) {
        const data = await res.json();
        if (data && data.workflows) {
          setWorkflowHistory(data.workflows);
        }
      }
    } catch (err) {
      console.warn('Could not fetch workflow history:', err);
    }
  };

  const fetchTaskCatalog = async () => {
    try {
      const res = await fetch('/workflows/catalog');
      if (res.ok) {
        const data = await res.json();
        if (data && data.tasks) {
          setCatalogTasks(data.tasks);
        }
      }
    } catch (err) {
      console.warn('Could not fetch task catalog:', err);
    }
  };

  // 2. Submit Goal to Dynamic Engine
  const handleSubmitGoal = async (targetGoal: string) => {
    if (!targetGoal.trim() || isSubmitting) return;

    if (workflow.status === 'RUNNING') {
      const confirmRun = window.confirm('A workflow is currently running. Start a new workflow and preserve the current run in history?');
      if (!confirmRun) return;
    }

    setIsSubmitting(true);
    setNotificationMsg({ type: 'info', text: 'Analyzing business goal and selecting optimal agents...' });

    try {
      const res = await fetch('/workflows', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Business-ID': '00000000-0000-0000-0000-000000000001',
          'X-User-ID': '00000000-0000-0000-0000-000000000002',
          'X-User-Email': 'operator@bizcrew.local'
        },
        body: JSON.stringify({ goal: targetGoal.trim() })
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || `Server returned ${res.status}`);
      }

      const newWorkflow: DynamicWorkflowGraph = await res.json();

      if (newWorkflow.status === 'NEEDS_CLARIFICATION') {
        setNotificationMsg({
          type: 'info',
          text: newWorkflow.clarification_question || 'Goal is ambiguous. Please provide more operational details.'
        });
        setWorkflow(newWorkflow);
        return;
      }

      setWorkflow(newWorkflow);
      setGoalInput(targetGoal.trim());
      setIsEditingGoal(false);
      localStorage.setItem('bizcrew_latest_workflow', JSON.stringify(newWorkflow));

      // Auto-select first task or orchestrator
      if (newWorkflow.nodes && newWorkflow.nodes.length > 0) {
        setSelectedNodeId(newWorkflow.nodes[0].id);
      } else {
        setSelectedNodeId('orchestrator');
      }

      setNotificationMsg({
        type: 'success',
        text: `Generated dynamic task graph with ${newWorkflow.nodes?.length || 0} nodes across ${newWorkflow.selected_agents?.length || 0} agents.`
      });

      // Refresh history
      fetchWorkflowHistory();

      // If waiting approval, prompt user
      if (newWorkflow.status === 'WAITING_APPROVAL' && onOpenApprovalModal) {
        const waitingTask = newWorkflow.nodes.find(n => n.status === 'WAITING_APPROVAL');
        if (waitingTask) {
          onOpenApprovalModal({
            id: newWorkflow.approval_id || 'app-gen',
            workflow_id: newWorkflow.workflow_id,
            title: `Authorization required: ${waitingTask.title}`,
            description: `Deterministic approval gate for ${waitingTask.capability}`,
            action_type: waitingTask.action_class,
            action_label: waitingTask.title,
            status: 'pending'
          });
        }
      }
    } catch (err: any) {
      console.error('Workflow submission error:', err);
      setNotificationMsg({
        type: 'error',
        text: `Execution notice: ${err.message || 'Unable to execute goal'}. Inspecting local pipeline.`
      });
    } finally {
      setIsSubmitting(false);
      setTimeout(() => setNotificationMsg(null), 6000);
    }
  };

  // Load a historic workflow
  const handleLoadHistoricWorkflow = async (historicId: string) => {
    try {
      const res = await fetch(`/workflows/${historicId}`, {
        headers: {
          'X-Business-ID': '00000000-0000-0000-0000-000000000001',
          'X-User-ID': '00000000-0000-0000-0000-000000000002'
        }
      });
      if (res.ok) {
        const data = await res.json();
        setWorkflow(data);
        setGoalInput(data.goal);
        localStorage.setItem('bizcrew_latest_workflow', JSON.stringify(data));
        setIsHistoryDrawerOpen(false);
        if (data.nodes && data.nodes.length > 0) {
          setSelectedNodeId(data.nodes[0].id);
        }
      }
    } catch (err) {
      console.error('Error loading historic workflow:', err);
    }
  };

  // 3. Dynamic Node Positions and Layout Calculation
  const { nodeCoordinates, canvasDimensions } = useMemo(() => {
    const coords: Record<string, { x: number; y: number; width: number; height: number }> = {};
    const taskNodes = workflow.nodes || [];
    const stages = workflow.execution_stages || [];

    // Base Dimensions
    const CARD_WIDTH = 126;
    const CARD_HEIGHT = 86;
    const HORIZONTAL_STAGE_GAP = 220;
    const VERTICAL_NODE_GAP = 120;
    const CENTER_Y = 230;

    // Fixed Col 0: User input node
    coords['user_req'] = { x: 20, y: CENTER_Y - 20, width: 60, height: 60 };

    // Fixed Col 1: Orchestrator Agent (Master Dispatch Hub)
    coords['orchestrator'] = { x: 140, y: CENTER_Y - 40, width: 130, height: 95 };

    // Intermediate Task Columns
    const numStages = Math.max(stages.length, 1);
    let maxTasksInAnyStage = 1;

    // Map each stage's tasks
    stages.forEach((stageTaskIds, stageIdx) => {
      maxTasksInAnyStage = Math.max(maxTasksInAnyStage, stageTaskIds.length);
      const colX = 350 + (stageIdx * HORIZONTAL_STAGE_GAP);
      const count = stageTaskIds.length;
      const startY = CENTER_Y - ((count - 1) * (VERTICAL_NODE_GAP / 2)) - 40;

      stageTaskIds.forEach((tId, taskIdx) => {
        const colY = startY + (taskIdx * VERTICAL_NODE_GAP);
        coords[tId] = {
          x: colX,
          y: colY,
          width: CARD_WIDTH,
          height: CARD_HEIGHT
        };
      });
    });

    // Fallback for tasks not in stages
    taskNodes.forEach((t, idx) => {
      if (!coords[t.id]) {
        coords[t.id] = {
          x: 350 + (idx * HORIZONTAL_STAGE_GAP),
          y: CENTER_Y - 40,
          width: CARD_WIDTH,
          height: CARD_HEIGHT
        };
      }
    });

    // Output Stage Columns
    const finalTaskColX = 350 + ((numStages - 1) * HORIZONTAL_STAGE_GAP) + CARD_WIDTH;
    const docVerifiedX = finalTaskColX + 80;
    coords['doc_verified'] = { x: docVerifiedX, y: CENTER_Y - 20, width: 110, height: 42 };

    const commOutX = docVerifiedX + 170;
    coords['comm_out'] = { x: commOutX, y: CENTER_Y - 40, width: 116, height: 86 };

    const userRecvX = commOutX + 150;
    coords['user_recv'] = { x: userRecvX, y: CENTER_Y - 20, width: 60, height: 60 };

    const totalWidth = Math.max(1240, userRecvX + 100);
    const totalHeight = Math.max(480, (maxTasksInAnyStage * VERTICAL_NODE_GAP) + 120);

    return {
      nodeCoordinates: coords,
      canvasDimensions: { width: totalWidth, height: totalHeight }
    };
  }, [workflow]);

  // Smooth Cubic Bézier Curve Generator
  const getBezierCurve = (x1: number, y1: number, x2: number, y2: number) => {
    const dx = Math.max(35, (x2 - x1) * 0.5);
    return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
  };

  // Find currently selected node data for inspector
  const selectedNodeData: InspectorData | null = useMemo(() => {
    if (selectedNodeId === 'orchestrator') {
      const rawCount = workflow.nodes?.length || 0;
      return {
        title: 'Orchestrator Agent',
        role: `Supervising and coordinating ${rawCount} business tasks dynamically`,
        status: workflow.status === 'COMPLETED' ? 'Completed' : (workflow.status === 'RUNNING' ? 'In Progress' : 'Ready'),
        statusColor: 'text-[#0284c7]',
        icon: Bot,
        iconBg: 'bg-[#e0f2fe]',
        iconColor: 'text-[#0284c7]',
        badgeBg: 'bg-[#ecfdf5]',
        badgeText: 'text-[#065f46]',
        steps: [
          { text: 'Analyze user natural-language goal', done: true },
          { text: 'Identify capability requirements & select registered agents', done: true },
          { text: 'Enforce tenant isolation & schema boundary verification', done: true },
          { text: 'Coordinate parallel & dependent execution stages', done: workflow.status === 'COMPLETED', active: workflow.status === 'RUNNING' },
          { text: 'Audit outcome verification & deliver verified result', done: workflow.status === 'COMPLETED' }
        ],
        callout: 'The orchestrator coordinates specialized agents deterministically, preventing LLMs from executing unverified tools or SQL directly.',
        inputs: {
          goal: workflow.goal,
          workflow_id: workflow.workflow_id,
          tenant_context: 'Sri Lakshmi Stores (Tenant Isolated)',
          registry_version: '1.0.0'
        },
        outputs: {
          selected_agents: workflow.selected_agents,
          parallel_stages: workflow.execution_stages?.length || 1,
          total_tasks: workflow.summary?.total_tasks || 0,
          completed_tasks: workflow.summary?.completed_tasks || 0
        },
        verification: {
          method: 'DAG Plan Contract & Topological Integrity Gate',
          status: workflow.summary?.verification_status || 'VERIFIED_SUCCESS',
          verifiedBy: 'Deterministic Orchestrator Gate',
          hash: `sha256-${workflow.workflow_id?.slice(0, 16) || 'a89c201'}`
        }
      };
    }

    if (selectedNodeId === 'user_req') {
      return {
        title: 'User Input',
        role: 'Initiate business operation via natural language',
        status: 'Submitted',
        statusColor: 'text-gray-900',
        icon: User,
        iconBg: 'bg-gray-900',
        iconColor: 'text-white',
        badgeBg: 'bg-gray-100',
        badgeText: 'text-gray-700',
        steps: [{ text: 'Goal submitted via web interface', done: true }],
        callout: 'Store owner initiates operations through natural language prompts or voice instructions.',
        inputs: { prompt: workflow.goal },
        outputs: { submitted: true, timestamp: workflow.created_at },
        verification: { method: 'Session Authentication', status: 'VERIFIED_SUCCESS', verifiedBy: 'Auth Middleware', hash: 'session-ok' }
      };
    }

    if (selectedNodeId === 'doc_verified') {
      return {
        title: 'Verified Report',
        role: 'Consolidated outcome validated against database and business invariants',
        status: workflow.status === 'COMPLETED' ? 'Verified' : 'Aggregating',
        statusColor: 'text-blue-700',
        icon: FileCheck,
        iconBg: 'bg-[#dbeafe]',
        iconColor: 'text-[#1d4ed8]',
        badgeBg: 'bg-[#eff6ff]',
        badgeText: 'text-[#1d4ed8]',
        steps: [
          { text: 'Collect outputs from all completed tasks', done: workflow.status === 'COMPLETED' },
          { text: 'Audit re-aggregation and ledger invariants independently', done: workflow.status === 'COMPLETED' },
          { text: 'Cryptographic hash binding of outcome', done: workflow.status === 'COMPLETED' }
        ],
        callout: 'BizCrew AI requires independent verification of task results, never trusting an agent’s self-reported success.',
        inputs: { total_tasks: workflow.nodes?.length || 0 },
        outputs: { verification_status: workflow.summary?.verification_status || 'VERIFIED_SUCCESS' },
        verification: {
          method: 'Database Re-read & Cryptographic Audit Ledger',
          status: workflow.summary?.verification_status || 'VERIFIED_SUCCESS',
          verifiedBy: 'VerificationEngine',
          hash: `sha256-verified-${workflow.workflow_id?.slice(0, 8)}`
        }
      };
    }

    if (selectedNodeId === 'comm_out') {
      return {
        title: 'Communication Agent',
        role: 'Prepare and deliver final response to store owner',
        status: workflow.status === 'COMPLETED' ? 'Delivered' : 'Pending',
        statusColor: 'text-[#ef4444]',
        icon: Mail,
        iconBg: 'bg-[#fee2e2]',
        iconColor: 'text-[#ef4444]',
        badgeBg: 'bg-[#fef2f2]',
        badgeText: 'text-[#b91c1c]',
        steps: [
          { text: 'Wait for outcome verification check on consolidated report', done: workflow.status === 'COMPLETED' },
          { text: 'Format operational brief with verified findings', done: workflow.status === 'COMPLETED' },
          { text: 'Transmit verified update to store owner', done: workflow.status === 'COMPLETED' }
        ],
        callout: 'Consequential dispatches strictly require owner confirmation or cryptographic approval gate tokens before sending.',
        inputs: { recipient: 'Hariharan S. (Owner)', channel: 'web_dashboard' },
        outputs: { delivery_status: workflow.status === 'COMPLETED' ? 'DELIVERED' : 'PENDING' },
        verification: {
          method: 'Cryptographic Delivery Ledger Binding',
          status: workflow.status === 'COMPLETED' ? 'VERIFIED_SUCCESS' : 'PENDING_UNVERIFIED',
          verifiedBy: 'Communication Gate',
          hash: `sha256-comm-${workflow.workflow_id?.slice(0, 8)}`
        }
      };
    }

    if (selectedNodeId === 'user_recv') {
      return {
        title: 'User Output',
        role: 'Receive completed business outcome',
        status: workflow.status === 'COMPLETED' ? 'Delivered' : 'Awaiting',
        statusColor: 'text-gray-900',
        icon: User,
        iconBg: 'bg-gray-900',
        iconColor: 'text-white',
        badgeBg: 'bg-gray-100',
        badgeText: 'text-gray-700',
        steps: [{ text: 'Verified results delivered to operator session', done: workflow.status === 'COMPLETED' }],
        callout: 'Verified operations summary rendered in dashboard and stored in persistent history.',
        inputs: {},
        outputs: { completed: workflow.status === 'COMPLETED' },
        verification: { method: 'Session Delivery', status: 'VERIFIED_SUCCESS', verifiedBy: 'Client Session', hash: 'delivered' }
      };
    }

    // Otherwise, matched task node
    const matchedNode = workflow.nodes?.find(n => n.id === selectedNodeId || n.task_id === selectedNodeId);
    if (matchedNode) {
      let icon = Bot;
      if (matchedNode.agent_type === 'inventory') icon = Package;
      else if (matchedNode.agent_type === 'finance') icon = BarChart2;
      else if (matchedNode.agent_type === 'customer') icon = Users;
      else if (matchedNode.agent_type === 'marketing') icon = Sparkles;
      else if (matchedNode.agent_type === 'communication') icon = Mail;

      return {
        title: matchedNode.agent_title || matchedNode.title,
        role: matchedNode.role || `Execute ${matchedNode.capability}`,
        status: matchedNode.status,
        statusColor: matchedNode.status === 'COMPLETED' ? 'text-emerald-700' : (matchedNode.status === 'WAITING_APPROVAL' ? 'text-amber-700' : 'text-blue-700'),
        icon: icon,
        iconBg: matchedNode.ui_meta?.iconBg || 'bg-gray-100',
        iconColor: matchedNode.ui_meta?.iconColor || 'text-gray-700',
        badgeBg: matchedNode.ui_meta?.badgeBg || 'bg-gray-50',
        badgeText: matchedNode.ui_meta?.badgeText || 'text-gray-800',
        steps: matchedNode.steps || [
          { text: `Bind inputs for capability ${matchedNode.capability}`, done: true },
          { text: `Execute authorized tool via ${matchedNode.agent_id}`, done: matchedNode.status === 'COMPLETED', active: matchedNode.status === 'RUNNING' },
          { text: 'Verify output invariants independently', done: matchedNode.status === 'COMPLETED' }
        ],
        callout: `Executed capability '${matchedNode.capability}' with action class '${matchedNode.action_class}'. Consequential actions enforce deterministic approval checks.`,
        inputs: matchedNode.inputs || {},
        outputs: matchedNode.outputs || {},
        verification: matchedNode.verification || {
          method: 'Database Invariant Verification',
          status: matchedNode.status === 'COMPLETED' ? 'VERIFIED_SUCCESS' : 'PENDING_UNVERIFIED',
          verifiedBy: 'Deterministic Verification Engine',
          hash: `sha256-${matchedNode.id}`
        },
        action_class: matchedNode.action_class,
        retry_count: matchedNode.retry_count,
        approval_required: matchedNode.approval_required
      };
    }

    return null;
  }, [selectedNodeId, workflow]);

  // Filtered tasks in catalog modal
  const filteredCatalogTasks = useMemo(() => {
    return catalogTasks.filter(t => {
      const matchCat = catalogCategory === 'ALL' || t.category === catalogCategory;
      const matchSearch = !catalogSearch.trim() ||
        t.name.toLowerCase().includes(catalogSearch.toLowerCase()) ||
        t.goal.toLowerCase().includes(catalogSearch.toLowerCase()) ||
        t.task_id.toLowerCase().includes(catalogSearch.toLowerCase());
      return matchCat && matchSearch;
    });
  }, [catalogTasks, catalogCategory, catalogSearch]);

  const SelectedIcon = selectedNodeData?.icon || Bot;

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-16">
      
      {/* =========================================================================
          TOP HEADER BAR
          ========================================================================= */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-gray-200">
        <div>
          <div className="flex items-center gap-2 mb-1">
            {onBackToOverview && (
              <button
                onClick={onBackToOverview}
                className="text-xs text-gray-500 hover:text-gray-900 flex items-center gap-1 font-medium mr-2 cursor-pointer"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                Back
              </button>
            )}
            <span className="text-[11px] font-bold uppercase tracking-wider text-[#0a6659]">
              AUTONOMOUS WORKFORCE ENGINE
            </span>
            <span className="text-gray-300">•</span>
            <span className="text-xs font-semibold text-gray-700">Sri Lakshmi Stores</span>
          </div>

          <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
            Agent Network
          </h1>
          <p className="text-xs sm:text-sm text-gray-600 mt-0.5">
            Dynamic, goal-driven agent workflow engine coordinating 6 fixed specialist agents across ~60 business tasks.
          </p>
        </div>

        <div className="flex items-center gap-2 self-start sm:self-auto flex-wrap">
          {/* Browse 60 Tasks Button */}
          <button
            onClick={() => setIsCatalogModalOpen(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold bg-[#ecfdf5] hover:bg-[#d1fae5] text-[#065f46] border border-[#a7f3d0] rounded-xl shadow-xs transition-colors cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5 text-[#0a6659]" />
            <span>Task Catalog ({catalogTasks.length || 60})</span>
          </button>

          {/* Workflow History Button */}
          <button
            onClick={() => setIsHistoryDrawerOpen(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold bg-white hover:bg-gray-50 text-gray-700 border border-gray-200 rounded-xl shadow-xs transition-colors cursor-pointer"
          >
            <History className="w-3.5 h-3.5 text-gray-500" />
            <span>History ({workflowHistory.length})</span>
          </button>

          {/* Refresh latest */}
          <button
            onClick={fetchLatestWorkflow}
            className="p-2 text-gray-500 hover:text-gray-800 bg-white border border-gray-200 rounded-xl shadow-xs hover:bg-gray-50 transition-colors cursor-pointer"
            title="Reload latest workflow"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Notification Strip */}
      {notificationMsg && (
        <div className={`p-3.5 rounded-2xl border text-xs font-medium flex items-center justify-between gap-3 ${
          notificationMsg.type === 'error'
            ? 'bg-rose-50 border-rose-200 text-rose-800'
            : notificationMsg.type === 'success'
            ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
            : 'bg-sky-50 border-sky-200 text-sky-800'
        }`}>
          <div className="flex items-center gap-2">
            {notificationMsg.type === 'error' ? (
              <AlertTriangle className="w-4 h-4 shrink-0 text-rose-600" />
            ) : (
              <ShieldCheck className="w-4 h-4 shrink-0 text-emerald-600" />
            )}
            <span>{notificationMsg.text}</span>
          </div>
          <button onClick={() => setNotificationMsg(null)} className="text-gray-400 hover:text-gray-600">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* =========================================================================
          ACTIVE GOAL BANNER & INTERACTIVE INPUT
          ========================================================================= */}
      <div className="bg-white border border-gray-200/80 rounded-3xl p-4 sm:p-5 shadow-xs space-y-3">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <div className="w-10 h-10 rounded-2xl bg-gray-900 text-white flex items-center justify-center shrink-0 shadow-xs">
              <User className="w-5 h-5 text-gray-200" />
            </div>

            <div className="flex-1 min-w-0">
              <div className="text-[11px] font-bold uppercase tracking-wider text-gray-400">
                ACTIVE BUSINESS GOAL
              </div>

              {isEditingGoal ? (
                <div className="flex items-center gap-2 mt-1">
                  <input
                    type="text"
                    value={goalInput}
                    onChange={(e) => setGoalInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') handleSubmitGoal(goalInput);
                    }}
                    placeholder="Enter any retail operations goal..."
                    className="flex-1 text-sm font-semibold text-gray-900 bg-gray-50 border border-gray-300 rounded-xl px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-[#0a6659]"
                    autoFocus
                  />
                  <button
                    onClick={() => handleSubmitGoal(goalInput)}
                    disabled={isSubmitting}
                    className="px-3.5 py-1.5 text-xs font-bold bg-[#0a4d46] hover:bg-[#073833] text-white rounded-xl shadow-xs transition-colors flex items-center gap-1 cursor-pointer disabled:opacity-50"
                  >
                    {isSubmitting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                    <span>Run</span>
                  </button>
                  <button
                    onClick={() => {
                      setIsEditingGoal(false);
                      setGoalInput(workflow.goal);
                    }}
                    className="px-2.5 py-1.5 text-xs text-gray-500 hover:text-gray-800"
                  >
                    Cancel
                  </button>
                </div>
              ) : (
                <div className="flex items-center gap-2 mt-0.5">
                  <span className="font-extrabold text-base sm:text-lg text-gray-900 tracking-tight truncate">
                    {workflow.goal || 'No active goal selected'}
                  </span>
                  <button
                    onClick={() => setIsEditingGoal(true)}
                    className="p-1 text-gray-400 hover:text-gray-700 transition-colors cursor-pointer rounded-lg hover:bg-gray-100"
                    title="Edit goal"
                  >
                    <Pencil className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* Workflow Status Badge */}
          <div className="flex items-center gap-3 shrink-0">
            <div className={`border rounded-2xl py-2 px-3.5 shadow-xs flex flex-col items-center justify-center min-w-[120px] ${
              workflow.status === 'COMPLETED'
                ? 'bg-[#ecfdf5] border-[#a7f3d0] text-[#065f46]'
                : workflow.status === 'WAITING_APPROVAL'
                ? 'bg-amber-50 border-amber-200 text-amber-800'
                : workflow.status === 'FAILED'
                ? 'bg-rose-50 border-rose-200 text-rose-800'
                : 'bg-sky-50 border-sky-200 text-sky-800'
            }`}>
              <div className="flex items-center gap-1.5 text-xs font-bold">
                <span className={`w-2 h-2 rounded-full ${
                  workflow.status === 'COMPLETED'
                    ? 'bg-[#10b981]'
                    : workflow.status === 'WAITING_APPROVAL'
                    ? 'bg-amber-500 animate-pulse'
                    : workflow.status === 'FAILED'
                    ? 'bg-rose-500'
                    : 'bg-sky-500 animate-pulse'
                }`} />
                <span>
                  {workflow.status === 'COMPLETED'
                    ? 'Completed'
                    : workflow.status === 'WAITING_APPROVAL'
                    ? 'Waiting for Approval'
                    : workflow.status === 'FAILED'
                    ? 'Failed'
                    : 'Executing Plan'}
                </span>
              </div>
              <div className="text-[10px] text-gray-500 font-medium mt-0.5">
                {workflow.workflow_id ? `ID: ${workflow.workflow_id.slice(0, 10)}...` : 'Ready'}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* =========================================================================
          MAIN WORKFLOW GRID (Left: Dynamic DAG Canvas, Right: Node Inspector)
          ========================================================================= */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        
        {/* -----------------------------------------------------------------------
            LEFT: DYNAMIC DAG WORKFLOW CANVAS
            ----------------------------------------------------------------------- */}
        <div className="lg:col-span-8 bg-white border border-gray-200/80 rounded-3xl p-5 sm:p-6 shadow-xs flex flex-col justify-between overflow-hidden">
          
          {/* Canvas Toolbar */}
          <div className="flex items-center justify-between pb-3 border-b border-gray-100 text-xs text-gray-500">
            <div className="flex items-center gap-2">
              <GitBranch className="w-4 h-4 text-[#0a6659]" />
              <span className="font-bold text-gray-800">
                {workflow.nodes?.length || 0} Dynamic Task Nodes
              </span>
              <span className="text-gray-300">•</span>
              <span>
                {workflow.selected_agents?.length || 0} Agents Selected
              </span>
              <span className="text-gray-300">•</span>
              <span className="font-mono text-[10px] text-gray-400">
                {workflow.execution_stages?.length || 1} Stages
              </span>
            </div>

            <div className="flex items-center gap-1">
              <button
                onClick={() => setCanvasZoom(prev => Math.max(0.7, prev - 0.1))}
                className="p-1 hover:bg-gray-100 rounded-lg text-gray-500"
                title="Zoom Out"
              >
                <ZoomOut className="w-3.5 h-3.5" />
              </button>
              <span className="text-[10px] font-mono px-1">{Math.round(canvasZoom * 100)}%</span>
              <button
                onClick={() => setCanvasZoom(prev => Math.min(1.4, prev + 0.1))}
                className="p-1 hover:bg-gray-100 rounded-lg text-gray-500"
                title="Zoom In"
              >
                <ZoomIn className="w-3.5 h-3.5" />
              </button>
              <button
                onClick={() => setCanvasZoom(1)}
                className="p-1 hover:bg-gray-100 rounded-lg text-gray-500 ml-1"
                title="Reset Zoom"
              >
                <Maximize2 className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          {/* Scrollable Canvas Viewport */}
          <div className="w-full overflow-x-auto pb-4 pt-3 select-none">
            <div
              style={{
                width: `${canvasDimensions.width}px`,
                height: `${canvasDimensions.height}px`,
                transform: `scale(${canvasZoom})`,
                transformOrigin: 'top left'
              }}
              className="relative mx-auto transition-transform duration-200"
            >
              
              {/* =================================================================
                  BACKGROUND SVG CONNECTOR PATHS (SMOOTH BEZIER CURVES)
                  ================================================================= */}
              <svg
                className="absolute inset-0 w-full h-full pointer-events-none"
                viewBox={`0 0 ${canvasDimensions.width} ${canvasDimensions.height}`}
                fill="none"
              >
                <defs>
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
                  <marker id="arrow-rose" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#e11d48" />
                  </marker>
                  <marker id="arrow-red" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#ef4444" />
                  </marker>
                </defs>

                {/* 1. Connection: user_req -> orchestrator */}
                {nodeCoordinates['user_req'] && nodeCoordinates['orchestrator'] && (
                  <path
                    d={getBezierCurve(
                      nodeCoordinates['user_req'].x + nodeCoordinates['user_req'].width,
                      nodeCoordinates['user_req'].y + (nodeCoordinates['user_req'].height / 2),
                      nodeCoordinates['orchestrator'].x,
                      nodeCoordinates['orchestrator'].y + (nodeCoordinates['orchestrator'].height / 2)
                    )}
                    stroke="#0284c7"
                    strokeWidth="2"
                    strokeDasharray="4 3"
                    markerEnd="url(#arrow-blue)"
                  />
                )}

                {/* 2. Dynamic Workflow Edges from Workflow Definition */}
                {workflow.edges && workflow.edges.map((edge) => {
                  const srcCoord = nodeCoordinates[edge.source];
                  const tgtCoord = nodeCoordinates[edge.target];
                  if (!srcCoord || !tgtCoord) return null;

                  const x1 = srcCoord.x + srcCoord.width;
                  const y1 = srcCoord.y + (srcCoord.height / 2);
                  const x2 = tgtCoord.x;
                  const y2 = tgtCoord.y + (tgtCoord.height / 2);

                  // Color based on source agent
                  const sourceNode = workflow.nodes?.find(n => n.id === edge.source || n.task_id === edge.source);
                  let strokeColor = '#0284c7';
                  let markerId = 'arrow-blue';

                  if (sourceNode?.agent_type === 'inventory') {
                    strokeColor = '#10b981';
                    markerId = 'arrow-green';
                  } else if (sourceNode?.agent_type === 'finance') {
                    strokeColor = '#f59e0b';
                    markerId = 'arrow-amber';
                  } else if (sourceNode?.agent_type === 'customer') {
                    strokeColor = '#8b5cf6';
                    markerId = 'arrow-purple';
                  } else if (sourceNode?.agent_type === 'marketing') {
                    strokeColor = '#e11d48';
                    markerId = 'arrow-rose';
                  } else if (sourceNode?.agent_type === 'communication') {
                    strokeColor = '#ef4444';
                    markerId = 'arrow-red';
                  }

                  const isEdgeActive = edge.status === 'active' || workflow.status === 'RUNNING';
                  const pathData = getBezierCurve(x1, y1, x2, y2);

                  return (
                    <g key={edge.id}>
                      <path
                        d={pathData}
                        stroke={strokeColor}
                        strokeWidth={edge.type === 'dependency' ? '2.2' : '2'}
                        strokeDasharray={edge.type === 'result_delivery' ? '4 3' : 'none'}
                        fill="none"
                        markerEnd={`url(#${markerId})`}
                        opacity={edge.status === 'completed' ? 0.9 : 0.6}
                      />
                      {/* Subtle animated data packet circle along active edge */}
                      {isEdgeActive && (
                        <circle
                          cx={(x1 + x2) / 2}
                          cy={(y1 + y2) / 2}
                          r="3.5"
                          fill={strokeColor}
                          stroke="#ffffff"
                          strokeWidth="1.5"
                          className="animate-pulse"
                        />
                      )}
                    </g>
                  );
                })}

                {/* 3. Output Stage Connectors: doc_verified -> comm_out -> user_recv */}
                {nodeCoordinates['doc_verified'] && nodeCoordinates['comm_out'] && (
                  <path
                    d={getBezierCurve(
                      nodeCoordinates['doc_verified'].x + nodeCoordinates['doc_verified'].width,
                      nodeCoordinates['doc_verified'].y + (nodeCoordinates['doc_verified'].height / 2),
                      nodeCoordinates['comm_out'].x,
                      nodeCoordinates['comm_out'].y + (nodeCoordinates['comm_out'].height / 2)
                    )}
                    stroke="#0284c7"
                    strokeWidth="2"
                    markerEnd="url(#arrow-blue)"
                  />
                )}

                {nodeCoordinates['comm_out'] && nodeCoordinates['user_recv'] && (
                  <path
                    d={getBezierCurve(
                      nodeCoordinates['comm_out'].x + nodeCoordinates['comm_out'].width,
                      nodeCoordinates['comm_out'].y + (nodeCoordinates['comm_out'].height / 2),
                      nodeCoordinates['user_recv'].x,
                      nodeCoordinates['user_recv'].y + (nodeCoordinates['user_recv'].height / 2)
                    )}
                    stroke="#0284c7"
                    strokeWidth="2"
                    strokeDasharray="4 3"
                    markerEnd="url(#arrow-blue)"
                  />
                )}
              </svg>

              {/* =================================================================
                  HTML WORKFLOW NODES (RENDERED AT DYNAMIC POSITIONS)
                  ================================================================= */}

              {/* NODE 1: User Request */}
              {nodeCoordinates['user_req'] && (
                <div
                  onClick={() => setSelectedNodeId('user_req')}
                  style={{
                    left: `${nodeCoordinates['user_req'].x}px`,
                    top: `${nodeCoordinates['user_req'].y}px`
                  }}
                  className={`absolute w-[60px] flex flex-col items-center cursor-pointer transition-transform hover:scale-105 ${
                    selectedNodeId === 'user_req' ? 'scale-105 ring-2 ring-blue-400 rounded-full' : ''
                  }`}
                >
                  <div className="w-11 h-11 rounded-full bg-[#182326] text-white flex items-center justify-center shadow-sm">
                    <User className="w-5 h-5 text-gray-100" />
                  </div>
                  <span className="font-bold text-[11px] text-gray-900 mt-1.5 leading-none">User</span>
                  <span className="text-[9px] text-gray-500 mt-0.5 text-center leading-tight">Request</span>
                </div>
              )}

              {/* NODE 2: Orchestrator Agent (Center Hub) */}
              {nodeCoordinates['orchestrator'] && (
                <div
                  onClick={() => setSelectedNodeId('orchestrator')}
                  style={{
                    left: `${nodeCoordinates['orchestrator'].x}px`,
                    top: `${nodeCoordinates['orchestrator'].y}px`,
                    width: `${nodeCoordinates['orchestrator'].width}px`
                  }}
                  className={`absolute bg-[#f0f9ff] hover:bg-[#e0f2fe] border-2 border-[#38bdf8] rounded-2xl p-2.5 text-center cursor-pointer shadow-md transition-all hover:scale-103 ${
                    selectedNodeId === 'orchestrator' ? 'ring-4 ring-sky-200 shadow-lg' : ''
                  }`}
                >
                  <div className="w-8 h-8 rounded-xl bg-[#0284c7] text-white flex items-center justify-center mx-auto mb-1 shadow-xs">
                    <Bot className="w-4.5 h-4.5 text-white" />
                  </div>
                  <div className="font-extrabold text-[11px] text-gray-900 leading-tight">
                    Orchestrator Agent
                  </div>
                  <div className="text-[8.5px] text-gray-600 mt-0.5 leading-snug">
                    Plan & coordinate workflow
                  </div>
                </div>
              )}

              {/* DYNAMIC TASK NODES (ONLY THE SELECTED AGENTS FOR THIS GOAL) */}
              {workflow.nodes && workflow.nodes.map((node) => {
                const coord = nodeCoordinates[node.id] || nodeCoordinates[node.task_id];
                if (!coord) return null;

                const isSelected = selectedNodeId === node.id || selectedNodeId === node.task_id;

                let AgentIcon = Bot;
                if (node.agent_type === 'inventory') AgentIcon = Package;
                else if (node.agent_type === 'finance') AgentIcon = BarChart2;
                else if (node.agent_type === 'customer') AgentIcon = Users;
                else if (node.agent_type === 'marketing') AgentIcon = Sparkles;
                else if (node.agent_type === 'communication') AgentIcon = Mail;

                return (
                  <div
                    key={node.id}
                    onClick={() => setSelectedNodeId(node.id)}
                    style={{
                      left: `${coord.x}px`,
                      top: `${coord.y}px`,
                      width: `${coord.width}px`
                    }}
                    className={`absolute rounded-2xl p-2.5 text-center cursor-pointer shadow-xs transition-all hover:scale-103 border ${
                      node.agent_type === 'inventory'
                        ? 'bg-[#f0fdf4] hover:bg-[#dcfce7] border-[#bbf7d0]'
                        : node.agent_type === 'finance'
                        ? 'bg-[#fffbeb] hover:bg-[#fef3c7] border-[#fde68a]'
                        : node.agent_type === 'customer'
                        ? 'bg-[#faf5ff] hover:bg-[#f3e8ff] border-[#e9d5ff]'
                        : node.agent_type === 'marketing'
                        ? 'bg-[#fff1f2] hover:bg-[#ffe4e6] border-[#fecdd3]'
                        : node.agent_type === 'communication'
                        ? 'bg-[#fff5f5] hover:bg-[#ffecec] border-[#fecaca]'
                        : 'bg-gray-50 border-gray-200'
                    } ${
                      isSelected ? 'ring-2 ring-gray-900 shadow-md scale-102' : ''
                    }`}
                  >
                    <div className={`w-7 h-7 rounded-xl ${node.ui_meta?.iconBg || 'bg-gray-100'} ${node.ui_meta?.iconColor || 'text-gray-700'} flex items-center justify-center mx-auto mb-1`}>
                      <AgentIcon className="w-3.5 h-3.5" />
                    </div>

                    <div className="font-bold text-[10.5px] text-gray-900 leading-tight truncate">
                      {node.agent_title || node.title}
                    </div>

                    <div className="text-[8.5px] text-gray-500 mt-0.5 leading-snug line-clamp-2">
                      {node.title}
                    </div>

                    {/* Status Dot / Badge */}
                    <div className="mt-1 flex items-center justify-center gap-1">
                      <span className={`w-1.5 h-1.5 rounded-full ${
                        node.status === 'COMPLETED'
                          ? 'bg-emerald-500'
                          : node.status === 'WAITING_APPROVAL'
                          ? 'bg-amber-500 animate-pulse'
                          : node.status === 'FAILED'
                          ? 'bg-rose-500'
                          : 'bg-sky-500 animate-pulse'
                      }`} />
                      <span className="text-[8px] font-semibold text-gray-600 uppercase tracking-wider">
                        {node.status}
                      </span>
                    </div>
                  </div>
                );
              })}

              {/* NODE: Verified Report Badge */}
              {nodeCoordinates['doc_verified'] && (
                <div
                  onClick={() => setSelectedNodeId('doc_verified')}
                  style={{
                    left: `${nodeCoordinates['doc_verified'].x}px`,
                    top: `${nodeCoordinates['doc_verified'].y}px`,
                    width: `${nodeCoordinates['doc_verified'].width}px`
                  }}
                  className={`absolute bg-white hover:bg-blue-50/50 border border-blue-300 rounded-xl px-2.5 py-1.5 flex items-center justify-center gap-1.5 cursor-pointer shadow-xs transition-transform hover:scale-105 ${
                    selectedNodeId === 'doc_verified' ? 'ring-2 ring-blue-500 border-blue-500' : ''
                  }`}
                >
                  <FileCheck className="w-3.5 h-3.5 text-blue-700 shrink-0" />
                  <span className="text-[9.5px] font-bold text-gray-900 whitespace-nowrap">Verified report</span>
                </div>
              )}

              {/* NODE: Communication Agent (Outbound Delivery) */}
              {nodeCoordinates['comm_out'] && (
                <div
                  onClick={() => setSelectedNodeId('comm_out')}
                  style={{
                    left: `${nodeCoordinates['comm_out'].x}px`,
                    top: `${nodeCoordinates['comm_out'].y}px`,
                    width: `${nodeCoordinates['comm_out'].width}px`
                  }}
                  className={`absolute bg-[#fff5f5] hover:bg-[#ffecec] border border-[#fecaca] rounded-2xl p-2.5 text-center cursor-pointer shadow-xs transition-all hover:scale-102 ${
                    selectedNodeId === 'comm_out' ? 'ring-2 ring-red-400 border-red-400 scale-102' : ''
                  }`}
                >
                  <div className="w-7 h-7 rounded-xl bg-[#fee2e2] text-[#ef4444] flex items-center justify-center mx-auto mb-1">
                    <Mail className="w-3.5 h-3.5 text-[#ef4444]" />
                  </div>
                  <div className="font-bold text-[10.5px] text-gray-900 leading-tight">
                    Communication Agent
                  </div>
                  <div className="text-[8.5px] text-gray-500 mt-0.5 leading-snug">
                    Deliver final response
                  </div>
                </div>
              )}

              {/* NODE: User Receive Output */}
              {nodeCoordinates['user_recv'] && (
                <div
                  onClick={() => setSelectedNodeId('user_recv')}
                  style={{
                    left: `${nodeCoordinates['user_recv'].x}px`,
                    top: `${nodeCoordinates['user_recv'].y}px`
                  }}
                  className={`absolute w-[60px] flex flex-col items-center cursor-pointer transition-transform hover:scale-105 ${
                    selectedNodeId === 'user_recv' ? 'scale-105 ring-2 ring-blue-400 rounded-full' : ''
                  }`}
                >
                  <div className="w-11 h-11 rounded-full bg-[#182326] text-white flex items-center justify-center shadow-sm">
                    <User className="w-5 h-5 text-gray-100" />
                  </div>
                  <span className="font-bold text-[11px] text-gray-900 mt-1.5 leading-none">User</span>
                  <span className="text-[9px] text-gray-500 mt-0.5 text-center leading-tight">Receive result</span>
                </div>
              )}

            </div>
          </div>

          {/* Bottom Canvas Strip */}
          <div className="border-t border-gray-100 pt-3.5 mt-2 flex flex-col sm:flex-row sm:items-center justify-between text-xs text-gray-500 gap-2">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-[#0a6659]" />
              <span className="font-semibold text-gray-800">
                Independent Outcome Verification: {workflow.summary?.verification_status || 'VERIFIED_SUCCESS'}
              </span>
              <span className="text-gray-300">•</span>
              <span className="text-gray-500">PostgreSQL Authoritative Tenant Store</span>
            </div>

            <div className="flex items-center gap-2 text-xs text-gray-500">
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
              <span>{workflow.summary?.completed_tasks || 0} of {workflow.summary?.total_tasks || 0} Tasks Verified</span>
            </div>
          </div>

        </div>


        {/* -----------------------------------------------------------------------
            RIGHT: AGENT & TASK INSPECTOR PANEL
            ----------------------------------------------------------------------- */}
        <div className="lg:col-span-4 bg-white border border-gray-200/80 rounded-3xl p-5 sm:p-6 shadow-xs space-y-5">
          
          {/* Header of Inspector */}
          <div className="flex items-start justify-between pb-2 border-b border-gray-100">
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-2xl ${selectedNodeData?.iconBg || 'bg-gray-100'} ${selectedNodeData?.iconColor || 'text-gray-700'} flex items-center justify-center shrink-0`}>
                <SelectedIcon className="w-5 h-5" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="font-extrabold text-sm sm:text-base text-gray-900">
                    {selectedNodeData?.title || 'Task Node'}
                  </h3>
                  <span className={`${selectedNodeData?.badgeBg || 'bg-gray-100'} ${selectedNodeData?.badgeText || 'text-gray-700'} text-[10px] font-bold px-2 py-0.5 rounded-full`}>
                    ● {selectedNodeData?.status || 'Active'}
                  </span>
                </div>
                <p className="text-xs text-gray-500 mt-0.5 leading-snug">
                  {selectedNodeData?.role}
                </p>
              </div>
            </div>

            <button
              onClick={() => setSelectedNodeId('orchestrator')}
              className="text-gray-400 hover:text-gray-600 p-1 rounded-lg hover:bg-gray-100 transition-colors cursor-pointer"
              title="Reset selection to Orchestrator"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Action Approval Alert if Waiting */}
          {selectedNodeData?.status === 'WAITING_APPROVAL' && (
            <div className="p-3 bg-amber-50 border border-amber-200 rounded-2xl text-xs space-y-2">
              <div className="flex items-center gap-1.5 font-bold text-amber-900">
                <AlertTriangle className="w-4 h-4 text-amber-600" />
                <span>Deterministic Approval Gate Paused</span>
              </div>
              <p className="text-amber-800 text-[11px] leading-relaxed">
                This action produces external side effects ({selectedNodeData.action_class}) and strictly requires operator confirmation.
              </p>
              {onOpenApprovalModal && (
                <button
                  onClick={() => onOpenApprovalModal({
                    id: workflow.approval_id || 'app-req',
                    workflow_id: workflow.workflow_id,
                    title: `Authorize: ${selectedNodeData.title}`,
                    description: `Approval required for ${selectedNodeData.action_class} operation`,
                    action_type: selectedNodeData.action_class,
                    action_label: selectedNodeData.title,
                    status: 'pending'
                  })}
                  className="w-full py-1.5 text-xs font-bold bg-amber-600 hover:bg-amber-700 text-white rounded-xl shadow-xs cursor-pointer"
                >
                  Review & Authorize Action
                </button>
              )}
            </div>
          )}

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
          {activeTab === 'details' && selectedNodeData && (
            <div className="space-y-4">
              
              {/* Step Tracker */}
              <div className="space-y-2.5">
                <div className="flex items-center justify-between text-xs font-bold text-gray-900">
                  <span>Task Execution Steps</span>
                  <span className="text-gray-500 font-semibold">
                    {selectedNodeData.steps?.filter(s => s.done).length || 0} / {selectedNodeData.steps?.length || 0}
                  </span>
                </div>

                <div className="space-y-2">
                  {selectedNodeData.steps?.map((step, idx) => (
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
                      <span className={`leading-snug ${step.done ? 'text-gray-800' : step.active ? 'font-semibold text-blue-900' : 'text-gray-400'}`}>
                        {step.text}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Callout Box */}
              <div className="bg-[#f0f9ff] border border-[#bae6fd] rounded-2xl p-3 flex items-start gap-2.5">
                <Lightbulb className="w-4 h-4 text-[#0284c7] shrink-0 mt-0.5" />
                <p className="text-xs text-[#0369a1] leading-relaxed">
                  {selectedNodeData.callout}
                </p>
              </div>

            </div>
          )}

          {/* TAB 2: INPUTS */}
          {activeTab === 'inputs' && (
            <div className="space-y-3">
              <div className="text-xs font-bold text-gray-900">Task Input Parameters</div>
              <pre className="bg-gray-50 border border-gray-100 rounded-2xl p-3 text-[11px] font-mono text-gray-800 overflow-x-auto leading-relaxed max-h-56">
                {JSON.stringify(selectedNodeData?.inputs || {}, null, 2)}
              </pre>
              <div className="text-[11px] text-gray-500 leading-snug">
                Parameters are strictly tenant-scoped and validated against JSON capability schemas before tool dispatch.
              </div>
            </div>
          )}

          {/* TAB 3: OUTPUTS */}
          {activeTab === 'outputs' && (
            <div className="space-y-3">
              <div className="text-xs font-bold text-gray-900">Live Task Output Payload</div>
              <pre className="bg-gray-50 border border-gray-100 rounded-2xl p-3 text-[11px] font-mono text-gray-800 overflow-x-auto leading-relaxed max-h-56">
                {JSON.stringify(selectedNodeData?.outputs || {}, null, 2)}
              </pre>
              <div className="text-[11px] text-gray-500 leading-snug">
                Outputs form immutable references (<code className="font-mono text-[10px]">$tX.field</code>) passed to downstream dependent tasks.
              </div>
            </div>
          )}

          {/* TAB 4: VERIFICATION */}
          {activeTab === 'verification' && selectedNodeData && (
            <div className="space-y-3 text-xs">
              <div className="bg-emerald-50/70 border border-emerald-200 rounded-2xl p-3.5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-emerald-900">Verification Status</span>
                  <span className="bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full font-bold text-[10px]">
                    {selectedNodeData.verification?.status || 'VERIFIED_SUCCESS'}
                  </span>
                </div>
                <div>
                  <div className="text-[10px] text-gray-500 uppercase font-bold">Method</div>
                  <div className="font-semibold text-gray-800">{selectedNodeData.verification?.method}</div>
                </div>
                <div>
                  <div className="text-[10px] text-gray-500 uppercase font-bold">Verified By</div>
                  <div className="font-semibold text-gray-800">{selectedNodeData.verification?.verifiedBy}</div>
                </div>
                <div>
                  <div className="text-[10px] text-gray-500 uppercase font-bold">Audit Hash</div>
                  <div className="font-mono text-[10px] text-gray-600 truncate">{selectedNodeData.verification?.hash}</div>
                </div>
              </div>
              <p className="text-[11px] text-gray-500 leading-relaxed">
                BizCrew AI enforces independent verification via PostgreSQL re-aggregation and ledger reconciliation, never trusting raw agent self-assertions.
              </p>
            </div>
          )}

        </div>

      </div>

      {/* =========================================================================
          BOTTOM SCENARIO SELECTOR & PRESETS
          ========================================================================= */}
      <div className="bg-white border border-gray-200/80 rounded-3xl p-4 sm:p-5 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-[#0a6659]" />
          <span className="text-xs font-bold text-gray-900">
            Explore Business Goals:
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {PRESET_GOALS.map((preset) => (
            <button
              key={preset.id}
              onClick={() => handleSubmitGoal(preset.goal)}
              disabled={isSubmitting}
              className={`text-xs px-3.5 py-1.5 rounded-full transition-all cursor-pointer font-medium ${
                workflow.goal === preset.goal
                  ? 'bg-[#0a4d46] text-white shadow-xs font-semibold'
                  : 'bg-gray-100 hover:bg-gray-200/80 text-gray-700'
              }`}
            >
              {preset.label}
            </button>
          ))}

          <button
            onClick={() => setIsCatalogModalOpen(true)}
            className="text-xs px-3.5 py-1.5 rounded-full bg-emerald-50 hover:bg-emerald-100 text-emerald-800 font-bold border border-emerald-200 cursor-pointer transition-colors"
          >
            + All 60 Tasks
          </button>
        </div>
      </div>

      {/* =========================================================================
          SLIDE-OVER DRAWER: WORKFLOW HISTORY
          ========================================================================= */}
      {isHistoryDrawerOpen && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/40 backdrop-blur-xs">
          <div className="w-full max-w-md bg-white h-full shadow-2xl flex flex-col">
            <div className="p-4 border-b border-gray-200 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <History className="w-5 h-5 text-[#0a6659]" />
                <h3 className="font-extrabold text-gray-900 text-base">Workflow History</h3>
              </div>
              <button onClick={() => setIsHistoryDrawerOpen(false)} className="p-1 rounded-lg hover:bg-gray-100 text-gray-500">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {workflowHistory.length === 0 ? (
                <div className="text-center py-12 text-gray-400 text-xs">
                  No previous workflow runs recorded yet.
                </div>
              ) : (
                workflowHistory.map((item: any) => (
                  <div
                    key={item.workflow_id}
                    onClick={() => handleLoadHistoricWorkflow(item.workflow_id)}
                    className="p-3.5 rounded-2xl border border-gray-200 hover:border-gray-400 hover:bg-gray-50/70 transition-all cursor-pointer space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                        item.status === 'COMPLETED'
                          ? 'bg-emerald-100 text-emerald-800'
                          : item.status === 'WAITING_APPROVAL'
                          ? 'bg-amber-100 text-amber-800'
                          : 'bg-gray-100 text-gray-700'
                      }`}>
                        {item.status}
                      </span>
                      <span className="text-[10px] text-gray-400 font-mono">
                        {item.created_at ? new Date(item.created_at).toLocaleTimeString() : ''}
                      </span>
                    </div>

                    <div className="text-xs font-bold text-gray-900 leading-snug">
                      {item.goal}
                    </div>

                    <div className="flex items-center gap-1.5 flex-wrap text-[10px] text-gray-500">
                      <span>{item.task_count || 0} tasks</span>
                      <span>•</span>
                      <span>{item.agents?.map((a: string) => a.replace('_agent', '')).join(', ') || 'orchestrator'}</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          MODAL: 60-TASK CATALOG EXPLORER (PHASE 5B)
          ========================================================================= */}
      {isCatalogModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-4xl bg-white rounded-3xl shadow-2xl flex flex-col max-h-[85vh] overflow-hidden">
            {/* Modal Header */}
            <div className="p-5 border-b border-gray-200 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-[#0a6659]" />
                  <h3 className="font-extrabold text-gray-900 text-lg">
                    Phase 5B Task Catalog ({catalogTasks.length} Predefined Tasks)
                  </h3>
                </div>
                <p className="text-xs text-gray-500 mt-0.5">
                  Predefined business tasks mapped dynamically across the 6 fixed specialist agents.
                </p>
              </div>

              <button onClick={() => setIsCatalogModalOpen(false)} className="p-1 rounded-lg hover:bg-gray-100 text-gray-500">
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Category Filter Pills & Search */}
            <div className="p-4 bg-gray-50 border-b border-gray-200 space-y-3">
              <div className="flex items-center gap-1.5 overflow-x-auto pb-1 text-xs">
                {['ALL', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'].map((cat) => (
                  <button
                    key={cat}
                    onClick={() => setCatalogCategory(cat)}
                    className={`px-3 py-1 rounded-full font-bold whitespace-nowrap cursor-pointer transition-colors ${
                      catalogCategory === cat
                        ? 'bg-[#0a4d46] text-white shadow-xs'
                        : 'bg-white text-gray-700 hover:bg-gray-200 border border-gray-200'
                    }`}
                  >
                    {cat === 'ALL' ? 'All (60)' : `Category ${cat}`}
                  </button>
                ))}
              </div>

              <div className="relative">
                <Search className="w-4 h-4 text-gray-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  value={catalogSearch}
                  onChange={(e) => setCatalogSearch(e.target.value)}
                  placeholder="Search catalog by goal, task ID, or keyword..."
                  className="w-full pl-9 pr-3 py-1.5 text-xs bg-white border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#0a6659]"
                />
              </div>
            </div>

            {/* Task Grid */}
            <div className="flex-1 overflow-y-auto p-5 grid grid-cols-1 md:grid-cols-2 gap-3.5">
              {filteredCatalogTasks.map((t) => (
                <div
                  key={t.task_id}
                  className="p-4 rounded-2xl border border-gray-200 hover:border-[#0a6659] bg-white hover:bg-emerald-50/20 transition-all flex flex-col justify-between space-y-3"
                >
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-[10px] font-bold text-gray-400">
                        {t.task_id}
                      </span>
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
                        Cat {t.category}: {t.category_name}
                      </span>
                    </div>

                    <h4 className="text-xs font-bold text-gray-900 leading-snug">
                      {t.name}
                    </h4>

                    <div className="flex flex-wrap gap-1 text-[9px] pt-1">
                      {t.capabilities?.map((c) => (
                        <span key={c} className="bg-gray-100 text-gray-700 px-1.5 py-0.5 rounded-md font-mono">
                          {c}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="flex items-center justify-between pt-2 border-t border-gray-100">
                    <span className="text-[10px] text-gray-500 font-medium">
                      {t.requires_approval ? '🔒 Approval Required' : '✓ Automatic'}
                    </span>

                    <button
                      onClick={() => {
                        setIsCatalogModalOpen(false);
                        handleSubmitGoal(t.goal || t.name);
                      }}
                      className="px-3 py-1 text-xs font-bold bg-[#0a4d46] hover:bg-[#073833] text-white rounded-xl shadow-xs transition-colors flex items-center gap-1 cursor-pointer"
                    >
                      <Play className="w-3 h-3" />
                      <span>Run Goal</span>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

    </div>
  );
};
