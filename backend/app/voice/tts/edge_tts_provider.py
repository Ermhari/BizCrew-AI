"""Edge-TTS provider supporting Tamil, Indian English, and graceful offline fallback."""

import asyncio
import base64
import io
import math
import struct
import wave
from typing import Optional, Dict
from backend.app.core.logging import get_logger
from backend.app.voice.models import TTSResponse
from backend.app.voice.tts.base import BaseTTSProvider
from backend.app.voice.exceptions import TTSProcessingError

logger = get_logger("EdgeTTSProvider")

# Recommended neural voices
VOICE_MAP: Dict[str, str] = {
    "ta": "ta-IN-PallaviNeural",       # Tamil (India)
    "tamil": "ta-IN-PallaviNeural",
    "en": "en-IN-NeerjaNeural",         # English (India)
    "english": "en-IN-NeerjaNeural",
    "thanglish": "ta-IN-PallaviNeural",  # Pallavi neural voice authentically pronounces Tamil & English loanwords
    "auto": "ta-IN-PallaviNeural"
}


class EdgeTTSProvider(BaseTTSProvider):
    """Microsoft Edge TTS synthesis provider with graceful offline audio fallback."""

    def __init__(self, default_voice: Optional[str] = None):
        self.default_voice = default_voice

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

    def _generate_synthetic_fallback_wav(self, duration_seconds: float = 1.0) -> bytes:
        """Generates a brief valid silent/soft chime WAV for offline/test environments."""
        sample_rate = 16000
        num_frames = int(sample_rate * max(0.5, duration_seconds))
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            # Create a very gentle 440Hz notification tone fade
            frames = bytearray()
            for i in range(num_frames):
                if i < sample_rate * 0.15:
                    val = int(1200 * math.sin(2 * math.pi * 440 * (i / sample_rate)) * (1 - i / (sample_rate * 0.15)))
                else:
                    val = 0
                frames.extend(struct.pack("<h", val))
            wf.writeframes(bytes(frames))
        return buffer.getvalue()

    def synthesize(self, text: str, language: str = "en") -> TTSResponse:
        if not text or not text.strip():
            raise TTSProcessingError("Cannot synthesize empty text prompt.")

        cleaned_text = text.strip()
        voice = self._select_voice(language)
        audio_bytes = b""
        content_type = "audio/mpeg"

        # Try live Edge TTS with a bounded 2.5 second timeout
        try:
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                audio_bytes = executor.submit(
                    lambda: asyncio.run(self._synthesize_async(cleaned_text, voice))
                ).result(timeout=2.5)

        except Exception as e:
            logger.warning(
                f"Live EdgeTTS synthesis failed or timed out ({e}). "
                "Using synthetic audio response adapter."
            )
            # Fallback to local audio synthesizer
            word_count = len(cleaned_text.split())
            est_duration = max(1.0, word_count * 0.35)
            audio_bytes = self._generate_synthetic_fallback_wav(duration_seconds=min(est_duration, 4.0))
            content_type = "audio/wav"

        if not audio_bytes:
            raise TTSProcessingError("TTS engine produced zero audio bytes.")

        audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
        est_duration = round(len(cleaned_text.split()) * 0.35, 2)

        return TTSResponse(
            audio_base64=audio_b64,
            content_type=content_type,
            language=language,
            duration_estimate_seconds=est_duration
        )
