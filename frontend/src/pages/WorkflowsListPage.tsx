import React, { useState } from 'react';
import { 
  Search, 
  GitFork, 
  ChevronRight, 
  Store, 
  Plus, 
  Clock, 
  ShieldCheck 
} from 'lucide-react';
import { WorkflowPlan } from '../types';
import { StatusBadge } from '../components/common/Badge';
import { Button } from '../components/common/Button';

interface WorkflowsListPageProps {
  workflows: WorkflowPlan[];
  onSelectWorkflow: (workflow: WorkflowPlan) => void;
  onCreateNewGoal: () => void;
}

export const WorkflowsListPage: React.FC<WorkflowsListPageProps> = ({
  workflows,
  onSelectWorkflow,
  onCreateNewGoal,
}) => {
  const [filter, setFilter] = useState<'all' | 'running' | 'needs_approval' | 'completed' | 'partial' | 'failed'>('all');
  const [search, setSearch] = useState('');

  const filtered = workflows.filter((wf) => {
    const matchesSearch = wf.goal.toLowerCase().includes(search.toLowerCase()) ||
                          wf.business_name.toLowerCase().includes(search.toLowerCase());
    if (!matchesSearch) return false;
    if (filter === 'all') return true;
    return wf.status === filter;
  });

  const filterTabs = [
    { id: 'all', label: 'All' },
    { id: 'running', label: 'Active' },
    { id: 'needs_approval', label: 'Waiting for approval' },
    { id: 'completed', label: 'Completed' },
    { id: 'partial', label: 'Partial result' },
  ];

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border-warm">
        <div>
          <h1 className="text-2xl font-semibold text-brand-navy tracking-tight">
            Workflows
          </h1>
          <p className="text-xs sm:text-sm text-ink-slate mt-0.5">
            Monitor, inspect, and track goal-driven workflows across your business operations.
          </p>
        </div>

        <Button
          variant="teal"
          size="md"
          onClick={onCreateNewGoal}
          icon={<Plus className="w-4 h-4" />}
        >
          New Business Goal
        </Button>
      </div>

      {/* Filter Tabs & Search */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="flex items-center gap-1 overflow-x-auto pb-1 sm:pb-0 scrollbar-none">
          {filterTabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setFilter(tab.id as any)}
              className={`px-3 py-1.5 rounded-btn text-xs font-medium whitespace-nowrap transition-colors ${
                filter === tab.id
                  ? 'bg-brand-navy text-white'
                  : 'bg-bg-surface text-ink-slate hover:text-ink-charcoal border border-border-warm'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="relative min-w-[220px]">
          <Search className="w-3.5 h-3.5 text-ink-muted absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by goal or business..."
            className="w-full h-8 pl-8 pr-3 text-xs bg-bg-surface border border-border-warm rounded-btn focus:outline-none focus:border-action-teal text-ink-charcoal placeholder:text-ink-muted"
          />
        </div>
      </div>

      {/* Workflows Table */}
      <div className="bg-bg-surface rounded-card border border-border-warm overflow-hidden shadow-subtle">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-bg-ivory border-b border-border-warm text-ink-slate font-semibold text-[11px] uppercase tracking-wider">
                <th className="py-3 px-4">Goal / Purpose</th>
                <th className="py-3 px-4">Business</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Started</th>
                <th className="py-3 px-4">Last Activity</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-warm">
              {filtered.map((wf) => (
                <tr
                  key={wf.id}
                  onClick={() => onSelectWorkflow(wf)}
                  className="hover:bg-bg-ivory/60 transition-colors cursor-pointer group"
                >
                  <td className="py-3 px-4 font-semibold text-brand-navy group-hover:text-action-teal transition-colors">
                    <div className="flex items-center gap-2">
                      <GitFork className="w-4 h-4 text-ink-muted group-hover:text-action-teal shrink-0" />
                      <div>
                        <div>{wf.goal}</div>
                        {wf.result_summary && (
                          <div className="text-[11px] font-normal text-status-green mt-0.5">
                            {wf.result_summary}
                          </div>
                        )}
                      </div>
                    </div>
                  </td>
                  <td className="py-3 px-4 text-ink-charcoal font-medium">
                    <span className="flex items-center gap-1.5">
                      <Store className="w-3.5 h-3.5 text-ink-muted" />
                      <span>{wf.business_name}</span>
                    </span>
                  </td>
                  <td className="py-3 px-4">
                    <StatusBadge status={wf.status as any} size="sm" />
                  </td>
                  <td className="py-3 px-4 text-ink-slate">{wf.started_at}</td>
                  <td className="py-3 px-4 text-ink-slate">{wf.last_activity}</td>
                  <td className="py-3 px-4 text-right">
                    <button className="text-action-teal font-medium inline-flex items-center gap-1 group-hover:translate-x-0.5 transition-transform">
                      <span>Open</span>
                      <ChevronRight className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
