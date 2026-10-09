import React, { useState } from 'react';
import { 
  Mic, 
  ArrowRight, 
  CheckCircle2, 
  X, 
  Sparkles,
  ExternalLink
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
  const [isTooltipVisible, setIsTooltipVisible] = useState(true);

  const sampleGoal = language === 'ta' 
    ? 'குறைவாக உள்ள பொருட்களை சரிபார்த்து supplier reorder தயார் செய்.' 
    : language === 'thanglish' 
    ? 'Low-stock products check panni supplier reorder ready pannu.' 
    : 'Check low-stock products and prepare a supplier reorder list.';
  const sampleBusiness = 'Sri Lakshmi Stores';

  const handleCircleClick = () => {
    setIsTooltipVisible(false);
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
    onPlanCreated(sampleGoal, 'biz-lakshmi');
  };

  const handleOpenWorkspace = () => {
    setIsWorkspaceOpen(true);
    setIsPopupOpen(false);
  };

  return (
    <>
      {/* Permanent Fixed FAB at bottom-right */}
      <div className="fixed bottom-7 right-7 z-40 flex flex-col items-end">
        {/* Tooltip Bubble: "Touch and speak to give a task" */}
        {isTooltipVisible && !isPopupOpen && !isWorkspaceOpen && (
          <div className="relative mb-2.5 animate-bounce-subtle select-none">
            <div className="bg-white rounded-xl shadow-[0_8px_20px_rgba(0,0,0,0.12)] border border-gray-100 p-2.5 px-3 flex items-start gap-2 max-w-[145px]">
              <span className="text-[11px] font-semibold text-gray-700 leading-snug">
                Touch and speak to give a task
              </span>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setIsTooltipVisible(false);
                }}
                className="text-gray-400 hover:text-gray-700 p-0.5 cursor-pointer"
                title="Dismiss hint"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
            {/* Tooltip downward pointer arrow */}
            <div className="absolute right-7 -bottom-1.5 w-3 h-3 bg-white border-b border-r border-gray-100 rotate-45 transform" />
          </div>
        )}

        {/* Circular Glowing Voice Button */}
        <div className="relative group cursor-pointer" onClick={handleCircleClick}>
          {/* Outer glowing ripple ring */}
          <div className="absolute -inset-2 rounded-full bg-[#a7f3d0]/50 blur-xs animate-pulse pointer-events-none" />
          <div className="absolute -inset-1 rounded-full bg-[#5eead4]/40 pointer-events-none" />

          {/* Main Button */}
          <button
            type="button"
            className="relative w-14 h-14 rounded-full bg-[#0a4d46] hover:bg-[#073d37] text-white shadow-xl flex items-center justify-center transition-all duration-200 group-hover:scale-105 active:scale-95 focus:outline-none"
            aria-label="Touch and speak to give a task"
            title="Touch and speak to give a task"
          >
            <Mic className="w-7 h-7 text-white group-hover:scale-110 transition-transform" />
          </button>
        </div>

        {/* Voice Pop-up / Transcription Modal */}
        {isPopupOpen && (
          <div 
            className="absolute bottom-20 right-0 w-80 sm:w-96 bg-white rounded-2xl border border-gray-100 shadow-2xl p-4 space-y-3 animate-in fade-in slide-in-from-bottom-2 duration-200 z-50"
            role="dialog"
            aria-label="Voice input understanding"
          >
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-[#0a6659] uppercase tracking-wider">
                <Sparkles className="w-3.5 h-3.5 text-emerald-500" />
                <span>
                  {voiceState === 'listening' ? 'Listening...' : voiceState === 'processing' ? 'Understanding...' : 'I understood'}
                </span>
              </div>
              <button 
                onClick={() => setIsPopupOpen(false)}
                className="text-gray-400 hover:text-gray-700 p-0.5 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {voiceState === 'listening' ? (
              <div className="py-3 text-xs text-gray-600 flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-ping" />
                <span>Speak your business goal naturally...</span>
              </div>
            ) : voiceState === 'processing' ? (
              <div className="py-3 text-xs text-gray-600 flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full bg-[#0a6659] animate-spin" />
                <span>Decomposing goal into validated multi-agent tasks...</span>
              </div>
            ) : (
              <>
                <p className="text-sm font-medium text-gray-900 leading-snug">
                  "{sampleGoal}"
                </p>

                <div className="flex items-center justify-between text-xs text-gray-500 pt-2 border-t border-gray-100">
                  <span className="font-semibold text-gray-800">{sampleBusiness}</span>
                  <span className="text-[11px] text-amber-600 font-medium">
                    3 tasks · Approval needed
                  </span>
                </div>

                <div className="flex items-center justify-between gap-2 pt-2">
                  <button
                    onClick={handleOpenWorkspace}
                    className="text-xs text-[#0a6659] font-medium hover:underline flex items-center gap-1 cursor-pointer"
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

      {/* Full Voice Workspace Modal when 'View details' is selected */}
      {isWorkspaceOpen && (
        <div className="fixed inset-0 z-50 bg-[#0e3b3a]/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="w-full max-w-2xl bg-white rounded-3xl border border-gray-100 shadow-2xl p-6 space-y-5 max-h-[90vh] overflow-y-auto animate-in fade-in zoom-in-95 duration-150">
            {/* Header */}
            <div className="flex items-start justify-between pb-3 border-b border-gray-100">
              <div>
                <span className="text-xs font-semibold text-[#0a6659] uppercase tracking-wider">
                  Voice Goal Decomposition · {sampleBusiness}
                </span>
                <h2 className="text-xl font-bold text-gray-900 mt-0.5">
                  "{sampleGoal}"
                </h2>
              </div>
              <button
                onClick={() => setIsWorkspaceOpen(false)}
                className="text-gray-400 hover:text-gray-700 p-1 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Current progress timeline */}
            <div className="space-y-2.5 text-xs">
              <div className="flex items-center gap-2 text-emerald-700 font-medium">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>Understand request — Goal parsed into deterministic typed plan</span>
              </div>
              <div className="flex items-center gap-2 text-emerald-700 font-medium">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>Check inventory — 124 catalog SKUs queried from database</span>
              </div>
              <div className="flex items-center gap-2 text-gray-900 font-semibold">
                <span className="w-4 h-4 rounded-full bg-emerald-100 text-[#0a6659] flex items-center justify-center text-[10px] shrink-0">●</span>
                <span>Identify low-stock products — 12 items below safety threshold</span>
              </div>
              <div className="flex items-center gap-2 text-gray-400">
                <span className="w-4 h-4 rounded-full border border-gray-200 flex items-center justify-center text-[10px] shrink-0">○</span>
                <span>Prepare supplier order — Match pack quantities with Thanjavur Mills Co.</span>
              </div>
              <div className="flex items-center gap-2 text-gray-400">
                <span className="w-4 h-4 rounded-full border border-gray-200 flex items-center justify-center text-[10px] shrink-0">○</span>
                <span>Request owner approval — Consequential action gate (MONEY)</span>
              </div>
            </div>

            {/* What BizCrew is doing box */}
            <div className="p-4 rounded-2xl bg-[#f0fbf6] border border-[#c4e5d2] space-y-2">
              <div className="text-xs font-semibold text-[#0a6659] uppercase tracking-wider">
                What BizCrew is doing right now
              </div>
              <p className="text-xs text-gray-700 leading-relaxed">
                The <strong>Inventory Specialist</strong> is comparing inventory levels against sales velocity for Sri Lakshmi Stores (Chennai) to compute expected run-out days.
              </p>
              <div className="pt-2 flex items-center gap-4 text-xs font-mono">
                <div>
                  <span className="text-gray-500">Products checked: </span>
                  <span className="font-semibold text-gray-900">124</span>
                </div>
                <div>
                  <span className="text-gray-500">Low stock identified: </span>
                  <span className="font-semibold text-amber-600">12</span>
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
                data_scope: 'tenant:sri_lakshmi:inventory',
                verification_method: 'bound_consistency_check',
                execution_time_ms: 820,
                tenant_id: 'biz_lakshmi_01'
              }}
            />

            {/* Footer buttons */}
            <div className="pt-3 border-t border-gray-100 flex items-center justify-between">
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
                  onPlanCreated(sampleGoal, 'biz-lakshmi');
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
