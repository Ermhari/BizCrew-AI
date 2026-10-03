import React, { useState } from 'react';
import { 
  Sliders, 
  ShieldCheck, 
  Lock, 
  Save, 
  CheckCircle2, 
  AlertCircle 
} from 'lucide-react';
import { BUSINESS_RULES_MOCK } from '../data/mockData';
import { Button } from '../components/common/Button';

export const BusinessRulesPage: React.FC = () => {
  const [rules, setRules] = useState(BUSINESS_RULES_MOCK);
  const [savedNotice, setSavedNotice] = useState(false);

  const handleUpdate = (id: string, newVal: string) => {
    setRules(rules.map(r => r.id === id ? { ...r, value: newVal } : r));
  };

  const handleSave = () => {
    setSavedNotice(true);
    setTimeout(() => setSavedNotice(false), 3000);
  };

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-12">
      {/* Header */}
      <div className="pb-4 border-b border-border-warm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
            Business Rules
          </h1>
          <p className="text-xs sm:text-sm text-ink-slate mt-1">
            Business memory and persistent operating guardrails. Writes require explicit owner confirmation.
          </p>
        </div>

        <Button
          variant="teal"
          size="sm"
          onClick={handleSave}
          icon={<Save className="w-3.5 h-3.5" />}
        >
          Save Preferences
        </Button>
      </div>

      {savedNotice && (
        <div className="p-3 rounded-btn bg-status-greenBg border border-status-greenBorder text-xs text-status-green flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" />
          <span>Business rules successfully saved to persistent tenant memory.</span>
        </div>
      )}

      {/* Section 25 Philosophy Note */}
      <div className="p-4 rounded-card bg-bg-surface border border-border-warm shadow-subtle text-xs text-ink-slate space-y-1">
        <span className="font-semibold text-brand-navy">Business Memory vs. Workflow Memory</span>
        <p className="leading-relaxed">
          BizCrew distinguishes between persistent business memory (your rules, discount caps, preferred suppliers) and temporary workflow memory (goals, steps, current checkpoints). Business rules tighten safety and cannot be bypassed by external LLMs.
        </p>
      </div>

      {/* Rules Form / Cards */}
      <div className="space-y-4">
        {rules.map((rule) => (
          <div
            key={rule.id}
            className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-3"
          >
            <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-action-teal">
                  {rule.category}
                </span>
                <h3 className="text-sm font-semibold text-brand-navy mt-0.5">
                  {rule.name}
                </h3>
              </div>
              <div className="flex items-center gap-1.5 text-[11px] text-ink-muted">
                <Lock className="w-3 h-3 text-ink-muted" />
                <span>Enforced by Orchestrator</span>
              </div>
            </div>

            <p className="text-xs text-ink-slate leading-relaxed">
              {rule.description}
            </p>

            <div className="pt-2">
              <label className="text-[11px] font-semibold text-brand-navy block mb-1">
                Configured Value:
              </label>
              <input
                type="text"
                value={rule.value}
                onChange={(e) => handleUpdate(rule.id, e.target.value)}
                className="w-full sm:w-80 p-2 rounded-btn bg-bg-ivory border border-border-warm text-xs font-medium text-ink-charcoal focus:bg-white focus:outline-none focus:border-action-teal"
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
