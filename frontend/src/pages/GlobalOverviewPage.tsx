import React from 'react';
import { 
  Store, 
  AlertTriangle, 
  ArrowRight, 
  ChevronRight, 
  TrendingUp, 
  CheckCircle2, 
  Clock, 
  Check, 
  ShieldCheck 
} from 'lucide-react';
import { BusinessProfile, ApprovalItem, WorkflowPlan, LanguageMode } from '../types';
import { MULTILINGUAL_STRINGS } from '../data/mockData';

interface GlobalOverviewPageProps {
  businesses: BusinessProfile[];
  pendingApprovals: ApprovalItem[];
  runningWorkflows: WorkflowPlan[];
  importantAlerts: { id: string; text: string; business: string }[];
  onSelectBusiness: (business: BusinessProfile) => void;
  onOpenApproval: (approval: ApprovalItem) => void;
  onSelectWorkflow: (workflow: WorkflowPlan) => void;
  onSubmitGoal: (goalText: string, businessId: string) => void;
  onNavigateToBusinesses: () => void;
  onNavigateToInventory?: () => void;
  onNavigateToFinance?: () => void;
  onNavigateToMarketing?: () => void;
  language?: LanguageMode;
}

export const GlobalOverviewPage: React.FC<GlobalOverviewPageProps> = ({
  businesses,
  pendingApprovals,
  runningWorkflows,
  onSelectBusiness,
  onOpenApproval,
  onSelectWorkflow,
  onNavigateToBusinesses,
  onNavigateToInventory,
  onNavigateToFinance,
  onNavigateToMarketing,
  language = 'en',
}) => {
  const strings = MULTILINGUAL_STRINGS[language] || MULTILINGUAL_STRINGS.en;

  // Section 7 Items for "Important"
  const importantItems = [
    {
      id: 'imp-1',
      title: strings.important_low_stock,
      subtitle: strings.important_low_stock_sub,
      badge: 'Inventory',
      badgeColor: 'text-status-amber bg-status-amberBg border-status-amberBorder',
      actionText: 'Review low stock',
      onClick: onNavigateToInventory,
    },
    {
      id: 'imp-2',
      title: strings.important_pending_payments,
      subtitle: '₹56,500 total pending across 2 wholesale accounts past due.',
      badge: 'Finance',
      badgeColor: 'text-brand-navy bg-bg-ivory border-border-warm',
      actionText: 'Inspect receivables',
      onClick: onNavigateToFinance,
    },
    {
      id: 'imp-3',
      title: strings.important_campaign_approval,
      subtitle: 'Rice & Provisions Autumn Restock broadcast ready for 142 customers.',
      badge: 'Approval Required',
      badgeColor: 'text-action-teal bg-bg-sage border-action-teal/20',
      actionText: 'Review campaign',
      onClick: () => {
        if (pendingApprovals.length > 0) {
          onOpenApproval(pendingApprovals[0]);
        } else if (onNavigateToMarketing) {
          onNavigateToMarketing();
        }
      },
    },
  ];

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-12">
      {/* HEADER: Overview · A simple business-wide summary */}
      <div className="border-b border-border-warm pb-4">
        <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
          Overview
        </h1>
        <p className="text-xs sm:text-sm text-ink-slate mt-1">
          A simple business-wide summary.
        </p>
      </div>

      {/* SECTION 1: Your Businesses */}
      <section aria-labelledby="your-businesses-title" className="space-y-3.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <h2 id="your-businesses-title" className="text-xs font-semibold uppercase tracking-wider text-ink-slate">
              Your Businesses
            </h2>
          </div>
          <button
            onClick={onNavigateToBusinesses}
            className="text-xs text-action-teal font-medium hover:underline flex items-center gap-1"
          >
            <span>Manage all</span>
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {businesses.slice(0, 3).map((biz) => (
            <div
              key={biz.id}
              onClick={() => onSelectBusiness(biz)}
              className="p-5 rounded-card bg-bg-surface border border-border-warm hover:border-action-teal/40 hover:shadow-subtle transition-all cursor-pointer flex flex-col justify-between group"
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <div className="text-[11px] font-medium text-ink-muted flex items-center gap-1.5">
                    <span>{biz.category}</span>
                    <span>·</span>
                    <span>{biz.location}</span>
                  </div>
                  <div className="flex items-center gap-1.5 text-[11px] font-medium text-status-green">
                    <span className="w-2 h-2 rounded-full bg-status-green" />
                    <span>Connected</span>
                  </div>
                </div>

                <h3 className="text-base font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                  {biz.name}
                </h3>
              </div>

              <div className="pt-4 mt-4 border-t border-border-warm/60 flex items-center justify-between text-xs">
                <span className="text-ink-slate text-[11px]">
                  ₹{(biz.monthlyRevenueInr / 100000).toFixed(1)}L monthly run-rate
                </span>
                <span className="text-action-teal font-semibold group-hover:translate-x-0.5 transition-transform flex items-center gap-1">
                  <span>Open</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* SECTION 2: Important */}
      <section aria-labelledby="important-title" className="space-y-3.5">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-status-amber" />
          <h2 id="important-title" className="text-xs font-semibold uppercase tracking-wider text-brand-navy">
            Important
          </h2>
        </div>

        <div className="space-y-3">
          {importantItems.map((item) => (
            <div
              key={item.id}
              onClick={item.onClick}
              className="p-4 rounded-card bg-bg-surface border border-border-warm hover:border-border-warm/80 hover:shadow-subtle transition-all cursor-pointer flex flex-col sm:flex-row sm:items-center justify-between gap-3 group"
            >
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-full bg-bg-ivory border border-border-warm flex items-center justify-center shrink-0 mt-0.5">
                  <AlertTriangle className="w-4 h-4 text-status-amber" />
                </div>
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className="text-sm font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                      {item.title}
                    </h3>
                    <span className={`text-[10px] font-semibold px-2 py-0.2 rounded-full border ${item.badgeColor}`}>
                      {item.badge}
                    </span>
                  </div>
                  <p className="text-xs text-ink-slate mt-0.5">
                    {item.subtitle}
                  </p>
                </div>
              </div>

              <div className="sm:self-center shrink-0">
                <span className="inline-flex items-center gap-1 text-xs font-semibold text-action-teal group-hover:translate-x-0.5 transition-transform">
                  <span>{item.actionText}</span>
                  <ArrowRight className="w-3 h-3" />
                </span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* SECTION 3: Today */}
      <section aria-labelledby="today-title" className="space-y-3.5">
        <h2 id="today-title" className="text-xs font-semibold uppercase tracking-wider text-ink-slate">
          Today
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle">
            <div className="text-xs text-ink-slate font-medium">Sales</div>
            <div className="text-3xl font-bold text-brand-navy mt-1.5">
              ₹48,240
            </div>
            <div className="text-[11px] text-status-green flex items-center gap-1 mt-1 font-medium">
              <TrendingUp className="w-3 h-3" />
              <span>+8.4% compared to this time yesterday</span>
            </div>
          </div>

          <div className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle">
            <div className="text-xs text-ink-slate font-medium">Customers</div>
            <div className="text-3xl font-bold text-brand-navy mt-1.5">
              24
            </div>
            <div className="text-[11px] text-ink-muted mt-1">
              Active store purchases recorded today
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 4: Sales Trend */}
      <section aria-labelledby="sales-trend-title" className="p-6 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-border-warm">
          <div>
            <h2 id="sales-trend-title" className="text-sm font-semibold text-brand-navy">
              Sales Trend
            </h2>
            <p className="text-xs text-ink-muted mt-0.5">
              Daily sales over the last 14 days across connected locations (INR)
            </p>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="flex items-center gap-1.5 text-brand-navy font-medium">
              <span className="w-2.5 h-2.5 rounded-full bg-brand-navy" />
              Sri Lakshmi Stores
            </span>
          </div>
        </div>

        {/* Clean, restrained SVG Sales Graph */}
        <div className="h-44 w-full pt-2">
          <svg viewBox="0 0 600 160" className="w-full h-full overflow-visible">
            {/* Horizontal Grid lines */}
            <line x1="30" y1="20" x2="580" y2="20" stroke="#EEF0EB" strokeWidth="1" />
            <line x1="30" y1="65" x2="580" y2="65" stroke="#EEF0EB" strokeWidth="1" />
            <line x1="30" y1="110" x2="580" y2="110" stroke="#EEF0EB" strokeWidth="1" />
            <line x1="30" y1="140" x2="580" y2="140" stroke="#E3E5E0" strokeWidth="1" />

            {/* Y-axis Labels */}
            <text x="25" y="24" textAnchor="end" className="text-[9px] fill-ink-slate font-sans">₹60K</text>
            <text x="25" y="69" textAnchor="end" className="text-[9px] fill-ink-slate font-sans">₹40K</text>
            <text x="25" y="114" textAnchor="end" className="text-[9px] fill-ink-slate font-sans">₹20K</text>
            <text x="25" y="144" textAnchor="end" className="text-[9px] fill-ink-slate font-sans">₹0</text>

            {/* Area Fill */}
            <path
              d="M 50 110 L 90 95 L 130 102 L 170 78 L 210 82 L 250 64 L 290 70 L 330 52 L 370 58 L 410 44 L 450 49 L 490 38 L 530 42 L 565 32 L 565 140 L 50 140 Z"
              fill="#E8F1EE"
              opacity="0.6"
            />

            {/* Trend Line */}
            <path
              d="M 50 110 L 90 95 L 130 102 L 170 78 L 210 82 L 250 64 L 290 70 L 330 52 L 370 58 L 410 44 L 450 49 L 490 38 L 530 42 L 565 32"
              fill="none"
              stroke="#123B3A"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />

            {/* Final Point */}
            <circle cx="565" cy="32" r="4.5" fill="#087F73" stroke="#FFFFFF" strokeWidth="1.5" />

            {/* X-axis date points */}
            {[
              { x: 50, label: '19 Sep' },
              { x: 130, label: '21 Sep' },
              { x: 210, label: '23 Sep' },
              { x: 290, label: '25 Sep' },
              { x: 370, label: '27 Sep' },
              { x: 450, label: '29 Sep' },
              { x: 530, label: '01 Oct' },
              { x: 565, label: 'Today' }
            ].map((pt, i) => (
              <text key={i} x={pt.x} y="154" textAnchor="middle" className="text-[10px] fill-ink-slate font-sans">
                {pt.label}
              </text>
            ))}
          </svg>
        </div>
      </section>

      {/* Optional: Recent verified activity preview */}
      <section aria-labelledby="activity-preview-title" className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 id="activity-preview-title" className="text-xs font-semibold uppercase tracking-wider text-ink-slate">
            Recent Verified Actions
          </h2>
          <div className="text-[11px] text-ink-muted flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5 text-status-green" />
            <span>Independent verification enabled</span>
          </div>
        </div>

        <div className="p-4 rounded-card bg-bg-surface border border-border-warm space-y-3 shadow-subtle text-xs">
          <div className="flex items-start justify-between gap-3 pb-2.5 border-b border-border-warm/60">
            <div>
              <span className="font-semibold text-brand-navy">BizCrew checked inventory for 124 products.</span>
              <p className="text-ink-slate mt-0.5">Physical counts reconciled with store database read.</p>
            </div>
            <span className="text-[11px] text-status-green font-medium shrink-0">✓ Verified</span>
          </div>
          <div className="flex items-start justify-between gap-3">
            <div>
              <span className="font-semibold text-brand-navy">Owner approved autumn customer win-back campaign.</span>
              <p className="text-ink-slate mt-0.5">128 messages dispatched with cryptographic idempotency key.</p>
            </div>
            <span className="text-[11px] text-status-green font-medium shrink-0">✓ Verified</span>
          </div>
        </div>
      </section>
    </div>
  );
};
