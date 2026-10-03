import React, { useState, useRef, useEffect } from 'react';
import { 
  Search, 
  Sparkles, 
  Store, 
  CheckCircle2, 
  ArrowRight, 
  Clock, 
  Boxes, 
  FileText, 
  X,
  CornerDownLeft,
  Sliders
} from 'lucide-react';
import { BusinessProfile, ApprovalItem, WorkflowPlan } from '../../types';

interface SearchBarProps {
  businesses: BusinessProfile[];
  pendingApprovals: ApprovalItem[];
  runningWorkflows: WorkflowPlan[];
  onSelectBusiness: (business: BusinessProfile) => void;
  onOpenApproval: (approval: ApprovalItem) => void;
  onSelectWorkflow: (workflow: WorkflowPlan) => void;
  onSubmitGoal?: (goalText: string, businessId: string) => void;
  placeholder?: string;
  className?: string;
}

export const SearchBar: React.FC<SearchBarProps> = ({
  businesses,
  pendingApprovals,
  runningWorkflows,
  onSelectBusiness,
  onOpenApproval,
  onSelectWorkflow,
  onSubmitGoal,
  placeholder = "Search anything... (businesses, workflows, inventory, or describe a goal)",
  className = "",
}) => {
  const [query, setQuery] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [selectedShopId, setSelectedShopId] = useState(businesses[0]?.id || 'biz-textiles');
  const containerRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Close on outside click
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Keyboard shortcut: Cmd/Ctrl + K or '/' to focus search
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        inputRef.current?.focus();
        setIsOpen(true);
      } else if (e.key === '/' && document.activeElement !== inputRef.current && document.activeElement?.tagName !== 'INPUT' && document.activeElement?.tagName !== 'TEXTAREA') {
        e.preventDefault();
        inputRef.current?.focus();
        setIsOpen(true);
      } else if (e.key === 'Escape') {
        setIsOpen(false);
        inputRef.current?.blur();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const trimmed = query.trim().toLowerCase();

  // Search Results filtering
  const filteredBusinesses = trimmed
    ? businesses.filter(b => b.name.toLowerCase().includes(trimmed) || b.location.toLowerCase().includes(trimmed) || b.category.toLowerCase().includes(trimmed))
    : businesses.slice(0, 3);

  const filteredApprovals = trimmed
    ? pendingApprovals.filter(a => a.title.toLowerCase().includes(trimmed) || a.business_name.toLowerCase().includes(trimmed) || a.description.toLowerCase().includes(trimmed))
    : pendingApprovals;

  const filteredWorkflows = trimmed
    ? runningWorkflows.filter(w => w.goal.toLowerCase().includes(trimmed) || w.business_name.toLowerCase().includes(trimmed))
    : runningWorkflows;

  const hasQuery = trimmed.length > 0;
  const isGoalCandidate = hasQuery && (
    trimmed.startsWith('check') || 
    trimmed.startsWith('find') || 
    trimmed.startsWith('analyze') || 
    trimmed.startsWith('prepare') || 
    trimmed.startsWith('create') || 
    trimmed.startsWith('send') ||
    trimmed.split(' ').length > 2
  );

  const handleGoalSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!trimmed || !onSubmitGoal) return;
    onSubmitGoal(query.trim(), selectedShopId);
    setQuery('');
    setIsOpen(false);
  };

  return (
    <div ref={containerRef} className={`relative w-full ${className}`}>
      {/* Search Bar Input */}
      <div 
        className={`flex items-center gap-3 px-4 py-2.5 bg-bg-surface border transition-all rounded-card ${
          isOpen 
            ? 'border-action-teal ring-2 ring-action-teal/15 shadow-md' 
            : 'border-border-warm hover:border-ink-muted/50 shadow-subtle'
        }`}
      >
        <Search className="w-4 h-4 text-ink-muted shrink-0" />
        
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            if (!isOpen) setIsOpen(true);
          }}
          onFocus={() => setIsOpen(true)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              if (isGoalCandidate && onSubmitGoal) {
                handleGoalSubmit();
              }
            }
          }}
          placeholder={placeholder}
          className="flex-1 bg-transparent text-sm text-ink-charcoal placeholder:text-ink-muted focus:outline-none"
        />

        {query ? (
          <button
            onClick={() => {
              setQuery('');
              inputRef.current?.focus();
            }}
            className="p-1 rounded text-ink-muted hover:text-ink-charcoal transition-colors"
            title="Clear search"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        ) : (
          <div className="hidden sm:flex items-center gap-1 text-[11px] text-ink-muted font-mono bg-bg-ivory border border-border-warm px-1.5 py-0.5 rounded">
            <span>⌘K</span>
          </div>
        )}

        {/* Quick Goal Trigger Button if text is typed */}
        {hasQuery && onSubmitGoal && (
          <button
            onClick={() => handleGoalSubmit()}
            className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1 bg-action-teal text-bg-surface text-xs font-medium rounded-btn hover:bg-action-teal/90 transition-colors"
          >
            <Sparkles className="w-3 h-3" />
            <span>Turn to Goal</span>
            <CornerDownLeft className="w-3 h-3 opacity-70" />
          </button>
        )}
      </div>

      {/* Floating Dropdown Results */}
      {isOpen && (
        <div className="absolute top-full left-0 right-0 mt-2 bg-bg-surface border border-border-warm rounded-card shadow-elevated z-50 overflow-hidden divide-y divide-border-warm animate-in fade-in-50 duration-150 max-h-[460px] overflow-y-auto">
          {/* Goal Action Option if typed */}
          {hasQuery && onSubmitGoal && (
            <div className="p-3 bg-bg-sage/40 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="w-7 h-7 rounded-btn bg-action-teal/10 flex items-center justify-center text-action-teal shrink-0">
                  <Sparkles className="w-4 h-4" />
                </div>
                <div className="min-w-0">
                  <div className="text-xs font-semibold text-brand-navy truncate">
                    Ask BizCrew: "{query}"
                  </div>
                  <div className="text-[11px] text-ink-slate flex items-center gap-1.5 mt-0.5">
                    <span>Target business:</span>
                    <select
                      value={selectedShopId}
                      onChange={(e) => setSelectedShopId(e.target.value)}
                      className="text-[11px] font-medium text-brand-navy bg-bg-surface border border-border-warm rounded px-1.5 py-0.5 focus:outline-none focus:border-action-teal"
                      onClick={(e) => e.stopPropagation()}
                    >
                      {businesses.map(b => (
                        <option key={b.id} value={b.id}>{b.name} ({b.location})</option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>
              <button
                onClick={() => handleGoalSubmit()}
                className="shrink-0 px-3 py-1.5 bg-action-teal text-bg-surface text-xs font-semibold rounded-btn hover:bg-action-teal/90 transition-colors flex items-center gap-1"
              >
                <span>Execute Goal</span>
                <ArrowRight className="w-3 h-3" />
              </button>
            </div>
          )}

          {/* Businesses Section */}
          {filteredBusinesses.length > 0 && (
            <div className="p-2.5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted px-2 py-1 flex items-center gap-1.5">
                <Store className="w-3 h-3" />
                <span>Businesses</span>
              </div>
              <div className="space-y-0.5">
                {filteredBusinesses.map(b => (
                  <button
                    key={b.id}
                    onClick={() => {
                      onSelectBusiness(b);
                      setIsOpen(false);
                    }}
                    className="w-full text-left px-2.5 py-2 rounded-btn hover:bg-bg-ivory transition-colors flex items-center justify-between group"
                  >
                    <div className="flex items-center gap-2.5">
                      <div className="w-6 h-6 rounded bg-brand-navy/10 text-brand-navy text-xs font-bold flex items-center justify-center">
                        {b.name.slice(0, 2).toUpperCase()}
                      </div>
                      <div>
                        <div className="text-xs font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                          {b.name}
                        </div>
                        <div className="text-[11px] text-ink-slate">
                          {b.location} · {b.category}
                        </div>
                      </div>
                    </div>
                    <div className="text-[11px] text-ink-muted group-hover:text-action-teal transition-colors flex items-center gap-1">
                      <span>Open shop</span>
                      <ArrowRight className="w-3 h-3" />
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Pending Approvals */}
          {filteredApprovals.length > 0 && (
            <div className="p-2.5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-status-amber px-2 py-1 flex items-center gap-1.5">
                <Clock className="w-3 h-3" />
                <span>Needs Your Approval ({filteredApprovals.length})</span>
              </div>
              <div className="space-y-0.5">
                {filteredApprovals.map(app => (
                  <button
                    key={app.id}
                    onClick={() => {
                      onOpenApproval(app);
                      setIsOpen(false);
                    }}
                    className="w-full text-left px-2.5 py-2 rounded-btn hover:bg-bg-ivory transition-colors flex items-center justify-between group"
                  >
                    <div>
                      <div className="text-xs font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                        {app.title}
                      </div>
                      <div className="text-[11px] text-ink-slate">
                        {app.business_name} {app.products_count ? `· ${app.products_count} products` : ''} {app.customer_count ? `· ${app.customer_count} customers` : ''} {app.amount_inr ? `· ₹${app.amount_inr.toLocaleString('en-IN')}` : ''}
                      </div>
                    </div>
                    <span className="text-[11px] font-medium text-action-teal px-2 py-0.5 rounded bg-action-teal/10">
                      Review
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Running Workflows */}
          {filteredWorkflows.length > 0 && (
            <div className="p-2.5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-action-teal px-2 py-1 flex items-center gap-1.5">
                <Boxes className="w-3 h-3" />
                <span>Running Operations</span>
              </div>
              <div className="space-y-0.5">
                {filteredWorkflows.map(wf => (
                  <button
                    key={wf.id}
                    onClick={() => {
                      onSelectWorkflow(wf);
                      setIsOpen(false);
                    }}
                    className="w-full text-left px-2.5 py-2 rounded-btn hover:bg-bg-ivory transition-colors flex items-center justify-between group"
                  >
                    <div>
                      <div className="text-xs font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                        {wf.goal}
                      </div>
                      <div className="text-[11px] text-ink-slate">
                        {wf.business_name} · {wf.tasks.filter(t => t.status === 'completed').length} of {wf.tasks.length} steps complete
                      </div>
                    </div>
                    <span className="text-[11px] text-ink-muted group-hover:text-action-teal flex items-center gap-1">
                      <span>View</span>
                      <ArrowRight className="w-3 h-3" />
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Empty State */}
          {hasQuery && filteredBusinesses.length === 0 && filteredApprovals.length === 0 && filteredWorkflows.length === 0 && (
            <div className="p-6 text-center text-xs text-ink-slate">
              No matching businesses, approvals, or workflows found for "{query}".
              {onSubmitGoal && (
                <div className="mt-2">
                  <button
                    onClick={() => handleGoalSubmit()}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-action-teal text-bg-surface font-medium rounded-btn hover:bg-action-teal/90 transition-colors"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    <span>Run "{query}" as a new BizCrew Goal</span>
                  </button>
                </div>
              )}
            </div>
          )}

          {/* Bottom helper footnote */}
          <div className="px-3.5 py-2 bg-bg-ivory/50 flex items-center justify-between text-[11px] text-ink-muted">
            <span>Tip: Type a natural question or business goal anytime</span>
            <div className="flex items-center gap-2">
              <span>Press <kbd className="font-mono bg-bg-surface px-1 py-0.5 rounded border border-border-warm">ESC</kbd> to close</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
