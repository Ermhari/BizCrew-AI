"""TTS Package for BizCrew Voice Interface."""

from backend.app.voice.tts.base import BaseTTSProvider
from backend.app.voice.tts.edge_tts_provider import EdgeTTSProvider

__all__ = ["BaseTTSProvider", "EdgeTTSProvider"]
