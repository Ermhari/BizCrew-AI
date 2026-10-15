"""Pydantic schemas and models for the BizCrew Voice Interface."""

import uuid
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field


LanguageType = Literal["en", "ta", "thanglish", "auto"]


class TranscriptResult(BaseModel):
    """Result of audio speech-to-text processing."""
    transcript: str
    detected_language: str = "en"
    confidence: float = 0.95
    duration_seconds: float = 0.0
    provider: str = "faster-whisper"
    is_silence: bool = False


class ConversationTurn(BaseModel):
    """A single conversational dialogue turn."""
    turn_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    speaker: Literal["user", "bizcrew"]
    raw_input: str
    normalized_goal: Optional[str] = None
    language: str = "en"
    timestamp: str
    workflow_id: Optional[str] = None
    status: Optional[str] = None
    response_text: Optional[str] = None
    speakable_text: Optional[str] = None
    approval_required: bool = False
    approval_id: Optional[str] = None


class ConversationSession(BaseModel):
    """Multi-turn session state for a user/business conversation."""
    session_id: str
    business_id: str
    user_id: str
    role: str = "owner"
    language_preference: str = "auto"
    active_workflow_id: Optional[str] = None
    active_approval_id: Optional[str] = None
    last_goal_topic: Optional[str] = None
    pending_clarification: Optional[str] = None
    turns: List[ConversationTurn] = Field(default_factory=list)
    created_at_utc: Optional[str] = None
    updated_at_utc: Optional[str] = None


class VoiceTurnRequest(BaseModel):
    """Request model for conversational turn submission."""
    session_id: Optional[str] = None
    text: Optional[str] = None
    language_preference: Optional[str] = None


class VoiceTurnResponse(BaseModel):
    """Standardized response contract for conversational voice turns."""
    session_id: str
    transcript: str
    input_language: str
    response_language: str
    role: str
    workflow_id: Optional[str] = None
    status: str
    text_response: str
    speakable_response: str
    approval_required: bool = False
    approval_id: Optional[str] = None
    verification_status: Optional[str] = None
    audio_base64: Optional[str] = None
    audio_content_type: Optional[str] = "audio/mpeg"
    audio_warning: Optional[str] = None
    warning: Optional[str] = None


class TTSRequest(BaseModel):
    """Request payload to synthesize speech."""
    text: str
    language: Optional[str] = "en"


class TTSResponse(BaseModel):
    """Synthesized speech output model."""
    audio_base64: Optional[str] = None
    content_type: str = "audio/mpeg"
    language: str = "en"
    duration_estimate_seconds: float = 0.0
    is_fallback: bool = False
    warning: Optional[str] = None
    provider: str = "edge-tts"
