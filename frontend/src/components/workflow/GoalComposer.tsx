import React, { useState } from 'react';
import { Sparkles, ArrowRight, Mic, CornerDownLeft, Store } from 'lucide-react';
import { Button } from '../common/Button';
import { BusinessProfile } from '../../types';

interface GoalComposerProps {
  onSubmitGoal: (goalText: string, businessId: string) => void;
  businesses: BusinessProfile[];
  activeBusiness: BusinessProfile | null;
  isLoading?: boolean;
}

export const GoalComposer: React.FC<GoalComposerProps> = ({
  onSubmitGoal,
  businesses,
  activeBusiness,
  isLoading = false,
}) => {
  const [goal, setGoal] = useState('Check low-stock products and prepare a supplier order.');
  const [selectedBusinessId, setSelectedBusinessId] = useState(
    activeBusiness ? activeBusiness.id : businesses[0]?.id || 'biz-textiles'
  );
  const [inputMode, setInputMode] = useState<'type' | 'voice'>('type');

  const exampleGoals = [
    'Check low-stock products and prepare a supplier order.',
    'Find customers who haven\'t purchased in 60 days and prepare a reminder campaign.',
    'Analyze my profit this month and identify cost increases.',
    'Check which products are selling slowly and deteriorating in margin.',
    'Prepare payment reminders for overdue customer accounts past 10 days.',
  ];

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!goal.trim()) return;
    onSubmitGoal(goal, selectedBusinessId);
  };

  return (
    <div className="bg-bg-surface rounded-hero border border-border-warm p-6 sm:p-7 shadow-subtle space-y-4">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-1">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-action-teal" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-brand-navy">
            What would you like BizCrew to take care of?
          </h2>
        </div>

        {/* Input Mode Switcher: [Type] [Voice] */}
        <div className="flex items-center gap-1 bg-bg-ivory p-0.5 rounded-btn border border-border-warm text-xs font-medium self-start sm:self-center">
          <button
            type="button"
            onClick={() => setInputMode('type')}
            className={`px-2.5 py-1 rounded transition-colors ${
              inputMode === 'type' ? 'bg-bg-surface text-brand-navy shadow-subtle font-semibold' : 'text-ink-slate hover:text-ink-charcoal'
            }`}
          >
            Type
          </button>
          <button
            type="button"
            onClick={() => setInputMode('voice')}
            className={`px-2.5 py-1 rounded transition-colors flex items-center gap-1 ${
              inputMode === 'voice' ? 'bg-bg-surface text-action-teal shadow-subtle font-semibold' : 'text-ink-slate hover:text-ink-charcoal'
            }`}
          >
            <Mic className="w-3 h-3 text-action-teal" />
            <span>Voice</span>
          </button>
        </div>
      </div>

      {/* Main Goal Composer Form */}
      <form onSubmit={handleSubmit} className="space-y-3">
        <div className="relative rounded-card border border-border-warm bg-bg-ivory/60 focus-within:bg-bg-surface focus-within:border-action-teal focus-within:ring-2 focus-within:ring-action-teal/15 transition-all p-3.5">
          <textarea
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            rows={2}
            className="w-full bg-transparent resize-none border-none text-sm sm:text-base text-ink-charcoal placeholder:text-ink-muted focus:outline-none leading-relaxed"
            placeholder="Tell BizCrew what you need in plain business language..."
          />

          <div className="pt-2.5 mt-1 border-t border-border-warm/60 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            {/* Business Target Selector */}
            <div className="flex items-center gap-2 text-xs">
              <span className="text-ink-slate flex items-center gap-1 font-medium">
                <Store className="w-3.5 h-3.5 text-ink-muted" />
                <span>Apply to:</span>
              </span>
              <select
                value={selectedBusinessId}
                onChange={(e) => setSelectedBusinessId(e.target.value)}
                className="bg-bg-surface border border-border-warm rounded-btn px-2 py-1 text-xs font-semibold text-brand-navy focus:outline-none focus:border-action-teal"
              >
                {businesses.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name} ({b.location})
                  </option>
                ))}
              </select>
            </div>

            {/* Primary Action Button */}
            <Button
              type="submit"
              variant="teal"
              size="md"
              isLoading={isLoading}
              icon={<ArrowRight className="w-4 h-4" />}
              iconPosition="right"
            >
              Create plan
            </Button>
          </div>
        </div>
      </form>

      {/* Suggested Inspiration Prompts */}
      <div className="flex flex-wrap items-center gap-1.5 pt-1 text-xs">
        <span className="text-ink-muted text-[11px]">Suggestions:</span>
        {exampleGoals.slice(0, 3).map((ex, i) => (
          <button
            key={i}
            type="button"
            onClick={() => setGoal(ex)}
            className="text-[11px] px-2.5 py-1 rounded-full bg-bg-ivory text-ink-slate border border-border-warm hover:text-ink-charcoal hover:bg-bg-surface transition-colors truncate max-w-xs sm:max-w-none"
          >
            {ex}
          </button>
        ))}
      </div>
    </div>
  );
};
