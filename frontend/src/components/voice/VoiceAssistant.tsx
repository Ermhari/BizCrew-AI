import React, { useState, useRef, useEffect } from 'react';
import { 
  Mic, 
  ArrowRight, 
  CheckCircle2, 
  X, 
  Sparkles,
  ExternalLink,
  Volume2,
  VolumeX,
  Square,
  Globe,
  Send,
  ShieldAlert,
  AlertCircle
} from 'lucide-react';
import { Button } from '../common/Button';
import { VoiceRecorder } from './VoiceRecorder';
import { VoiceConversation, ConversationTurnItem } from './VoiceConversation';
import { globalAudioPlayer } from './VoiceAudioPlayer';

export type VoiceState = 
  | 'idle' 
  | 'listening' 
  | 'uploading' 
  | 'transcribing' 
  | 'understanding' 
  | 'planning' 
  | 'waiting_approval' 
  | 'executing' 
  | 'verifying' 
  | 'speaking' 
  | 'complete' 
  | 'error';

interface VoiceAssistantProps {
  onPlanCreated?: (goalText: string, businessId: string) => void;
  language?: 'en' | 'ta' | 'thanglish' | 'auto';
  businessName?: string;
  businessId?: string;
}

export const VoiceAssistant: React.FC<VoiceAssistantProps> = ({
  onPlanCreated,
  language = 'thanglish',
  businessName = 'Sri Lakshmi Stores',
  businessId = '00000000-0000-0000-0000-000000000001',
}) => {
  const [voiceState, setVoiceState] = useState<VoiceState>('idle');
  const [isPopupOpen, setIsPopupOpen] = useState(false);
  const [isWorkspaceOpen, setIsWorkspaceOpen] = useState(false);
  const [isTooltipVisible, setIsTooltipVisible] = useState(true);
  
  // Session & conversation state (default to Tamil + English conversational mode)
  const [sessionId, setSessionId] = useState<string>(() => 'sess-' + Math.random().toString(36).substring(2, 9));
  const [langPreference, setLangPreference] = useState<'auto' | 'en' | 'ta' | 'thanglish'>(language || 'thanglish');
  const [conversationTurns, setConversationTurns] = useState<ConversationTurnItem[]>([]);
  
  // Active turn info
  const [latestTranscript, setLatestTranscript] = useState<string>('');
  const [latestResponse, setLatestResponse] = useState<string>('');
  const [latestStatus, setLatestStatus] = useState<string>('idle');
  const [activeWorkflowId, setActiveWorkflowId] = useState<string | null>(null);
  const [activeApprovalId, setActiveApprovalId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Text input fall-back
  const [typedInput, setTypedInput] = useState<string>('');
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);

  // Sync prop changes
  useEffect(() => {
    if (language) setLangPreference(language);
  }, [language]);

  const handleCircleClick = () => {
    setIsTooltipVisible(false);
    setIsPopupOpen(!isPopupOpen);
  };

  const handleStopSpeaking = () => {
    globalAudioPlayer.stopAudio();
    setIsPlayingAudio(false);
    if (voiceState === 'speaking') {
      setVoiceState('complete');
    }
  };

  // Process text or audio turn through real backend API
  const submitTurn = async (audioBlob?: Blob, textInput?: string) => {
    if (!audioBlob && (!textInput || !textInput.trim())) return;

    // Barge-in: stop any currently playing TTS immediately
    globalAudioPlayer.stopAudio();
    setIsPlayingAudio(false);

    setVoiceState(audioBlob ? 'uploading' : 'understanding');
    setErrorMessage(null);

    const formData = new FormData();
    formData.append('session_id', sessionId);
    formData.append('language_preference', langPreference);

    let userText = textInput?.trim() || '';
    if (audioBlob) {
      formData.append('audio_file', audioBlob, 'mic_recording.webm');
    } else {
      formData.append('text', userText);
    }

    // Add tentative user turn to UI history
    if (userText) {
      const tentativeTurn: ConversationTurnItem = {
        id: 'turn-u-' + Date.now(),
        speaker: 'user',
        text: userText,
        language: langPreference === 'auto' ? undefined : langPreference,
        timestamp: new Date().toLocaleTimeString()
      };
      setConversationTurns((prev) => [...prev, tentativeTurn]);
    }

    try {
      if (audioBlob) {
        setVoiceState('transcribing');
      }

      const res = await fetch('/voice/turn', {
        method: 'POST',
        headers: {
          'X-Business-ID': businessId,
          'X-User-ID': '00000000-0000-0000-0000-000000000002',
          'X-User-Email': 'operator@bizcrew.local'
        },
        body: formData
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || `Server returned error status ${res.status}`);
      }

      const turnData = await res.json();
      setLatestTranscript(turnData.transcript || userText);
      setLatestResponse(turnData.text_response || turnData.speakable_response);
      setLatestStatus(turnData.status);
      setActiveWorkflowId(turnData.workflow_id || null);
      setActiveApprovalId(turnData.approval_id || null);

      // If user submitted audio without text, add user turn to conversation history
      if (!userText && turnData.transcript) {
        const userTurn: ConversationTurnItem = {
          id: 'turn-u-' + Date.now(),
          speaker: 'user',
          text: turnData.transcript,
          language: turnData.input_language,
          timestamp: new Date().toLocaleTimeString()
        };
        setConversationTurns((prev) => [...prev, userTurn]);
      }

      // Add BizCrew assistant turn to history
      const botTurn: ConversationTurnItem = {
        id: 'turn-b-' + Date.now(),
        speaker: 'bizcrew',
        text: turnData.text_response,
        speakableText: turnData.speakable_response,
        language: turnData.response_language,
        workflowId: turnData.workflow_id,
        status: turnData.status,
        approvalRequired: turnData.approval_required,
        approvalId: turnData.approval_id,
        verificationStatus: turnData.verification_status,
        audioBase64: turnData.audio_base64,
        audioContentType: turnData.audio_content_type,
        timestamp: new Date().toLocaleTimeString()
      };
      setConversationTurns((prev) => [...prev, botTurn]);

      // Handle speech playback if audio exists
      if (turnData.audio_base64) {
        setVoiceState('speaking');
        setIsPlayingAudio(true);
        globalAudioPlayer.playBase64Audio(
          turnData.audio_base64,
          turnData.audio_content_type || 'audio/mpeg',
          () => {
            setIsPlayingAudio(false);
            setVoiceState(turnData.status === 'WAITING_APPROVAL' ? 'waiting_approval' : 'complete');
          }
        );
      } else {
        setVoiceState(turnData.status === 'WAITING_APPROVAL' ? 'waiting_approval' : 'complete');
      }

      // Notify parent app of new workflow creation if needed
      if (turnData.workflow_id && onPlanCreated) {
        onPlanCreated(turnData.transcript || userText, businessId);
      }
    } catch (err: any) {
      console.error('Turn submission failed:', err);
      setErrorMessage(err.message || 'Failed to process voice turn.');
      setVoiceState('error');
    }
  };

  const handleApproveTurnAction = () => {
    // Owner speaks approval command
    submitTurn(undefined, 'Approve it');
  };

  const handleOpenWorkspace = () => {
    setIsWorkspaceOpen(true);
    setIsPopupOpen(false);
  };

  const getStateBadge = () => {
    switch (voiceState) {
      case 'listening':
        return { label: 'Listening...', color: 'text-emerald-600', pulse: true };
      case 'uploading':
        return { label: 'Working...', color: 'text-teal-600', pulse: true };
      case 'transcribing':
        return { label: 'Purinjukittu irukken...', color: 'text-teal-600', pulse: true };
      case 'understanding':
        return { label: 'Purinjukittu irukken...', color: 'text-[#0a6659]', pulse: true };
      case 'planning':
        return { label: 'Check pannuren...', color: 'text-[#0a6659]', pulse: true };
      case 'executing':
        return { label: 'Working...', color: 'text-[#0a6659]', pulse: true };
      case 'verifying':
        return { label: 'Result verify panniyachu', color: 'text-emerald-700', pulse: false };
      case 'waiting_approval':
        return { label: 'Approval thevai', color: 'text-amber-600', pulse: false };
      case 'speaking':
        return { label: 'Speaking...', color: 'text-emerald-700', pulse: true };
      case 'complete':
        return { label: 'Done', color: 'text-emerald-700', pulse: false };
      case 'error':
        return { label: 'Error', color: 'text-red-600', pulse: false };
      default:
        return { label: 'BizCrew Voice', color: 'text-gray-700', pulse: false };
    }
  };

  const stateBadge = getStateBadge();

  return (
    <>
      {/* Permanent Fixed FAB at bottom-right */}
      <div className="fixed bottom-7 right-7 z-40 flex flex-col items-end">
        {/* Tooltip Bubble */}
        {isTooltipVisible && !isPopupOpen && !isWorkspaceOpen && (
          <div className="relative mb-2.5 animate-bounce-subtle select-none">
            <div className="bg-white rounded-xl shadow-[0_8px_20px_rgba(0,0,0,0.12)] border border-gray-100 p-2.5 px-3 flex items-start gap-2 max-w-[150px]">
              <span className="text-[11px] font-semibold text-gray-700 leading-snug">
                Touch and speak in Tamil, English, or Tamil + English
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
            <div className="absolute right-7 -bottom-1.5 w-3 h-3 bg-white border-b border-r border-gray-100 rotate-45 transform" />
          </div>
        )}

        {/* Circular Voice Button */}
        <div className="relative group cursor-pointer" onClick={handleCircleClick}>
          {isPlayingAudio && (
            <div className="absolute -inset-3 rounded-full bg-emerald-400/40 blur-sm animate-ping pointer-events-none" />
          )}
          <div className="absolute -inset-1 rounded-full bg-[#5eead4]/40 pointer-events-none" />

          <button
            type="button"
            className={`relative w-14 h-14 rounded-full text-white shadow-xl flex items-center justify-center transition-all duration-200 group-hover:scale-105 active:scale-95 focus:outline-none ${
              isPlayingAudio ? 'bg-emerald-700' : 'bg-[#0a4d46] hover:bg-[#073d37]'
            }`}
            aria-label="BizCrew Voice Interface"
            title="Open BizCrew Voice Interface"
          >
            {isPlayingAudio ? (
              <Volume2 className="w-6 h-6 animate-pulse" />
            ) : (
              <Mic className="w-6 h-6" />
            )}
          </button>
        </div>

        {/* Voice Pop-up Window */}
        {isPopupOpen && (
          <div 
            className="absolute bottom-20 right-0 w-84 sm:w-96 bg-white rounded-3xl border border-gray-100 shadow-2xl p-4 space-y-3 animate-in fade-in slide-in-from-bottom-2 duration-200 z-50 flex flex-col"
            role="dialog"
            aria-label="Voice conversational assistant"
          >
            {/* Header: Status and Language Selection */}
            <div className="flex items-center justify-between pb-2 border-b border-gray-100">
              <div className="flex items-center gap-1.5 text-xs font-semibold">
                <Sparkles className="w-3.5 h-3.5 text-emerald-500" />
                <span className={stateBadge.color}>{stateBadge.label}</span>
                {stateBadge.pulse && (
                  <span className="w-2 h-2 rounded-full bg-emerald-500 animate-ping" />
                )}
              </div>

              <div className="flex items-center gap-2">
                {/* Language preference selector */}
                <div className="flex items-center gap-1 bg-gray-50 border border-gray-200 rounded-lg px-2 py-0.5 text-[11px]">
                  <Globe className="w-3 h-3 text-gray-500" />
                  <select
                    value={langPreference}
                    onChange={(e) => setLangPreference(e.target.value as any)}
                    className="bg-transparent border-none focus:outline-none text-gray-700 font-medium cursor-pointer"
                    title="Spoken language preference"
                  >
                    <option value="thanglish">Tamil + English</option>
                    <option value="auto">Auto</option>
                    <option value="ta">Tamil</option>
                    <option value="en">English</option>
                  </select>
                </div>

                <button 
                  onClick={() => setIsPopupOpen(false)}
                  className="text-gray-400 hover:text-gray-700 p-0.5 cursor-pointer"
                  title="Close popup"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* Error banner if any */}
            {errorMessage && (
              <div className="bg-red-50 border border-red-200 text-red-700 text-xs rounded-xl p-2.5 flex items-start gap-2">
                <AlertCircle className="w-4 h-4 text-red-500 shrink-0 mt-0.2" />
                <span className="flex-1 leading-snug">{errorMessage}</span>
                <button onClick={() => setErrorMessage(null)} className="text-red-400 hover:text-red-700">
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
            )}

            {/* Conversation turns list */}
            <VoiceConversation 
              turns={conversationTurns} 
              onTriggerApproval={handleApproveTurnAction}
              onOpenWorkflow={handleOpenWorkspace}
            />

            {/* Pending Approval Banner if WAITING_APPROVAL */}
            {activeApprovalId && (
              <div className="bg-amber-50 border border-amber-200 rounded-2xl p-3 space-y-2 text-xs animate-in zoom-in-95">
                <div className="flex items-center justify-between text-amber-800 font-semibold">
                  <span className="flex items-center gap-1.5">
                    <ShieldAlert className="w-4 h-4 text-amber-600" />
                    Consequential Action Approval Required
                  </span>
                </div>
                <p className="text-gray-700 text-[11px] leading-relaxed">
                  This action involves finances, messages, or database modifications. Say <strong>"Approve it"</strong> or press Approve to confirm.
                </p>
                <div className="flex items-center justify-end gap-2 pt-1">
                  <Button
                    variant="teal"
                    size="sm"
                    onClick={handleApproveTurnAction}
                  >
                    Approve Action
                  </Button>
                </div>
              </div>
            )}

            {/* Spoken audio controller (Stop Speaking / Barge-in) */}
            {isPlayingAudio && (
              <div className="flex items-center justify-between bg-emerald-50 border border-emerald-200 rounded-xl px-3 py-1.5 text-xs">
                <div className="flex items-center gap-2 text-emerald-800">
                  <Volume2 className="w-4 h-4 animate-pulse text-emerald-600" />
                  <span className="font-medium text-[11px]">Speaking response...</span>
                </div>
                <button
                  onClick={handleStopSpeaking}
                  className="flex items-center gap-1 text-[11px] font-semibold text-emerald-800 bg-white border border-emerald-300 hover:bg-emerald-100 rounded-lg px-2 py-0.5 shadow-xs cursor-pointer"
                  title="Stop speaking"
                >
                  <Square className="w-3 h-3 fill-current text-emerald-700" />
                  <span>Stop</span>
                </button>
              </div>
            )}

            {/* Voice Recording Control */}
            <div className="pt-2 border-t border-gray-100 flex flex-col items-center gap-2.5">
              <VoiceRecorder
                isRecording={voiceState === 'listening'}
                onStartRecording={() => setVoiceState('listening')}
                onStopRecording={(blob) => submitTurn(blob)}
                onCancelRecording={() => setVoiceState('idle')}
                disabled={voiceState === 'uploading' || voiceState === 'transcribing' || voiceState === 'understanding'}
              />

              {/* Text fallback input */}
              <div className="w-full flex items-center gap-1.5 bg-gray-50 border border-gray-200 rounded-xl px-2.5 py-1.5 focus-within:border-[#0a6659] focus-within:bg-white transition-colors">
                <input
                  type="text"
                  value={typedInput}
                  onChange={(e) => setTypedInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && typedInput.trim()) {
                      submitTurn(undefined, typedInput);
                      setTypedInput('');
                    }
                  }}
                  placeholder="Or type in Tamil, English, or Tamil + English..."
                  className="flex-1 bg-transparent text-xs text-gray-800 placeholder-gray-400 focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => {
                    if (typedInput.trim()) {
                      submitTurn(undefined, typedInput);
                      setTypedInput('');
                    }
                  }}
                  disabled={!typedInput.trim()}
                  className="text-[#0a6659] disabled:opacity-30 hover:text-[#073d37] p-1 cursor-pointer"
                  title="Send message"
                >
                  <Send className="w-3.5 h-3.5" />
                </button>
              </div>

              {/* View full workspace details link */}
              {activeWorkflowId && (
                <button
                  onClick={handleOpenWorkspace}
                  className="text-[11px] text-[#0a6659] font-medium hover:underline flex items-center gap-1 self-start cursor-pointer"
                >
                  <span>Inspect active workflow</span>
                  <ExternalLink className="w-3 h-3" />
                </button>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Full Voice Workspace Modal when 'Inspect active workflow' is selected */}
      {isWorkspaceOpen && (
        <div className="fixed inset-0 z-50 bg-[#0e3b3a]/40 backdrop-blur-xs flex items-center justify-center p-4 animate-in fade-in duration-150">
          <div className="w-full max-w-2xl bg-white rounded-3xl border border-gray-100 shadow-2xl p-6 space-y-4 max-h-[90vh] overflow-y-auto">
            {/* Header */}
            <div className="flex items-start justify-between pb-3 border-b border-gray-100">
              <div>
                <span className="text-xs font-semibold text-[#0a6659] uppercase tracking-wider">
                  Real Voice Workflow Inspection · {businessName}
                </span>
                <h2 className="text-lg font-bold text-gray-900 mt-0.5">
                  "{latestTranscript || 'Current Active Goal'}"
                </h2>
              </div>
              <button
                onClick={() => setIsWorkspaceOpen(false)}
                className="text-gray-400 hover:text-gray-700 p-1 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Conversation History */}
            <div className="space-y-2">
              <h3 className="text-xs font-semibold text-gray-700">Conversational Dialogue Turns</h3>
              <VoiceConversation turns={conversationTurns} onTriggerApproval={handleApproveTurnAction} />
            </div>

            {/* Real Workflow Status Box */}
            <div className="p-4 rounded-2xl bg-[#f0fbf6] border border-[#c4e5d2] space-y-2 text-xs">
              <div className="font-semibold text-[#0a6659] uppercase tracking-wider flex items-center justify-between">
                <span>Deterministic Execution Status</span>
                <span className="font-mono bg-white px-2 py-0.5 rounded border border-[#c4e5d2]">
                  {latestStatus}
                </span>
              </div>
              <p className="text-gray-700 leading-relaxed">
                {latestResponse || 'Active workflow is running across the 6-agent workforce.'}
              </p>
              {activeWorkflowId && (
                <div className="pt-1 text-[11px] font-mono text-gray-500">
                  Workflow ID: <span className="text-gray-900 font-semibold">{activeWorkflowId}</span>
                </div>
              )}
            </div>

            {/* Footer */}
            <div className="pt-3 border-t border-gray-100 flex items-center justify-between">
              <Button
                variant="secondary"
                size="sm"
                onClick={() => setIsWorkspaceOpen(false)}
              >
                Close
              </Button>
              {activeApprovalId && (
                <Button
                  variant="teal"
                  size="sm"
                  onClick={() => {
                    handleApproveTurnAction();
                    setIsWorkspaceOpen(false);
                  }}
                >
                  Approve Execution
                </Button>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
};
