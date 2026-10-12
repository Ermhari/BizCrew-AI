import React, { useState } from 'react';
import { 
  AlertTriangle, 
  ShieldCheck, 
  X, 
  Lock, 
  ArrowRight,
  Store,
  Coins,
  Package
} from 'lucide-react';
import { ApprovalItem } from '../../types';
import { Button } from '../common/Button';

interface ApprovalModalProps {
  approval: ApprovalItem | null;
  isOpen: boolean;
  onClose: () => void;
  onApprove: (id: string) => void;
  onReject: (id: string) => void;
}

export const ApprovalModal: React.FC<ApprovalModalProps> = ({
  approval,
  isOpen,
  onClose,
  onApprove,
  onReject,
}) => {
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!isOpen || !approval) return null;

  const handleApprove = () => {
    setIsSubmitting(true);
    setTimeout(() => {
      onApprove(approval.id);
      setIsSubmitting(false);
      onClose();
    }, 700);
  };

  const handleReject = () => {
    onReject(approval.id);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 bg-brand-navy/35 backdrop-blur-xs flex items-center justify-center p-4">
      <div 
        className="w-full max-w-xl bg-bg-surface rounded-dialog border border-border-warm shadow-dialog overflow-hidden animate-in fade-in zoom-in-95 duration-150"
        role="dialog"
        aria-modal="true"
        aria-labelledby="approval-title"
      >
        {/* Header */}
        <div className="p-6 bg-bg-ivory border-b border-border-warm flex items-start justify-between">
          <div>
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-status-amberBg text-status-amber border border-status-amberBorder text-xs font-semibold mb-2">
              <AlertTriangle className="w-3.5 h-3.5" />
              <span>Authorization Required</span>
            </div>
            <h2 id="approval-title" className="text-xl font-semibold text-brand-navy">
              {approval.title}
            </h2>
            <div className="text-xs text-ink-slate flex items-center gap-1.5 mt-0.5">
              <Store className="w-3.5 h-3.5 text-ink-muted" />
              <span className="font-semibold text-brand-navy">{approval.business_name}</span>
              <span>·</span>
              <span>Expires {approval.expires_in}</span>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-1 rounded-btn text-ink-slate hover:text-ink-charcoal hover:bg-bg-surface transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content Body */}
        <div className="p-6 space-y-4">
          <p className="text-sm text-ink-charcoal leading-relaxed">
            {approval.description}
          </p>

          {/* Scope & Impact Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            {approval.supplier_name && (
              <div className="p-3 rounded-lg bg-bg-ivory border border-border-warm text-xs">
                <span className="text-ink-slate block text-[11px]">Supplier</span>
                <span className="font-semibold text-brand-navy mt-0.5 block truncate">
                  {approval.supplier_name}
                </span>
              </div>
            )}

            {approval.amount_inr !== undefined && (
              <div className="p-3 rounded-lg bg-bg-ivory border border-border-warm text-xs">
                <span className="text-ink-slate block text-[11px]">Order Value</span>
                <span className="font-bold text-brand-navy text-sm mt-0.5 block">
                  ₹{approval.amount_inr.toLocaleString('en-IN')}
                </span>
              </div>
            )}

            {approval.products_count !== undefined && (
              <div className="p-3 rounded-lg bg-bg-ivory border border-border-warm text-xs">
                <span className="text-ink-slate block text-[11px]">Affected SKUs</span>
                <span className="font-semibold text-brand-navy mt-0.5 block">
                  {approval.products_count} products
                </span>
              </div>
            )}

            {approval.customer_count !== undefined && (
              <div className="p-3 rounded-lg bg-bg-ivory border border-border-warm text-xs">
                <span className="text-ink-slate block text-[11px]">Recipients</span>
                <span className="font-semibold text-brand-navy mt-0.5 block">
                  {approval.customer_count} customers
                </span>
              </div>
            )}
          </div>

          {/* Content Preview */}
          {(approval.content_preview || approval.content_details?.exact_hashed_content) && (
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-[11px] font-semibold text-ink-slate uppercase tracking-wider">
                  Exact Order / Message Content
                </span>
                {approval.channel && (
                  <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-bg-ivory border border-border-warm text-brand-navy">
                    Channel: {approval.channel}
                  </span>
                )}
              </div>
              <div 
                data-testid="approval-content-preview"
                className="p-3.5 rounded-lg bg-bg-ivory border border-border-warm font-sans text-xs text-ink-charcoal leading-relaxed whitespace-pre-line"
              >
                {approval.content_preview || approval.content_details?.exact_hashed_content}
              </div>
            </div>
          )}

          {/* Cryptographic Content Hash Display */}
          {(approval.content_hash || approval.recipient_hash) && (
            <div className="p-3 rounded-lg bg-bg-ivory border border-border-warm text-xs flex flex-col gap-1">
              <span className="text-[11px] font-semibold text-ink-slate uppercase tracking-wider">
                Cryptographic Content Hash
              </span>
              <code 
                data-testid="approval-content-hash"
                className="font-mono text-[11px] text-action-teal break-all bg-white px-2 py-1 rounded border border-border-warm/60"
              >
                {approval.content_hash || approval.recipient_hash}
              </code>
            </div>
          )}

          {/* Trust Statement & Nonce Binding */}
          <div className="p-3 rounded-lg bg-bg-sage border border-action-teal/20 text-xs text-brand-navy flex items-start gap-2">
            <Lock className="w-4 h-4 text-action-teal shrink-0 mt-0.5" />
            <div className="leading-snug">
              <strong>Single-Use Authorization Nonce:</strong> This authorization binds deterministically to this exact transaction. Any change in products, recipient audience, or pricing immediately invalidates the token.
            </div>
          </div>
        </div>

        {/* Footer Actions (Section 20) */}
        <div className="p-4 sm:px-6 bg-bg-ivory border-t border-border-warm flex items-center justify-between">
          <Button
            variant="outline"
            size="md"
            onClick={handleReject}
            disabled={isSubmitting}
            data-testid="approval-deny-button"
          >
            Decline
          </Button>

          <div className="flex items-center gap-2.5">
            <Button
              variant="secondary"
              size="md"
              onClick={onClose}
              disabled={isSubmitting}
            >
              Review order
            </Button>

            <Button
              variant="teal"
              size="md"
              onClick={handleApprove}
              isLoading={isSubmitting}
              icon={<ArrowRight className="w-4 h-4" />}
              iconPosition="right"
              data-testid="approval-confirm-button"
            >
              Approve
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};
