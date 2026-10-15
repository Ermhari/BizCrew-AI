"""Abstract Text-To-Speech Provider Base."""

from abc import ABC, abstractmethod
from backend.app.voice.models import TTSResponse


class BaseTTSProvider(ABC):
    """Abstract interface for Text-to-Speech synthesis engines."""

    @abstractmethod
    def synthesize(self, text: str, language: str = "en", raise_on_failure: bool = False) -> TTSResponse:
        """Synthesizes text into audio and returns TTSResponse with base64 audio."""
        pass
