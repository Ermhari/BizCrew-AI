"""BizCrew AI Conversational Voice Interface Package.

Provides a multi-turn, bilingual (Tamil / English / Thanglish) voice and conversational
layer connecting natural user speech to the existing BizCrew deterministic multi-agent core.
"""

from backend.app.voice.service import VoiceService, get_voice_service
from backend.app.voice.models import VoiceTurnRequest, VoiceTurnResponse, ConversationSession

__all__ = ["VoiceService", "get_voice_service", "VoiceTurnRequest", "VoiceTurnResponse", "ConversationSession"]
