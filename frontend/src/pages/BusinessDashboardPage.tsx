import React from 'react';
import { 
  Store, 
  MapPin, 
  AlertTriangle, 
  Clock, 
  ArrowRight, 
  CheckCircle2, 
  Sparkles, 
  TrendingUp, 
  Boxes, 
  Users,
  ChevronRight
} from 'lucide-react';
import { BusinessProfile, ApprovalItem, WorkflowPlan } from '../types';
import { Button } from '../components/common/Button';

interface BusinessDashboardPageProps {
  business: BusinessProfile;
  approvals: ApprovalItem[];
  runningWorkflows: WorkflowPlan[];
  onOpenApproval: (approval: ApprovalItem) => void;
  onSelectWorkflow: (workflow: WorkflowPlan) => void;
  onSubmitGoal: (goalText: string, businessId: string) => void;
  onQuickAction: (actionText: string) => void;
}

export const BusinessDashboardPage: React.FC<BusinessDashboardPageProps> = ({
  business,
  approvals,
  runningWorkflows,
  onOpenApproval,
  onSelectWorkflow,
  onSubmitGoal,
  onQuickAction,
}) => {
  const businessApprovals = approvals.filter((a) => a.business_id === business.id && a.status === 'pending');
  const businessRunning = runningWorkflows.filter((w) => w.business_id === business.id);

  return (
    <div className="space-y-7 max-w-6xl mx-auto">
      {/* Contextual Header Bar (Section 9) */}
      <div className="p-6 rounded-card bg-bg-surface border border-border-warm flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-subtle">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-semibold text-action-teal uppercase tracking-wider">
              Contextual Operating Dashboard
            </span>
            <span className="text-[11px] font-mono px-2 py-0.2 rounded bg-bg-ivory border border-border-warm text-ink-slate">
              tenant_id: {business.id}
            </span>
          </div>
          <h1 className="text-2xl font-semibold text-brand-navy tracking-tight">
            {business.name}
          </h1>
          <div className="text-xs text-ink-slate flex items-center gap-2 mt-0.5">
            <span className="flex items-center gap-1">
              <MapPin className="w-3.5 h-3.5 text-ink-muted" />
              <span>{business.location}</span>
            </span>
            <span>·</span>
            <span>{business.category}</span>
            <span>·</span>
            <span className="text-action-teal font-medium">{business.statusText}</span>
          </div>
        </div>

        {/* Quick Snapshot Metrics */}
        <div className="flex items-center gap-3">
          <div className="px-3.5 py-2 rounded-btn bg-bg-ivory border border-border-warm text-center">
            <div className="text-xs text-ink-muted">Monthly Revenue</div>
            <div className="text-sm font-bold text-brand-navy mt-0.5">
              ₹{(business.monthlyRevenueInr / 100000).toFixed(2)}L
            </div>
          </div>
          <div className="px-3.5 py-2 rounded-btn bg-bg-ivory border border-border-warm text-center">
            <div className="text-xs text-ink-muted">Stock Health</div>
            <div className="text-sm font-bold text-status-green mt-0.5">
              {business.inventoryHealthPct}%
            </div>
          </div>
        </div>
      </div>


      {/* Quick Actions (Section 9) */}
      <section aria-labelledby="quick-actions-heading" className="space-y-2">
        <h2 id="quick-actions-heading" className="text-xs font-semibold uppercase tracking-wider text-brand-navy">
          Quick Operational Actions
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <button
            onClick={() => onQuickAction(`Check low-stock products and prepare supplier order for ${business.name}`)}
            className="p-3.5 rounded-card bg-bg-surface border border-border-warm hover:border-action-teal/40 transition-all text-left flex items-start justify-between group shadow-subtle"
          >
            <div>
              <div className="text-xs font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                Replenish Low Stock
              </div>
              <div className="text-[11px] text-ink-slate mt-0.5">
                Check depleted SKUs and draft supplier PO
              </div>
            </div>
            <Boxes className="w-4 h-4 text-ink-muted group-hover:text-action-teal shrink-0 mt-0.5" />
          </button>

          <button
            onClick={() => onQuickAction(`Win back inactive customers for ${business.name} with seasonal offer`)}
            className="p-3.5 rounded-card bg-bg-surface border border-border-warm hover:border-action-teal/40 transition-all text-left flex items-start justify-between group shadow-subtle"
          >
            <div>
              <div className="text-xs font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                Win Back Inactive Patrons
              </div>
              <div className="text-[11px] text-ink-slate mt-0.5">
                Detect customers inactive over 60 days and draft email
              </div>

            </div>
            <Users className="w-4 h-4 text-ink-muted group-hover:text-action-teal shrink-0 mt-0.5" />
          </button>

          <button
            onClick={() => onQuickAction(`Analyze monthly net profit and operating margins for ${business.name}`)}
            className="p-3.5 rounded-card bg-bg-surface border border-border-warm hover:border-action-teal/40 transition-all text-left flex items-start justify-between group shadow-subtle"
          >
            <div>
              <div className="text-xs font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                Analyze Profit & Margin
              </div>
              <div className="text-[11px] text-ink-slate mt-0.5">
                Calculate COGS and net margin trends
              </div>
            </div>
            <TrendingUp className="w-4 h-4 text-ink-muted group-hover:text-action-teal shrink-0 mt-0.5" />
          </button>
        </div>
      </section>

      {/* Grid: Needs Your Decision & Working Now */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-start">
        {/* Needs Your Decision */}
        <section aria-labelledby="decision-heading" className="space-y-3">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-status-amber" />
            <h2 id="decision-heading" className="text-xs font-semibold uppercase tracking-wider text-brand-navy">
              Needs Your Decision ({businessApprovals.length})
            </h2>
          </div>

          {businessApprovals.length > 0 ? (
            <div className="space-y-3">
              {businessApprovals.map((app) => (
                <div
                  key={app.id}
                  className="p-4 rounded-card bg-bg-surface border border-status-amber/40 shadow-subtle space-y-3"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-semibold text-brand-navy">{app.title}</h3>
                      <p className="text-xs text-ink-slate mt-0.5 leading-relaxed">{app.description}</p>
                    </div>
                    <span className="text-[11px] text-status-amber font-mono font-medium shrink-0">
                      {app.expires_in}
                    </span>
                  </div>

                  <div className="pt-2 border-t border-border-warm/60 flex items-center justify-between text-xs">
                    <span className="font-semibold text-brand-navy">
                      {app.amount_inr ? `₹${app.amount_inr.toLocaleString('en-IN')}` : `${app.customer_count} customers`}
                    </span>
                    <Button
                      variant="teal"
                      size="sm"
                      onClick={() => onOpenApproval(app)}
                    >
                      Review
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-6 rounded-card bg-bg-surface border border-border-warm text-center text-xs text-ink-slate">
              <CheckCircle2 className="w-6 h-6 text-status-green mx-auto mb-1.5" />
              <span>No pending authorization decisions for {business.name}.</span>
            </div>
          )}
        </section>

        {/* Working Now */}
        <section aria-labelledby="working-heading" className="space-y-3">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-action-teal animate-pulse" />
            <h2 id="working-heading" className="text-xs font-semibold uppercase tracking-wider text-brand-navy">
              Working Now ({businessRunning.length})
            </h2>
          </div>

          {businessRunning.length > 0 ? (
            <div className="space-y-3">
              {businessRunning.map((wf) => (
                <div
                  key={wf.id}
                  onClick={() => onSelectWorkflow(wf)}
                  className="p-4 rounded-card bg-bg-surface border border-border-warm hover:border-action-teal/40 transition-all cursor-pointer space-y-2 group shadow-subtle"
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                      {wf.goal}
                    </span>
                    <span className="text-[11px] text-ink-muted flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      <span>{wf.started_at}</span>
                    </span>
                  </div>
                  <div className="text-xs text-ink-slate">
                    Step: <strong className="text-brand-navy">{wf.last_activity}</strong>
                  </div>
                  <div className="pt-2 border-t border-border-warm/60 flex items-center justify-between text-[11px] text-ink-muted">
                    <span>{wf.affected_items_count} {wf.affected_items_label}</span>
                    <span className="text-action-teal font-medium flex items-center gap-0.5">
                      <span>Inspect</span>
                      <ChevronRight className="w-3.5 h-3.5" />
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-6 rounded-card bg-bg-surface border border-border-warm text-center text-xs text-ink-slate">
              <Clock className="w-6 h-6 text-ink-muted mx-auto mb-1.5" />
              <span>No autonomous workflows currently active.</span>
            </div>
          )}
        </section>
      </div>
    </div>
  );
};
