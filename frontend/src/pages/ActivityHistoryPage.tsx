import React, { useState, useEffect } from 'react';
import { 
  History, 
  ChevronDown, 
  ChevronRight, 
  ShieldCheck, 
  Terminal, 
  Store,
  Clock
} from 'lucide-react';
import { ACTIVITY_HISTORY } from '../data/mockData';
import { api } from '../services/api';

export const ActivityHistoryPage: React.FC = () => {
  const [activities, setActivities] = useState<any[]>(ACTIVITY_HISTORY);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    api.listActivity()
      .then((data: any[]) => {
        if (data && data.length > 0) {
          setActivities(data);
        }
      })
      .catch(() => {
        // Keep fallback data if API is unavailable
      })
      .finally(() => setLoading(false));
  }, []);

  const toggle = (id: string) => {
    setExpandedId(expandedId === id ? null : id);
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto" data-testid="activity-history-page">
      {/* Header */}
      <div className="pb-4 border-b border-border-warm">
        <h1 className="text-2xl sm:text-3xl font-semibold text-brand-navy tracking-tight">
          Activity
        </h1>
        <p className="text-xs sm:text-sm text-ink-slate mt-0.5">
          Immutable event log of goal planning, agent handoffs, owner approvals, and outcome verifications.
        </p>
      </div>

      {/* Clean Timeline (Section 30) */}
      <div className="space-y-3">
        {activities.map((ev) => {
          const isExpanded = expandedId === ev.id;

          return (
            <div
              key={ev.id}
              className="p-4 rounded-card bg-bg-surface border border-border-warm hover:border-border-warm/80 transition-all shadow-subtle space-y-2"
            >
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1.5 text-xs">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-ink-muted bg-bg-ivory px-2 py-0.5 rounded border border-border-warm">
                    {ev.time}
                  </span>
                  <span className="font-semibold text-brand-navy flex items-center gap-1">
                    <Store className="w-3.5 h-3.5 text-action-teal" />
                    <span>{ev.business_name}</span>
                  </span>
                  {ev.is_verified && (
                    <span className="px-1.5 py-0.2 rounded text-[10px] font-medium bg-status-greenBg text-status-green border border-status-greenBorder flex items-center gap-0.5">
                      <ShieldCheck className="w-3 h-3" />
                      <span>Verified</span>
                    </span>
                  )}
                </div>

                <span className="text-[11px] text-ink-muted">{ev.date_label}</span>
              </div>

              <p className="text-xs sm:text-sm text-ink-charcoal leading-relaxed">
                {ev.description}
              </p>

              {ev.result && (
                <div className="text-xs font-medium text-brand-navy bg-bg-ivory p-2 rounded">
                  Outcome: {ev.result}
                </div>
              )}

              {/* Collapsible Technical Details (Section 30: Do not create a giant developer log by default) */}
              {ev.technical && (
                <div className="pt-1">
                  <button
                    type="button"
                    onClick={() => toggle(ev.id)}
                    className="inline-flex items-center gap-1 text-[11px] text-ink-slate hover:text-ink-charcoal focus:outline-none"
                  >
                    {isExpanded ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
                    <span>Technical details</span>
                    <span className="font-mono text-[10px] text-ink-muted">({ev.technical.capability})</span>
                  </button>

                  {isExpanded && (
                    <div className="mt-2 p-3 rounded-lg bg-bg-ivory border border-border-warm font-mono text-[11px] space-y-1">
                      <div>Agent: <span className="text-brand-navy font-semibold">{ev.technical.agent}</span></div>
                      <div>Capability: <span className="text-action-teal">{ev.technical.capability}</span></div>
                      <div>Tool: <span>{ev.technical.tool}</span></div>
                      <div>Execution: <span>{ev.technical.execution_ms} ms</span></div>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
