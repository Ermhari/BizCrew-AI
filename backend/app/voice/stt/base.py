"""Abstract Speech-To-Text Provider Base."""

from abc import ABC, abstractmethod
from backend.app.voice.models import TranscriptResult


class BaseSTTProvider(ABC):
    """Abstract interface for Speech-to-Text transcription engines."""

    @abstractmethod
    def transcribe(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        content_type: str = "audio/wav"
    ) -> TranscriptResult:
        """Transcribes raw audio bytes into text with detected language metadata."""
        pass
