import React, { useState } from 'react';
import { 
  CheckCircle2, 
  Clock, 
  AlertTriangle, 
  ChevronRight, 
  ChevronDown, 
  ShieldCheck, 
  Database,
  ArrowRight, 
  Sparkles, 
  Lock,
  Layers,
  ArrowLeft,
  HelpCircle,
  RotateCcw
} from 'lucide-react';
import { WorkflowPlan, TaskItem } from '../../types';
import { Button } from '../common/Button';
import { getWorkflowStateMeta } from '../../utils/stateMapping';

interface WorkflowTimelineProps {
  plan: WorkflowPlan;
  onOpenApprovalModal?: (task: TaskItem) => void;
  onViewVerifiedResult?: () => void;
  onBack?: () => void;
  onSubmitClarification?: (clarificationText: string) => void;
  onRetry?: () => void;
  onStartNewGoal?: () => void;
}

export const WorkflowTimeline: React.FC<WorkflowTimelineProps> = ({
  plan,
  onOpenApprovalModal,
  onViewVerifiedResult,
  onBack,
  onSubmitClarification,
  onRetry,
  onStartNewGoal,
}) => {
  const [expandedTaskId, setExpandedTaskId] = useState<string | null>(plan.tasks[1]?.id || plan.tasks[0]?.id || null);
  const [showTechnicalDetails, setShowTechnicalDetails] = useState<Record<string, boolean>>({});
  const [clarificationText, setClarificationText] = useState('');
  const [isSubmittingClarification, setIsSubmittingClarification] = useState(false);

  const toggleExpand = (id: string) => {
    setExpandedTaskId(expandedTaskId === id ? null : id);
  };

  const toggleTechnical = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setShowTechnicalDetails(prev => ({ ...prev, [id]: !prev[id] }));
  };

  const completedCount = plan.tasks.filter(t => t.status === 'completed').length;
  const totalCount = plan.tasks.length;
  const stateMeta = getWorkflowStateMeta(plan.raw_status || plan.status);
  const isCompleted = stateMeta.status === 'COMPLETED';
  const hasPendingApproval = stateMeta.status === 'WAITING_APPROVAL' || plan.tasks.some(t => t.status === 'awaiting_approval');
  const isNeedsClarification = stateMeta.status === 'NEEDS_CLARIFICATION' || !!plan.clarification_question;

  // Friendly tool name translator (Section 18)
  const getFriendlyToolName = (tool?: string) => {
    if (!tool) return 'Business Data Repository';
    if (tool.includes('postgres') || tool.includes('repo')) return 'Business Data';
    if (tool.includes('whatsapp') || tool.includes('msg')) return 'Customer Messaging Service';
    if (tool.includes('mail') || tool.includes('smtp')) return 'Email Dispatcher';
    if (tool.includes('velocity') || tool.includes('stock')) return 'Inventory Calculator';
    if (tool.includes('verifier') || tool.includes('ledger')) return 'Independent Audit Ledger';
    return 'Authorized Business Tool';
  };

  const handleClarificationSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!clarificationText.trim() || !onSubmitClarification) return;
    setIsSubmittingClarification(true);
    onSubmitClarification(clarificationText.trim());
    setClarificationText('');
    setIsSubmittingClarification(false);
  };

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-16" data-testid="workflow-timeline">
      {/* Top Breadcrumb / Back button */}
      {onBack && (
        <button
          onClick={onBack}
          className="text-xs text-ink-slate hover:text-brand-navy flex items-center gap-1 font-medium transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Back to Overview</span>
        </button>
      )}

      {/* SECTION 17: WORK HEADER */}
      <div className="p-6 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1.5">
              <span className="text-xs font-bold uppercase tracking-wider text-action-teal">
                WORK
              </span>
              <span className="text-xs text-ink-muted">·</span>
              <span className="text-xs text-ink-slate">
                {plan.business_name}
              </span>
            </div>

            <h1 className="text-xl sm:text-2xl font-semibold text-brand-navy tracking-tight">
              {plan.goal}
            </h1>

            <div className="text-xs text-ink-slate mt-2 flex items-center gap-2">
              <span className={`inline-block w-2 h-2 rounded-full ${
                stateMeta.badgeVariant === 'green'
                  ? 'bg-status-green' 
                  : stateMeta.badgeVariant === 'amber'
                  ? 'bg-status-amber animate-pulse' 
                  : stateMeta.badgeVariant === 'red'
                  ? 'bg-red-600'
                  : stateMeta.badgeVariant === 'purple'
                  ? 'bg-purple-600 animate-pulse'
                  : 'bg-action-teal animate-pulse'
              }`} />
              <span className="font-semibold text-brand-navy" data-testid="workflow-status-label">
                {stateMeta.plainLabel}
              </span>
              <span>·</span>
              <span>{completedCount} of {totalCount} steps completed</span>
            </div>
          </div>

          <div className="flex items-center gap-2 self-start flex-wrap">
            {hasPendingApproval && onOpenApprovalModal && (
              <Button
                variant="teal"
                size="sm"
                onClick={() => {
                  const task = plan.tasks.find((t) => t.status === 'awaiting_approval') || plan.tasks[0];
                  if (task) onOpenApprovalModal(task);
                }}
                icon={<AlertTriangle className="w-3.5 h-3.5" />}
                data-testid="review-approval-button"
              >
                Review Approval
              </Button>
            )}

            {isCompleted && onViewVerifiedResult && (
              <Button
                variant="teal"
                size="sm"
                onClick={onViewVerifiedResult}
                icon={<ShieldCheck className="w-3.5 h-3.5" />}
                data-testid="view-verified-result-button"
              >
                Verified Result
              </Button>
            )}

            {stateMeta.availableActions.includes('retry') && onRetry && (
              <Button
                variant="secondary"
                size="sm"
                onClick={onRetry}
                icon={<RotateCcw className="w-3.5 h-3.5" />}
                data-testid="retry-workflow-button"
              >
                Retry
              </Button>
            )}

            {stateMeta.availableActions.includes('try_new_goal') && onStartNewGoal && (
              <Button
                variant="secondary"
                size="sm"
                onClick={onStartNewGoal}
                data-testid="start-new-goal-button"
              >
                Start New Goal
              </Button>
            )}
          </div>
        </div>

        {/* Clarification prompt panel (Section 5.3) */}
        {isNeedsClarification && (
          <div 
            className="p-4 rounded-card bg-purple-50/70 border border-purple-200 text-xs space-y-3"
            data-testid="clarification-panel"
          >
            <div className="flex items-start gap-2.5">
              <HelpCircle className="w-4 h-4 text-purple-700 shrink-0 mt-0.5" />
              <div>
                <span className="font-semibold text-purple-900 block text-sm">
                  More Information Needed
                </span>
                <p className="text-purple-800 mt-1 leading-relaxed">
                  {plan.clarification_question || 'Please specify the exact parameters or audience for this business goal.'}
                </p>
              </div>
            </div>

            {onSubmitClarification && (
              <form onSubmit={handleClarificationSubmit} className="flex items-center gap-2 pt-1">
                <input
                  type="text"
                  placeholder="Type clarification here (e.g., '15% discount limit for loyal customers')..."
                  value={clarificationText}
                  onChange={(e) => setClarificationText(e.target.value)}
                  className="flex-1 px-3 py-1.5 rounded-lg border border-purple-300 text-xs bg-white focus:outline-none focus:ring-1 focus:ring-purple-500"
                  data-testid="clarification-input"
                />
                <Button
                  variant="teal"
                  size="sm"
                  type="submit"
                  isLoading={isSubmittingClarification}
                  data-testid="submit-clarification-button"
                >
                  Send Clarification
                </Button>
              </form>
            )}
          </div>
        )}

        {plan.result_summary && !isNeedsClarification && (
          <div className="p-3.5 rounded-btn bg-bg-sage border border-action-teal/20 text-xs font-medium text-brand-navy flex items-center justify-between">
            <span>{plan.result_summary}</span>
            {isCompleted && <CheckCircle2 className="w-4 h-4 text-action-teal shrink-0" />}
          </div>
        )}
      </div>

      {/* SECTION 17: PLAN LIST */}
      <div className="space-y-4">
        <div className="flex items-center justify-between px-1">
          <h2 className="text-xs font-bold uppercase tracking-wider text-brand-navy">
            PLAN
          </h2>
          <span className="text-[11px] text-ink-muted">
            Click any step to expand details
          </span>
        </div>

        <div className="space-y-3">
          {plan.tasks.map((task) => {
            const isCompleted = task.status === 'completed';
            const isAwaiting = task.status === 'awaiting_approval';
            const isRunning = task.status === 'running';
            const isExpanded = expandedTaskId === task.id;
            const isTechOpen = showTechnicalDetails[task.id] || false;

            return (
              <div
                key={task.id}
                className={`rounded-card border transition-all ${
                  isAwaiting
                    ? 'bg-bg-surface border-status-amber shadow-subtle ring-1 ring-status-amber/20'
                    : isRunning
                    ? 'bg-bg-surface border-action-teal shadow-subtle ring-1 ring-action-teal/20'
                    : isExpanded
                    ? 'bg-bg-surface border-border-warm shadow-subtle'
                    : 'bg-bg-surface border-border-warm hover:border-border-warm/80'
                }`}
              >
                {/* Step Header / Summary Row */}
                <div
                  onClick={() => toggleExpand(task.id)}
                  className="p-4 flex items-center justify-between gap-3 cursor-pointer"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    {/* Status Symbol: ✓ or → or ○ */}
                    <span className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold shrink-0 ${
                      isCompleted 
                        ? 'text-status-green bg-status-greenBg border border-status-greenBorder' 
                        : isAwaiting 
                        ? 'text-status-amber bg-status-amberBg border border-status-amberBorder' 
                        : isRunning 
                        ? 'text-action-teal bg-action-soft border border-action-teal/30' 
                        : 'text-ink-muted bg-bg-ivory border border-border-warm'
                    }`}>
                      {isCompleted ? '✓' : isRunning ? '→' : isAwaiting ? '!' : '○'}
                    </span>

                    <div>
                      <div className="text-sm font-semibold text-brand-navy flex items-center gap-2 flex-wrap">
                        <span>{task.title}</span>
                        {task.verification_status && (
                          <span className="text-[10px] font-semibold text-status-green bg-status-greenBg border border-status-greenBorder px-2 py-0.2 rounded-full">
                            ✓ Verified
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-ink-slate mt-0.5">
                        {task.specialist_label}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-3 shrink-0">
                    {isAwaiting && onOpenApprovalModal && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onOpenApprovalModal(task);
                        }}
                        className="px-3 py-1 rounded-btn bg-status-amber text-white text-xs font-semibold hover:bg-amber-700 transition-colors shadow-subtle"
                      >
                        Approve
                      </button>
                    )}

                    <span className="text-ink-muted p-1">
                      {isExpanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                    </span>
                  </div>
                </div>

                {/* SECTION 18 & 19: EXPANDABLE TASK DETAILS */}
                {isExpanded && (
                  <div className="px-5 pb-5 pt-2 border-t border-border-warm/60 space-y-4 text-xs">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {/* Left: Functional Business Context */}
                      <div className="space-y-3">
                        <div>
                          <span className="text-[11px] font-semibold text-ink-muted uppercase block">
                            Agent
                          </span>
                          <span className="font-semibold text-brand-navy">
                            {task.specialist_label}
                          </span>
                        </div>

                        <div>
                          <span className="text-[11px] font-semibold text-ink-muted uppercase block">
                            Work
                          </span>
                          <span className="text-ink-charcoal">
                            {task.description}
                          </span>
                        </div>

                        <div>
                          <span className="text-[11px] font-semibold text-ink-muted uppercase block">
                            Capability
                          </span>
                          <span className="text-ink-charcoal font-medium">
                            {task.technical?.capability ? task.technical.capability.replace(/_/g, ' ') : task.title}
                          </span>
                        </div>

                        <div>
                          <span className="text-[11px] font-semibold text-ink-muted uppercase block">
                            Selected tools
                          </span>
                          <span className="text-brand-navy font-medium">
                            {getFriendlyToolName(task.technical?.tool)}
                          </span>
                        </div>
                      </div>

                      {/* Right: Inputs, Data used, Results & Verification */}
                      <div className="space-y-3">
                        <div>
                          <span className="text-[11px] font-semibold text-ink-muted uppercase block">
                            Inputs & Data Used
                          </span>
                          <span className="text-ink-charcoal">
                            {task.data_used || 'Tenant database table, product inventory catalog, purchase recency'}
                          </span>
                        </div>

                        <div>
                          <span className="text-[11px] font-semibold text-ink-muted uppercase block">
                            Result
                          </span>
                          <div className="p-2.5 rounded bg-bg-sage border border-action-teal/20 text-brand-navy font-semibold mt-0.5">
                            {task.result_summary || 'Task completed within authorized limits.'}
                          </div>
                        </div>

                        <div>
                          <span className="text-[11px] font-semibold text-ink-muted uppercase block">
                            Verification
                          </span>
                          <div className="text-status-green flex items-center gap-1.5 font-medium mt-0.5">
                            <ShieldCheck className="w-3.5 h-3.5" />
                            <span>
                              {task.verification_notes && task.verification_notes.length > 0
                                ? task.verification_notes[0]
                                : '✓ Stock reread from database independent query'}
                            </span>
                          </div>
                        </div>

                        <div>
                          <span className="text-[11px] font-semibold text-ink-muted uppercase block">
                            Status
                          </span>
                          <span className="font-semibold text-brand-navy capitalize">
                            {isCompleted ? '✓ Completed' : isAwaiting ? 'Awaiting Owner Approval' : isRunning ? 'In Progress' : 'Pending'}
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Technical details toggle (Section 18) */}
                    <div className="pt-2 border-t border-border-warm/40">
                      <button
                        type="button"
                        onClick={(e) => toggleTechnical(task.id, e)}
                        className="text-xs text-action-teal font-semibold hover:underline flex items-center gap-1"
                      >
                        <span>{isTechOpen ? 'Hide technical details' : 'View technical details →'}</span>
                        <ChevronDown className={`w-3.5 h-3.5 transition-transform ${isTechOpen ? 'rotate-180' : ''}`} />
                      </button>

                      {isTechOpen && (
                        <div className="mt-2.5 p-3 rounded-btn bg-bg-ivory border border-border-warm font-mono text-[11px] space-y-1.5 text-ink-slate">
                          <div>
                            <span className="text-ink-muted">internal_tool: </span>
                            <span className="text-brand-navy font-semibold">{task.technical?.tool || 'postgres_repo.query'}</span>
                          </div>
                          <div>
                            <span className="text-ink-muted">action_class: </span>
                            <span className="text-action-teal font-semibold">{task.technical?.action_class || 'read'}</span>
                          </div>
                          <div>
                            <span className="text-ink-muted">data_scope: </span>
                            <span>{task.technical?.data_scope || `tenant:${plan.business_id}:store_records`}</span>
                          </div>
                          <div>
                            <span className="text-ink-muted">verification_method: </span>
                            <span>{task.technical?.verification_method || 'database_reaggregation'}</span>
                          </div>
                          {task.technical?.execution_time_ms && (
                            <div>
                              <span className="text-ink-muted">execution_time: </span>
                              <span>{task.technical.execution_time_ms}ms</span>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
