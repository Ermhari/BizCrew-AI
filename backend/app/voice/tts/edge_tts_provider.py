"""Edge-TTS provider supporting Tamil, Indian English, and explicit error handling."""

import asyncio
import base64
import io
from typing import Optional, Dict
from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.voice.models import TTSResponse
from backend.app.voice.tts.base import BaseTTSProvider
from backend.app.voice.exceptions import TTSProcessingError, TTSTimeoutError

logger = get_logger("EdgeTTSProvider")

# Recommended neural voices
VOICE_MAP: Dict[str, str] = {
    "ta": "ta-IN-PallaviNeural",          # Tamil (India)
    "tamil": "ta-IN-PallaviNeural",
    "en": "en-IN-NeerjaNeural",            # English (India)
    "english": "en-IN-NeerjaNeural",
    "thanglish": "ta-IN-PallaviNeural",     # Authentic loanword pronunciation
    "auto": "ta-IN-PallaviNeural"
}


class EdgeTTSProvider(BaseTTSProvider):
    """Microsoft Edge TTS synthesis provider with strict failure transparency."""

    def __init__(self, default_voice: Optional[str] = None, timeout: Optional[float] = None):
        self.default_voice = default_voice
        self.timeout = timeout or float(getattr(settings, "VOICE_TTS_TIMEOUT", 5.0))

    def _select_voice(self, language: str) -> str:
        lang_key = (language or "en").lower().strip()
        if self.default_voice:
            return self.default_voice
        return VOICE_MAP.get(lang_key, "en-IN-NeerjaNeural")

    async def _synthesize_async(self, text: str, voice: str) -> bytes:
        import edge_tts
        communicate = edge_tts.Communicate(text, voice)
        audio_stream = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_stream.write(chunk["data"])
        return audio_stream.getvalue()

    def synthesize(self, text: str, language: str = "en", raise_on_failure: bool = False) -> TTSResponse:
        """Synthesizes text into genuine neural MP3 speech bytes.
        
        Never generates deceptive chime WAV files to mask TTS outages.
        """
        if not text or not text.strip():
            raise TTSProcessingError("Cannot synthesize empty text prompt.")

        cleaned_text = text.strip()
        voice = self._select_voice(language)
        word_count = len(cleaned_text.split())
        est_duration = round(max(0.5, word_count * 0.35), 2)

        try:
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                audio_bytes = executor.submit(
                    lambda: asyncio.run(self._synthesize_async(cleaned_text, voice))
                ).result(timeout=self.timeout)

            if not audio_bytes or len(audio_bytes) < 64:
                raise TTSProcessingError("EdgeTTS produced an empty or truncated audio stream.")

            audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
            return TTSResponse(
                audio_base64=audio_b64,
                content_type="audio/mpeg",
                language=language,
                duration_estimate_seconds=est_duration,
                is_fallback=False,
                warning=None,
                provider="edge-tts"
            )

        except concurrent.futures.TimeoutError:
            msg = f"EdgeTTS cloud synthesis timed out after {self.timeout}s."
            logger.warning(msg)
            if raise_on_failure:
                raise TTSTimeoutError(msg)
            return TTSResponse(
                audio_base64=None,
                content_type="",
                language=language,
                duration_estimate_seconds=est_duration,
                is_fallback=True,
                warning="Speech audio generation timed out. Text response displayed.",
                provider="edge-tts"
            )

        except Exception as e:
            msg = f"EdgeTTS synthesis failed: {str(e)}"
            logger.warning(msg)
            if raise_on_failure:
                raise TTSProcessingError(msg)
            return TTSResponse(
                audio_base64=None,
                content_type="",
                language=language,
                duration_estimate_seconds=est_duration,
                is_fallback=True,
                warning=f"Speech audio generation unavailable ({str(e)}). Text response displayed.",
                provider="edge-tts"
            )
