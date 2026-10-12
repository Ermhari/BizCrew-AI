"""STT Provider registry and factory."""

from backend.app.voice.stt.base import BaseSTTProvider
from backend.app.voice.stt.faster_whisper import FasterWhisperSTT

_stt_instance = None


def get_stt_provider() -> BaseSTTProvider:
    global _stt_instance
    if _stt_instance is None:
        _stt_instance = FasterWhisperSTT()
    return _stt_instance
