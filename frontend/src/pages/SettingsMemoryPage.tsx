import React, { useState } from 'react';
import { 
  Settings, 
  ShieldCheck, 
  Lock, 
  CheckCircle2, 
  Save, 
  Store, 
  Sliders 
} from 'lucide-react';
import { Button } from '../components/common/Button';

export const SettingsMemoryPage: React.FC = () => {
  const [maxDiscount, setMaxDiscount] = useState('10%');
  const [preferredSupplier, setPreferredSupplier] = useState('ABC Textiles Ltd. (Supplier ID: SUP-TEXT-01)');
  const [quietHours, setQuietHours] = useState('09:00 AM – 08:00 PM IST · Max 1 promotional message/week');
  const [isSaved, setIsSaved] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaved(true);
    setTimeout(() => setIsSaved(false), 3000);
  };

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Header */}
      <div className="pb-4 border-b border-border-warm">
        <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
          Settings & Business Memory
        </h1>
        <p className="text-xs sm:text-sm text-ink-slate mt-0.5">
          Configure business operating boundaries and inspect non-negotiable safety policies.
        </p>
      </div>

      {/* Business Memory (Section 29: Presented in understandable language) */}
      <section className="space-y-4">
        <div>
          <h2 className="text-base font-semibold text-brand-navy">
            Business Rules (Business Memory)
          </h2>
          <p className="text-xs text-ink-slate mt-0.5">
            BizCrew uses these persistent business rules when planning work. Any changes require owner confirmation.
          </p>
        </div>

        <form onSubmit={handleSave} className="bg-bg-surface rounded-card border border-border-warm p-6 space-y-4 shadow-subtle">
          <div>
            <label className="block text-xs font-semibold text-brand-navy mb-1">
              Maximum Promotional Discount Limit
            </label>
            <p className="text-[11px] text-ink-muted mb-2">
              BizCrew will never draft or offer discounts exceeding this threshold without owner confirmation.
            </p>
            <input
              type="text"
              value={maxDiscount}
              onChange={(e) => setMaxDiscount(e.target.value)}
              className="w-full sm:w-64 h-9 px-3 text-xs bg-bg-ivory border border-border-warm rounded-btn focus:outline-none focus:border-action-teal font-medium text-ink-charcoal"
            />
          </div>

          <div className="pt-3 border-t border-border-warm/60">
            <label className="block text-xs font-semibold text-brand-navy mb-1">
              Preferred Primary Supplier
            </label>
            <p className="text-[11px] text-ink-muted mb-2">
              Default supplier used for essential replenishment purchase orders.
            </p>
            <input
              type="text"
              value={preferredSupplier}
              onChange={(e) => setPreferredSupplier(e.target.value)}
              className="w-full sm:w-96 h-9 px-3 text-xs bg-bg-ivory border border-border-warm rounded-btn focus:outline-none focus:border-action-teal font-medium text-ink-charcoal"
            />
          </div>

          <div className="pt-3 border-t border-border-warm/60">
            <label className="block text-xs font-semibold text-brand-navy mb-1">
              Customer Outreach Policy & Operating Hours
            </label>
            <p className="text-[11px] text-ink-muted mb-2">
              Messages are never dispatched outside business operating hours or more than once per week.
            </p>
            <input
              type="text"
              value={quietHours}
              onChange={(e) => setQuietHours(e.target.value)}
              className="w-full sm:w-96 h-9 px-3 text-xs bg-bg-ivory border border-border-warm rounded-btn focus:outline-none focus:border-action-teal font-medium text-ink-charcoal"
            />
          </div>

          <div className="pt-3 border-t border-border-warm flex items-center justify-between">
            <span className="text-[11px] text-ink-muted">
              Owner authorization token generated upon saving.
            </span>
            <Button
              type="submit"
              variant="teal"
              size="sm"
              icon={isSaved ? <CheckCircle2 className="w-4 h-4" /> : <Save className="w-4 h-4" />}
            >
              {isSaved ? 'Rules Confirmed & Saved' : 'Confirm & Save Rules'}
            </Button>
          </div>
        </form>
      </section>

      {/* Locked Autonomy Policy */}
      <section className="space-y-4">
        <div>
          <div className="flex items-center gap-2">
            <Lock className="w-4 h-4 text-action-teal" />
            <h2 className="text-base font-semibold text-brand-navy">
              System Autonomy Policy (Locked)
            </h2>
          </div>
          <p className="text-xs text-ink-slate mt-0.5">
            Non-negotiable architectural safety rule: The LLM reasoning engine is strictly prohibited from approving actions or bypassing permission gates.
          </p>
        </div>

        <div className="bg-bg-surface rounded-card border border-border-warm divide-y divide-border-warm overflow-hidden shadow-subtle text-xs">
          <div className="p-4 flex items-center justify-between">
            <div>
              <span className="font-semibold text-brand-navy">Read & Analysis Actions (READ)</span>
              <p className="text-ink-slate text-[11px] mt-0.5">
                Querying stock counts, computing profit metrics, reading sales velocity.
              </p>
            </div>
            <span className="px-2.5 py-0.5 rounded-full bg-status-greenBg text-status-green border border-status-greenBorder font-medium">
              Automatic
            </span>
          </div>

          <div className="p-4 flex items-center justify-between">
            <div>
              <span className="font-semibold text-brand-navy">Draft Synthesis Actions (DRAFT)</span>
              <p className="text-ink-slate text-[11px] mt-0.5">
                Drafting customer messages, preparing reorder lists, creating promotion codes.
              </p>
            </div>
            <span className="px-2.5 py-0.5 rounded-full bg-status-greenBg text-status-green border border-status-greenBorder font-medium">
              Automatic
            </span>
          </div>

          <div className="p-4 flex items-center justify-between bg-status-amberBg/30">
            <div>
              <span className="font-semibold text-brand-navy">External Dispatch Actions (SEND)</span>
              <p className="text-ink-slate text-[11px] mt-0.5">
                Transmitting emails to customers or publishing messages to channels.
              </p>
            </div>
            <span className="px-2.5 py-0.5 rounded-full bg-status-amberBg text-status-amber border border-status-amberBorder font-semibold">
              Owner Approval Required
            </span>
          </div>

          <div className="p-4 flex items-center justify-between bg-status-amberBg/30">
            <div>
              <span className="font-semibold text-brand-navy">Financial Commitment Actions (MONEY)</span>
              <p className="text-ink-slate text-[11px] mt-0.5">
                Placing supplier orders, issuing payments, altering financial state.
              </p>
            </div>
            <span className="px-2.5 py-0.5 rounded-full bg-status-amberBg text-status-amber border border-status-amberBorder font-semibold">
              Owner Approval Required
            </span>
          </div>

          <div className="p-4 flex items-center justify-between bg-status-redBg/30">
            <div>
              <span className="font-semibold text-brand-navy">Unregistered Actions (UNKNOWN)</span>
              <p className="text-ink-slate text-[11px] mt-0.5">
                Any tool outside the registered capability taxonomy.
              </p>
            </div>
            <span className="px-2.5 py-0.5 rounded-full bg-status-redBg text-status-red border border-status-redBorder font-semibold">
              Denied by Default
            </span>
          </div>
        </div>
      </section>
    </div>
  );
};
