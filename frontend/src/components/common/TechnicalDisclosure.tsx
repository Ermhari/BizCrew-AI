import React, { useState } from 'react';
import { ChevronDown, ChevronRight, Terminal, ShieldAlert } from 'lucide-react';

interface TechnicalDisclosureProps {
  technical?: {
    agent: string;
    capability: string;
    action_class?: string;
    tool: string;
    data_scope?: string;
    verification_method?: string;
    execution_time_ms?: number;
    tenant_id?: string;
  };
  defaultOpen?: boolean;
}

export const TechnicalDisclosure: React.FC<TechnicalDisclosureProps> = ({
  technical,
  defaultOpen = false,
}) => {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  if (!technical) return null;

  return (
    <div className="mt-3 border-t border-border-warm/60 pt-2.5">
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-1.5 text-xs text-ink-slate hover:text-ink-charcoal transition-colors focus:outline-none rounded px-1 -ml-1"
        aria-expanded={isOpen}
      >
        {isOpen ? (
          <ChevronDown className="w-3.5 h-3.5 text-ink-slate" />
        ) : (
          <ChevronRight className="w-3.5 h-3.5 text-ink-slate" />
        )}
        <span>Technical details</span>
        <span className="text-[10px] font-mono text-ink-muted">
          ({technical.capability})
        </span>
      </button>

      {isOpen && (
        <div className="mt-2 p-3 rounded-lg bg-bg-surface border border-border-warm text-xs font-mono space-y-2 animate-in fade-in duration-150">
          <div className="flex items-center justify-between pb-1.5 border-b border-border-warm/50 text-[11px] text-ink-slate">
            <span className="flex items-center gap-1 font-semibold text-brand-navy">
              <Terminal className="w-3 h-3 text-action-teal" />
              SYSTEM METADATA
            </span>
            {technical.action_class && (
              <span className="px-1.5 py-0.2 rounded text-[10px] bg-bg-sage text-action-teal border border-action-teal/20 font-sans font-medium uppercase">
                Class: {technical.action_class}
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-1 text-[11px]">
            <div>
              <span className="text-ink-muted">Agent: </span>
              <span className="text-ink-charcoal font-medium">{technical.agent}</span>
            </div>
            <div>
              <span className="text-ink-muted">Capability: </span>
              <span className="text-action-teal font-medium">{technical.capability}</span>
            </div>
            <div>
              <span className="text-ink-muted">Tool Adapter: </span>
              <span className="text-ink-charcoal">{technical.tool}</span>
            </div>
            {technical.verification_method && (
              <div>
                <span className="text-ink-muted">Verification Method: </span>
                <span className="text-status-green font-medium">{technical.verification_method}</span>
              </div>
            )}
            {technical.execution_time_ms && (
              <div>
                <span className="text-ink-muted">Execution Latency: </span>
                <span className="text-ink-charcoal">{technical.execution_time_ms} ms</span>
              </div>
            )}
            {technical.tenant_id && (
              <div className="sm:col-span-2">
                <span className="text-ink-muted">Tenant Isolation: </span>
                <span className="text-ink-charcoal">{technical.tenant_id} (Zero cross-tenant leak)</span>
              </div>
            )}
          </div>

          <div className="pt-1.5 border-t border-border-warm/40 text-[10px] text-ink-muted flex items-center gap-1 font-sans">
            <ShieldAlert className="w-3 h-3 text-action-teal shrink-0" />
            <span>Deterministic orchestrator guardrails active. LLM cannot approve side-effecting tools.</span>
          </div>
        </div>
      )}
    </div>
  );
};
