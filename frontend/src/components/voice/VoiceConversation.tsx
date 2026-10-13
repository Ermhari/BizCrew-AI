import React, { useEffect, useRef } from 'react';
import { 
  User, 
  Bot, 
  Volume2, 
  CheckCircle2, 
  AlertCircle, 
  Clock, 
  ShieldAlert,
  Sparkles
} from 'lucide-react';
import { globalAudioPlayer } from './VoiceAudioPlayer';

export interface ConversationTurnItem {
  id: string;
  speaker: 'user' | 'bizcrew';
  text: string;
  speakableText?: string;
  language?: string;
  workflowId?: string | null;
  status?: string | null;
  approvalRequired?: boolean;
  approvalId?: string | null;
  verificationStatus?: string | null;
  audioBase64?: string | null;
  audioContentType?: string | null;
  timestamp: string;
}

interface VoiceConversationProps {
  turns: ConversationTurnItem[];
  onTriggerApproval?: (approvalId: string) => void;
  onOpenWorkflow?: (workflowId: string) => void;
}

export const VoiceConversation: React.FC<VoiceConversationProps> = ({
  turns,
  onTriggerApproval,
  onOpenWorkflow
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight;
    }
  }, [turns]);

  const handlePlayAudio = (turn: ConversationTurnItem) => {
    if (turn.audioBase64) {
      globalAudioPlayer.playBase64Audio(turn.audioBase64, turn.audioContentType || 'audio/mpeg');
    }
  };

  const getLanguageLabel = (lang?: string) => {
    switch (lang?.toLowerCase()) {
      case 'ta':
      case 'tamil':
        return 'தமிழ்';
      case 'thanglish':
        return 'Tamil + English';
      default:
        return 'English';
    }
  };

  return (
    <div 
      ref={containerRef}
      className="flex flex-col gap-3 max-h-72 overflow-y-auto px-1 py-2 scroll-smooth text-xs"
    >
      {turns.length === 0 ? (
        <div className="text-center py-6 text-gray-400">
          <Sparkles className="w-6 h-6 mx-auto mb-1.5 text-gray-300" />
          <p className="font-medium">No conversation history yet</p>
          <p className="text-[11px] mt-0.5">Speak in Tamil, English, or Tamil + English to get started.</p>
        </div>
      ) : (
        turns.map((turn) => {
          const isUser = turn.speaker === 'user';
          return (
            <div
              key={turn.id}
              className={`flex gap-2.5 ${isUser ? 'justify-end' : 'justify-start'}`}
            >
              {!isUser && (
                <div className="w-6 h-6 rounded-full bg-[#0a4d46] text-white flex items-center justify-center shrink-0 mt-0.5 shadow-xs">
                  <Bot className="w-3.5 h-3.5" />
                </div>
              )}

              <div
                className={`max-w-[85%] rounded-2xl p-3 shadow-xs space-y-1.5 ${
                  isUser
                    ? 'bg-[#0a4d46] text-white rounded-br-xs'
                    : 'bg-gray-50 border border-gray-100 text-gray-800 rounded-bl-xs'
                }`}
              >
                {/* Meta header */}
                <div className="flex items-center justify-between gap-2 text-[10px] opacity-75">
                  <span className="font-medium">
                    {isUser ? 'You' : 'BizCrew Assistant'}
                  </span>
                  {turn.language && (
                    <span className={`px-1.5 py-0.2 rounded font-semibold ${
                      isUser ? 'bg-white/20 text-white' : 'bg-gray-200 text-gray-700'
                    }`}>
                      {getLanguageLabel(turn.language)}
                    </span>
                  )}
                </div>

                {/* Turn Text */}
                <p className="leading-relaxed font-normal whitespace-pre-wrap">
                  {turn.text}
                </p>

                {/* Workflow status and controls for BizCrew turns */}
                {!isUser && (
                  <div className="pt-1.5 border-t border-gray-200/60 flex flex-wrap items-center justify-between gap-2">
                    {/* Status badges */}
                    <div className="flex items-center gap-1.5">
                      {turn.status === 'COMPLETED' && (
                        <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-emerald-700 bg-emerald-100/70 px-1.5 py-0.5 rounded">
                          <CheckCircle2 className="w-3 h-3" />
                          Verified
                        </span>
                      )}
                      {turn.status === 'WAITING_APPROVAL' && (
                        <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-amber-700 bg-amber-100 px-1.5 py-0.5 rounded">
                          <ShieldAlert className="w-3 h-3" />
                          Approval Needed
                        </span>
                      )}
                      {turn.status === 'NEEDS_CLARIFICATION' && (
                        <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-blue-700 bg-blue-100 px-1.5 py-0.5 rounded">
                          <Clock className="w-3 h-3" />
                          Clarification
                        </span>
                      )}
                      {turn.status === 'FAILED' && (
                        <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-red-700 bg-red-100 px-1.5 py-0.5 rounded">
                          <AlertCircle className="w-3 h-3" />
                          Failed
                        </span>
                      )}
                    </div>

                    {/* Audio replay button */}
                    {turn.audioBase64 && (
                      <button
                        type="button"
                        onClick={() => handlePlayAudio(turn)}
                        className="inline-flex items-center gap-1 text-[10px] font-medium text-[#0a6659] hover:text-[#073d37] hover:underline cursor-pointer"
                        title="Replay audio"
                      >
                        <Volume2 className="w-3 h-3" />
                        <span>Replay</span>
                      </button>
                    )}
                  </div>
                )}
              </div>

              {isUser && (
                <div className="w-6 h-6 rounded-full bg-gray-200 text-gray-700 flex items-center justify-center shrink-0 mt-0.5 shadow-xs">
                  <User className="w-3.5 h-3.5" />
                </div>
              )}
            </div>
          );
        })
      )}
    </div>
  );
};
