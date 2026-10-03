import React, { useState } from 'react';
import { 
  Sparkles, 
  CheckCircle2, 
  ShieldCheck, 
  Lock, 
  RefreshCw, 
  FileText, 
  Users, 
  ArrowRight,
  Terminal,
  HelpCircle
} from 'lucide-react';
import { TechnicalDisclosure } from '../components/common/TechnicalDisclosure';

export const HowBizCrewWorksPage: React.FC = () => {
  const [showResearchDetails, setShowResearchDetails] = useState(false);

  const stages = [
    {
      num: '01',
      title: 'Understand',
      desc: 'BizCrew analyzes your natural language or voice goal into typed, structured intent without assuming or guessing missing constraints.',
      technicalAgent: 'Reasoning Engine',
      capability: 'goal_understanding',
    },
    {
      num: '02',
      title: 'Plan',
      desc: 'The orchestrator synthesizes an acyclic task plan (DAG), ensuring strict dependencies and zero cyclic deadlocks.',
      technicalAgent: 'DAG Planner',
      capability: 'workflow_validation',
    },
    {
      num: '03',
      title: 'Select',
      desc: 'Instead of hardcoding agents, BizCrew dynamically matches each task to the exact registered specialist and tool adapter.',
      technicalAgent: 'Capability Registry',
      capability: 'dynamic_agent_selection',
    },
    {
      num: '04',
      title: 'Coordinate',
      desc: 'Specialists coordinate data handoffs safely within tenant boundaries, passing validated references rather than raw database schemas.',
      technicalAgent: 'Orchestration Controller',
      capability: 'concurrency_and_checkpointing',
    },
    {
      num: '05',
      title: 'Act (Under Approval)',
      desc: 'Consequential operations (sending emails, moving money, mutating database) pause deterministically at safety gates for your explicit authorization.',
      technicalAgent: 'Approval Gate',
      capability: 'deterministic_authorization_nonce',
    },
    {
      num: '06',
      title: 'Recover',
      desc: 'If external APIs timeout or return rate limits, BizCrew performs bounded exponential retries and safe checkpoints without duplicate side effects.',
      technicalAgent: 'Recovery Handler',
      capability: 'bounded_reconciliation_recovery',
    },
    {
      num: '07',
      title: 'Verify',
      desc: 'BizCrew never trusts an agent\'s self-reported success. An independent verifier queries database counts and external carrier ledgers.',
      technicalAgent: 'Independent Verifier',
      capability: 'outcome_verification',
    },
    {
      num: '08',
      title: 'Report',
      desc: 'Presents verified outcomes clearly with audit traceability, distinguishing confirmed results from pending asynchronous carrier updates.',
      technicalAgent: 'Audit Logger',
      capability: 'append_only_audit_record',
    },
  ];

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Hero Banner (Section 26) */}
      <div className="p-8 sm:p-10 rounded-hero bg-bg-surface border border-border-warm shadow-subtle space-y-3">
        <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-bg-sage text-action-teal border border-action-teal/20 text-xs font-semibold">
          <Sparkles className="w-3.5 h-3.5" />
          <span>Intelligent Autonomous Operations</span>
        </div>
        <h1 className="text-3xl sm:text-4xl font-semibold text-brand-navy tracking-tight">
          From a simple goal to a verified result.
        </h1>
        <p className="text-sm text-ink-slate max-w-2xl leading-relaxed">
          How BizCrew transforms natural-language business goals from non-technical owners into dynamically selected, permission-aware, coordinated, recoverable, and independently verified workflows.
        </p>
      </div>

      {/* 8-Stage Sequential Framework (Section 26) */}
      <div className="space-y-4">
        <div className="flex items-center justify-between px-1">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-brand-navy">
            The 8-Stage Autonomous Pipeline
          </h2>
          <button
            onClick={() => setShowResearchDetails(!showResearchDetails)}
            className="text-xs text-action-teal font-medium hover:underline flex items-center gap-1"
          >
            <span>{showResearchDetails ? 'Hide technical architecture' : 'Show research architecture'}</span>
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
          {stages.map((st) => (
            <div
              key={st.num}
              className="p-5 rounded-card bg-bg-surface border border-border-warm shadow-subtle flex flex-col justify-between space-y-3 hover:border-action-teal/40 transition-all"
            >
              <div>
                <span className="font-mono text-xs font-bold text-action-teal block mb-1">
                  {st.num}
                </span>
                <h3 className="text-sm font-semibold text-brand-navy">
                  {st.title}
                </h3>
                <p className="text-xs text-ink-slate mt-1.5 leading-relaxed">
                  {st.desc}
                </p>
              </div>

              {showResearchDetails && (
                <div className="pt-2 border-t border-border-warm text-[10px] font-mono text-ink-muted">
                  <div>Engine: <span className="text-brand-navy">{st.technicalAgent}</span></div>
                  <div>Capability: <span className="text-action-teal">{st.capability}</span></div>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Practical Narrative Walkthrough (Section 26) */}
      <div className="p-6 rounded-card bg-bg-surface border border-border-warm shadow-subtle space-y-4">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-brand-navy pb-2 border-b border-border-warm">
          Practical Scenario Example
        </h2>

        <div className="p-4 rounded-lg bg-bg-ivory border border-border-warm text-xs text-brand-navy leading-relaxed">
          <strong>You say: </strong>
          <em>"Find customers who haven't purchased in the last 60 days and prepare a 10% returning offer."</em>
        </div>

        <div className="space-y-2 text-xs text-ink-slate">
          <div className="flex items-start gap-2.5">
            <span className="w-5 h-5 rounded-full bg-bg-sage text-action-teal font-semibold text-[11px] flex items-center justify-center shrink-0 mt-0.5">1</span>
            <span><strong>Understands your goal:</strong> Decomposes request into customer recency analysis, marketing incentive synthesis, and outbound draft preparation.</span>
          </div>
          <div className="flex items-start gap-2.5">
            <span className="w-5 h-5 rounded-full bg-bg-sage text-action-teal font-semibold text-[11px] flex items-center justify-center shrink-0 mt-0.5">2</span>
            <span><strong>Selects specialists:</strong> Matches Customer Specialist to query purchase records and Marketing Specialist to apply your 15% max discount business rule.</span>
          </div>
          <div className="flex items-start gap-2.5">
            <span className="w-5 h-5 rounded-full bg-bg-sage text-action-teal font-semibold text-[11px] flex items-center justify-center shrink-0 mt-0.5">3</span>
            <span><strong>Halts for authorization:</strong> Consequential action (sending 128 emails) pauses deterministically. You review message preview and click Approve.</span>
          </div>
          <div className="flex items-start gap-2.5">
            <span className="w-5 h-5 rounded-full bg-bg-sage text-action-teal font-semibold text-[11px] flex items-center justify-center shrink-0 mt-0.5">4</span>
            <span><strong>Independently verifies:</strong> Rereads external delivery receipts: 124 confirmed, 4 kept pending to prevent duplicate spamming.</span>
          </div>
        </div>
      </div>

      {/* Research Core Callout (Section 27) */}
      <div className="p-5 rounded-card bg-bg-sage border border-action-teal/20 text-xs text-brand-navy flex items-start gap-3 shadow-subtle">
        <ShieldCheck className="w-5 h-5 text-action-teal shrink-0 mt-0.5" />
        <div className="space-y-1">
          <strong className="font-semibold text-sm">Research Core: Decoupled Probabilistic Reasoning & Deterministic Control</strong>
          <p className="text-ink-slate leading-relaxed">
            BizCrew uses GLM-5.3-Flash for natural goal understanding and DAG proposal, but delegates all validation, authorization, tool invocation, tenant isolation, idempotency, and outcome verification to strict deterministic Python code. The AI model is strictly prohibited from approving its own actions.
          </p>
        </div>
      </div>
    </div>
  );
};
