import React from 'react';
import { 
  AlertTriangle, 
  CheckCircle2, 
  Clock, 
  Lock, 
  ArrowRight, 
  Store, 
  Package, 
  Mail,
  ShieldCheck
} from 'lucide-react';
import { ApprovalItem } from '../types';
import { Button } from '../components/common/Button';

interface ApprovalsListPageProps {
  approvals: ApprovalItem[];
  onOpenApproval: (approval: ApprovalItem) => void;
  onApproveDirect: (id: string) => void;
  onRejectDirect: (id: string) => void;
}

export const ApprovalsListPage: React.FC<ApprovalsListPageProps> = ({
  approvals,
  onOpenApproval,
  onRejectDirect,
}) => {
  const pending = approvals.filter((a) => a.status === 'pending');

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Header */}
      <div className="pb-4 border-b border-border-warm">
        <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-status-amberBg text-status-amber border border-status-amberBorder text-xs font-semibold mb-2">
          <Lock className="w-3 h-3" />
          <span>Deterministic Safety Gate</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
          Approvals
        </h1>
        <p className="text-xs sm:text-sm text-ink-slate mt-0.5">
          "What does BizCrew need me to decide?" You are authorizing specific business actions — never granting open permission to AI.
        </p>
      </div>

      {/* Pending Authorizations List */}
      <section className="space-y-4">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-brand-navy flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-status-amber" />
          <span>Pending Authorizations ({pending.length})</span>
        </h2>

        {pending.length > 0 ? (
          <div className="space-y-4">
            {pending.map((app) => (
              <div
                key={app.id}
                className="p-6 rounded-card bg-bg-surface border border-status-amber/40 shadow-subtle space-y-4"
              >
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2 mb-1.5">
                      <span className="text-xs font-semibold text-brand-navy flex items-center gap-1">
                        <Store className="w-3.5 h-3.5 text-action-teal" />
                        <span>{app.business_name}</span>
                      </span>
                      <span className="px-2 py-0.2 rounded text-[11px] font-mono uppercase bg-bg-ivory border border-border-warm text-ink-slate">
                        Class: {app.action_type}
                      </span>
                    </div>

                    <h3 className="text-base font-semibold text-brand-navy">
                      {app.title}
                    </h3>
                    <p className="text-xs text-ink-slate mt-1 leading-relaxed">
                      {app.description}
                    </p>
                  </div>

                  <div className="text-left sm:text-right shrink-0">
                    <span className="text-[11px] text-ink-muted block">Expires</span>
                    <span className="text-xs font-semibold text-status-amber flex items-center gap-1 sm:justify-end mt-0.5">
                      <Clock className="w-3.5 h-3.5" />
                      <span>{app.expires_in}</span>
                    </span>
                  </div>
                </div>

                {/* Scope Information */}
                <div className="p-3 rounded-lg bg-bg-ivory border border-border-warm grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                  {app.supplier_name && (
                    <div>
                      <span className="text-ink-muted block text-[11px]">Recipient / Vendor:</span>
                      <span className="font-semibold text-brand-navy">{app.supplier_name}</span>
                    </div>
                  )}
                  {app.amount_inr && (
                    <div>
                      <span className="text-ink-muted block text-[11px]">Total Financial Commitment:</span>
                      <span className="font-bold text-brand-navy">₹{app.amount_inr.toLocaleString('en-IN')}</span>
                    </div>
                  )}
                  {app.products_count && (
                    <div>
                      <span className="text-ink-muted block text-[11px]">Products:</span>
                      <span className="font-semibold text-brand-navy">{app.products_count} verified SKUs</span>
                    </div>
                  )}
                  {app.customer_count && (
                    <div>
                      <span className="text-ink-muted block text-[11px]">Audience Scope:</span>
                      <span className="font-semibold text-brand-navy">{app.customer_count} verified customers</span>
                    </div>
                  )}
                </div>

                {/* Card Action Buttons */}
                <div className="pt-2 border-t border-border-warm/60 flex items-center justify-between">
                  <span className="text-[11px] font-mono text-ink-muted">
                    Nonce: {app.recipient_hash.slice(0, 16)}...
                  </span>

                  <div className="flex items-center gap-2.5">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => onRejectDirect(app.id)}
                    >
                      Reject
                    </Button>
                    <Button
                      variant="teal"
                      size="sm"
                      onClick={() => onOpenApproval(app)}
                      icon={<ArrowRight className="w-3.5 h-3.5" />}
                      iconPosition="right"
                    >
                      Review & Authorize
                    </Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="p-8 rounded-card bg-bg-surface border border-border-warm text-center space-y-2">
            <CheckCircle2 className="w-8 h-8 text-status-green mx-auto" />
            <h3 className="text-sm font-semibold text-brand-navy">
              All decisions up to date
            </h3>
            <p className="text-xs text-ink-muted">
              No pending authorization gates across any of your businesses.
            </p>
          </div>
        )}
      </section>
    </div>
  );
};
