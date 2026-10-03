import React, { useState } from 'react';
import { 
  Mic, 
  MicOff, 
  ArrowRight, 
  CheckCircle2, 
  ShieldCheck, 
  Clock, 
  X, 
  Sparkles,
  ExternalLink,
  ChevronDown,
  ChevronRight
} from 'lucide-react';
import { Button } from '../common/Button';
import { TechnicalDisclosure } from '../common/TechnicalDisclosure';

interface VoiceAssistantProps {
  onPlanCreated: (goalText: string, businessId: string) => void;
  language?: 'en' | 'ta' | 'thanglish';
}

export const VoiceAssistant: React.FC<VoiceAssistantProps> = ({
  onPlanCreated,
  language = 'en',
}) => {
  const [voiceState, setVoiceState] = useState<'idle' | 'listening' | 'processing' | 'understood'>('idle');
  const [isPopupOpen, setIsPopupOpen] = useState(false);
  const [isWorkspaceOpen, setIsWorkspaceOpen] = useState(false);

  const sampleGoal = language === 'ta' 
    ? 'குறைவாக உள்ள பொருட்களை சரிபார்த்து supplier reorder தயார் செய்.' 
    : language === 'thanglish' 
    ? 'Low-stock products check panni supplier reorder ready pannu.' 
    : 'Check low-stock products and prepare a supplier reorder list.';
  const sampleBusiness = 'Sri Lakshmi Stores';

  const handleCircleClick = () => {
    if (voiceState === 'idle') {
      setVoiceState('listening');
      setIsPopupOpen(true);
      setTimeout(() => {
        setVoiceState('processing');
        setTimeout(() => {
          setVoiceState('understood');
        }, 1200);
      }, 2000);
    } else {
      setIsPopupOpen(!isPopupOpen);
    }
  };

  const handleCreatePlan = () => {
    setIsPopupOpen(false);
    onPlanCreated(sampleGoal, 'biz-textiles');
  };

  const handleOpenWorkspace = () => {
    setIsWorkspaceOpen(true);
    setIsPopupOpen(false);
  };

  return (
    <>
      {/* 1. Circular BizCrew Voice Button permanently fixed at bottom-right */}
      <div className="fixed bottom-9 right-9 z-40">
        <button
          onClick={handleCircleClick}
          className={`relative w-20 h-20 rounded-full bg-brand-navy text-white shadow-elevated hover:shadow-2xl flex items-center justify-center transition-all duration-300 focus:outline-none focus:ring-4 focus:ring-action-teal/30 group ${
            voiceState === 'listening' ? 'ring-4 ring-action-teal/40 scale-105' : 'hover:scale-105 active:scale-95'
          }`}
          title="BizCrew Voice Assistant (Click to speak or create goal)"
          aria-label="BizCrew Voice Assistant"
        >
          {/* Subtle Breathing / Listening Ripple */}
          {voiceState === 'listening' && (
            <span className="absolute inset-0 rounded-full bg-action-teal/40 animate-ping pointer-events-none" />
          )}

          {/* Logo mark inside circle - Enlarged & Crisp */}
          <svg viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-10 h-10 group-hover:scale-110 transition-transform duration-200">
            <path 
              d="M12 18L24 11M12 18L24 25M24 11V25" 
              stroke="#E8F1EE" 
              strokeWidth="1.8" 
              strokeLinecap="round" 
              strokeLinejoin="round"
              strokeOpacity="0.8"
            />
            <circle cx="12" cy="18" r="4.5" fill="#087F73" />
            <circle cx="12" cy="18" r="2.2" fill="#FFFFFF" />
            <circle cx="24" cy="11" r="3.5" fill="#E8F1EE" />
            <circle cx="24" cy="25" r="3.5" fill="#C89B4C" />
          </svg>

          {/* Micro status indicator */}
          <span className={`absolute top-0.5 right-0.5 w-4.5 h-4.5 rounded-full border-2 border-white shadow-sm ${
            voiceState === 'idle' ? 'bg-status-green' : voiceState === 'listening' ? 'bg-status-amber animate-pulse' : 'bg-action-teal'
          }`} />
        </button>

        {/* 2. Compact Popup above/left when user speaks (Section 11) */}
        {isPopupOpen && (
          <div 
            className="absolute bottom-24 right-0 w-80 sm:w-96 bg-bg-surface rounded-card border border-border-warm shadow-dialog p-4 space-y-3 animate-in fade-in slide-in-from-bottom-2 duration-200"
            role="dialog"
            aria-label="Voice input understanding"
          >
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-action-teal uppercase tracking-wider">
                <Sparkles className="w-3.5 h-3.5" />
                <span>
                  {voiceState === 'listening' ? 'Listening...' : voiceState === 'processing' ? 'Understanding...' : 'I understood'}
                </span>
              </div>
              <button 
                onClick={() => setIsPopupOpen(false)}
                className="text-ink-muted hover:text-ink-charcoal p-0.5"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {voiceState === 'listening' ? (
              <div className="py-2 text-xs text-ink-slate flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-status-amber animate-pulse" />
                <span>Speak your business goal naturally...</span>
              </div>
            ) : voiceState === 'processing' ? (
              <div className="py-2 text-xs text-ink-slate flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-action-teal animate-ping" />
                <span>Decomposing goal into verifiable tasks...</span>
              </div>
            ) : (
              <>
                <p className="text-sm font-medium text-brand-navy leading-snug">
                  "{sampleGoal}"
                </p>

                <div className="flex items-center justify-between text-xs text-ink-slate pt-1 border-t border-border-warm/60">
                  <span className="font-semibold text-brand-navy">{sampleBusiness}</span>
                  <span className="text-[11px] text-status-amber font-medium">
                    3 tasks · Approval needed
                  </span>
                </div>

                <div className="flex items-center justify-between gap-2 pt-1">
                  <button
                    onClick={handleOpenWorkspace}
                    className="text-xs text-action-teal font-medium hover:underline flex items-center gap-1"
                  >
                    <span>View details</span>
                    <ExternalLink className="w-3 h-3" />
                  </button>

                  <Button
                    variant="teal"
                    size="sm"
                    onClick={handleCreatePlan}
                    icon={<ArrowRight className="w-3.5 h-3.5" />}
                    iconPosition="right"
                  >
                    Create plan
                  </Button>
                </div>
              </>
            )}
          </div>
        )}
      </div>

      {/* 3. Full Voice Workspace Modal when 'View details' is selected (Section 11) */}
      {isWorkspaceOpen && (
        <div className="fixed inset-0 z-50 bg-brand-navy/30 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="w-full max-w-2xl bg-bg-surface rounded-dialog border border-border-warm shadow-dialog p-6 space-y-5 max-h-[90vh] overflow-y-auto animate-in fade-in zoom-in-95 duration-150">
            {/* Header */}
            <div className="flex items-start justify-between pb-3 border-b border-border-warm">
              <div>
                <span className="text-xs font-semibold text-action-teal uppercase tracking-wider">
                  Voice Goal Decomposition · {sampleBusiness}
                </span>
                <h2 className="text-xl font-semibold text-brand-navy mt-0.5">
                  "{sampleGoal}"
                </h2>
              </div>
              <button
                onClick={() => setIsWorkspaceOpen(false)}
                className="text-ink-muted hover:text-ink-charcoal p-1"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Current progress timeline */}
            <div className="space-y-2 text-xs">
              <div className="flex items-center gap-2 text-status-green font-medium">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>Understand request — Goal parsed into deterministic typed plan</span>
              </div>
              <div className="flex items-center gap-2 text-status-green font-medium">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>Check inventory — 124 catalog SKUs queried from database</span>
              </div>
              <div className="flex items-center gap-2 text-brand-navy font-semibold">
                <span className="w-4 h-4 rounded-full bg-action-soft text-action-teal flex items-center justify-center text-[10px] shrink-0">●</span>
                <span>Identify low-stock products — 7 items below safety threshold</span>
              </div>
              <div className="flex items-center gap-2 text-ink-muted">
                <span className="w-4 h-4 rounded-full border border-border-warm flex items-center justify-center text-[10px] shrink-0">○</span>
                <span>Prepare reorder list — Match pack quantities with ABC Textiles Ltd.</span>
              </div>
              <div className="flex items-center gap-2 text-ink-muted">
                <span className="w-4 h-4 rounded-full border border-border-warm flex items-center justify-center text-[10px] shrink-0">○</span>
                <span>Request owner approval — Consequential action gate (MONEY)</span>
              </div>
            </div>

            {/* What BizCrew is doing box */}
            <div className="p-4 rounded-card bg-bg-ivory border border-border-warm space-y-2">
              <div className="text-xs font-semibold text-brand-navy uppercase tracking-wider">
                What BizCrew is doing right now
              </div>
              <p className="text-xs text-ink-slate leading-relaxed">
                The <strong>Inventory Specialist</strong> is comparing inventory levels against sales velocity for Hari Textiles (Chennai) to compute expected run-out days.
              </p>
              <div className="pt-2 flex items-center gap-4 text-xs font-mono">
                <div>
                  <span className="text-ink-muted">Products checked: </span>
                  <span className="font-semibold text-brand-navy">124</span>
                </div>
                <div>
                  <span className="text-ink-muted">Low stock identified: </span>
                  <span className="font-semibold text-status-amber">7</span>
                </div>
              </div>
            </div>

            {/* Collapsible Technical Details */}
            <TechnicalDisclosure
              technical={{
                agent: 'inventory_agent',
                capability: 'detect_low_stock',
                action_class: 'read',
                tool: 'postgres_repo.query_inventory',
                data_scope: 'tenant:hari_textiles:inventory',
                verification_method: 'bound_consistency_check',
                execution_time_ms: 820,
                tenant_id: 'biz_hari_textiles_01'
              }}
            />

            {/* Footer buttons */}
            <div className="pt-3 border-t border-border-warm flex items-center justify-between">
              <Button
                variant="secondary"
                size="sm"
                onClick={() => setIsWorkspaceOpen(false)}
              >
                Close
              </Button>
              <Button
                variant="teal"
                size="sm"
                onClick={() => {
                  setIsWorkspaceOpen(false);
                  onPlanCreated(sampleGoal, 'biz-textiles');
                }}
              >
                Execute Plan
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
