"""Faster-Whisper STT Provider with explicit error classification and cleanup."""

import os
import wave
import concurrent.futures
from typing import Optional
from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.voice.stt.base import BaseSTTProvider
from backend.app.voice.models import TranscriptResult
from backend.app.voice.audio import save_ephemeral_audio, cleanup_ephemeral_audio, validate_audio_payload
from backend.app.voice.exceptions import (
    STTProcessingError,
    STTModelUnavailableError,
    STTTimeoutError,
    AudioValidationError,
    EmptyAudioError
)

logger = get_logger("FasterWhisperSTT")

# Compatibility shim for PyAV >= 12 where metadata_errors was removed
try:
    import av
    _orig_av_open = av.open
    def _patched_av_open(*args, **kwargs):
        kwargs.pop("metadata_errors", None)
        return _orig_av_open(*args, **kwargs)
    av.open = _patched_av_open
except Exception:
    pass


class FasterWhisperSTT(BaseSTTProvider):
    """Faster-Whisper local speech-to-text implementation with strict error contracts."""

    def __init__(self, model_size: Optional[str] = None):
        self.model_size = model_size or getattr(settings, "VOICE_STT_MODEL", "base")
        self._model = None
        self._is_available = None
        self._model_cls = None
        self._init_engine()

    def _init_engine(self) -> None:
        try:
            from faster_whisper import WhisperModel
            self._model_cls = WhisperModel
            self._is_available = True
            logger.info(f"FasterWhisper STT engine module available for model '{self.model_size}'.")
        except Exception as e:
            self._is_available = False
            logger.warning(f"FasterWhisper module could not be imported: {e}")

    def _get_model(self):
        if not self._is_available or self._model_cls is None:
            raise STTModelUnavailableError("FasterWhisper speech engine is not installed or available.")

        if self._model is None:
            try:
                # First try local cached weights only (fast)
                try:
                    self._model = self._model_cls(
                        self.model_size,
                        device="cpu",
                        compute_type="int8",
                        local_files_only=True
                    )
                except Exception:
                    # Bounded timeout for downloading / initial load (5.0s)
                    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                        fut = ex.submit(
                            lambda: self._model_cls(self.model_size, device="cpu", compute_type="int8")
                        )
                        self._model = fut.result(timeout=5.0)
            except concurrent.futures.TimeoutError:
                raise STTTimeoutError(f"STT model initialization timed out for model '{self.model_size}'.")
            except Exception as e:
                raise STTModelUnavailableError(f"Failed to load FasterWhisper model '{self.model_size}': {str(e)}")

        return self._model

    def transcribe(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        content_type: str = "audio/wav"
    ) -> TranscriptResult:
        """Transcribes audio bytes with explicit distinction between silence, errors, and text."""
        validate_audio_payload(audio_bytes, filename=filename, content_type=content_type)

        suffix = os.path.splitext(filename)[1] if filename else ".wav"
        temp_path = save_ephemeral_audio(audio_bytes, suffix=suffix)

        try:
            model = self._get_model()

            # Execute transcription with a bounded 10.0-second timeout
            def _run_transcribe():
                segments, info = model.transcribe(
                    temp_path,
                    beam_size=5,
                    language=None,  # Auto-detect language (ta, en, etc.)
                    vad_filter=True
                )
                text = " ".join([seg.text.strip() for seg in segments]).strip()
                detected_lang = info.language or "en"
                duration = getattr(info, "duration", 0.0)
                confidence = float(getattr(info, "language_probability", 0.95))
                return text, detected_lang, duration, confidence

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                fut = ex.submit(_run_transcribe)
                try:
                    text, detected_lang, duration, confidence = fut.result(timeout=10.0)
                except concurrent.futures.TimeoutError:
                    raise STTTimeoutError("Speech transcription timed out (10s threshold).")
                except Exception as te:
                    raise STTProcessingError(f"Model transcription failed: {str(te)}")

            is_silence = not bool(text)
            return TranscriptResult(
                transcript=text,
                detected_language=detected_lang,
                confidence=confidence,
                duration_seconds=duration,
                provider="faster-whisper",
                is_silence=is_silence
            )
        finally:
            cleanup_ephemeral_audio(temp_path)
