import React, { useState, useRef, useEffect } from 'react';
import { Mic, MicOff, Square, AlertCircle, X } from 'lucide-react';

interface VoiceRecorderProps {
  isRecording: boolean;
  onStartRecording: () => void;
  onStopRecording: (audioBlob: Blob) => void;
  onCancelRecording: () => void;
  disabled?: boolean;
}

export const VoiceRecorder: React.FC<VoiceRecorderProps> = ({
  isRecording,
  onStartRecording,
  onStopRecording,
  onCancelRecording,
  disabled = false
}) => {
  const [permissionError, setPermissionError] = useState<string | null>(null);
  const [seconds, setSeconds] = useState(0);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (isRecording) {
      setSeconds(0);
      timerRef.current = setInterval(() => {
        setSeconds((prev) => prev + 1);
      }, 1000);
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [isRecording]);

  const startMediaRecording = async () => {
    setPermissionError(null);
    audioChunksRef.current = [];

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setPermissionError('Microphone audio capture is not supported in this browser.');
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      
      let mimeType = 'audio/webm';
      if (MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) {
        mimeType = 'audio/webm;codecs=opus';
      } else if (MediaRecorder.isTypeSupported('audio/mp4')) {
        mimeType = 'audio/mp4';
      }

      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      recorder.onstop = () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: mimeType });
        audioChunksRef.current = [];
        // Release mic stream
        stream.getTracks().forEach((track) => track.stop());
        onStopRecording(audioBlob);
      };

      recorder.start(100);
      onStartRecording();
    } catch (err: any) {
      console.error('Microphone access denied or failed:', err);
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        setPermissionError('Microphone permission was denied. Please allow microphone access in your browser settings.');
      } else {
        setPermissionError('Unable to access microphone: ' + (err.message || 'Unknown device error'));
      }
    }
  };

  const stopMediaRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
  };

  const cancelRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    audioChunksRef.current = [];
    onCancelRecording();
  };

  const formatTimer = (s: number) => {
    const mins = Math.floor(s / 60);
    const secs = s % 60;
    return `${mins}:${secs < 10 ? '0' : ''}${secs}`;
  };

  return (
    <div className="flex flex-col items-center gap-2">
      {permissionError && (
        <div className="bg-red-50 border border-red-200 text-red-700 text-xs rounded-xl p-2.5 px-3 flex items-start gap-2 max-w-sm mb-1 animate-in fade-in">
          <AlertCircle className="w-4 h-4 shrink-0 text-red-500 mt-0.5" />
          <span className="flex-1 leading-relaxed">{permissionError}</span>
          <button
            onClick={() => setPermissionError(null)}
            className="text-red-400 hover:text-red-700 p-0.5"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {isRecording ? (
        <div className="flex items-center gap-3 bg-emerald-50 border border-emerald-200 rounded-full px-4 py-2 shadow-sm animate-in zoom-in-95">
          {/* Animated wave bars */}
          <div className="flex items-center gap-1 h-5 px-1">
            <span className="w-1 bg-[#0a6659] rounded-full animate-bounce [animation-delay:-0.3s] h-3" />
            <span className="w-1 bg-[#0a6659] rounded-full animate-bounce [animation-delay:-0.15s] h-5" />
            <span className="w-1 bg-[#0a6659] rounded-full animate-bounce [animation-delay:0s] h-4" />
            <span className="w-1 bg-[#0a6659] rounded-full animate-bounce [animation-delay:-0.2s] h-2.5" />
          </div>

          <span className="text-xs font-mono font-semibold text-[#0a6659]">
            {formatTimer(seconds)}
          </span>

          {/* Stop / Complete recording */}
          <button
            type="button"
            onClick={stopMediaRecording}
            className="bg-[#0a4d46] hover:bg-[#073d37] text-white p-2 rounded-full shadow transition-transform active:scale-95"
            title="Stop and process goal"
          >
            <Square className="w-3.5 h-3.5 fill-current" />
          </button>

          {/* Cancel */}
          <button
            type="button"
            onClick={cancelRecording}
            className="text-gray-400 hover:text-gray-600 p-1 rounded-full"
            title="Cancel recording"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      ) : (
        <button
          type="button"
          onClick={startMediaRecording}
          disabled={disabled}
          className="relative w-12 h-12 rounded-full bg-[#0a4d46] hover:bg-[#073d37] disabled:opacity-50 text-white shadow-lg flex items-center justify-center transition-all duration-200 hover:scale-105 active:scale-95"
          aria-label="Start recording voice goal"
          title="Click to speak your business goal"
        >
          <Mic className="w-5 h-5" />
        </button>
      )}
    </div>
  );
};
