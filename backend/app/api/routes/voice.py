"""FastAPI router for BizCrew Conversational Voice Interface."""

from typing import Optional
from fastapi import (
    APIRouter,
    Depends,
    UploadFile,
    File,
    Form,
    HTTPException,
    status
)
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_tenant_context
from backend.app.core.tenant import TenantContext
from backend.app.core.logging import get_logger

from backend.app.voice.models import (
    VoiceTurnRequest,
    VoiceTurnResponse,
    TranscriptResult,
    TTSRequest,
    TTSResponse
)
from backend.app.voice.service import get_voice_service
from backend.app.voice.exceptions import (
    AudioValidationError,
    STTProcessingError,
    TTSProcessingError,
    UnauthorizedVoiceApprovalError,
    VoiceError
)

logger = get_logger("VoiceRoutes")
router = APIRouter(prefix="/voice", tags=["Voice"])


@router.post("/turn", response_model=VoiceTurnResponse)
async def process_voice_turn(
    audio_file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    session_id: Optional[str] = Form(None),
    language_preference: Optional[str] = Form(None),
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    """Processes a conversational voice or text turn through the BizCrew core."""
    voice_service = get_voice_service()

    input_text = ""
    audio_duration = 0.0

    # 1. Handle Audio Upload
    if audio_file:
        try:
            audio_bytes = await audio_file.read()
            filename = audio_file.filename or "audio.wav"
            content_type = audio_file.content_type or "audio/wav"

            transcript_res = voice_service.transcribe_audio(
                audio_bytes=audio_bytes,
                filename=filename,
                content_type=content_type
            )
            input_text = transcript_res.transcript
            audio_duration = transcript_res.duration_seconds

            # If user spoke silence or whisper produced empty transcript
            if not input_text and text:
                input_text = text
        except AudioValidationError as ave:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ave))
        except STTProcessingError as spe:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(spe))

    # 2. Fall back to Form text or empty check
    elif text:
        input_text = text

    if not input_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No speech audio or text provided for conversational turn."
        )

    # 3. Process turn through VoiceService
    try:
        response = voice_service.process_turn(
            input_text=input_text,
            session_id=session_id,
            language_preference=language_preference,
            tenant=tenant,
            db=db,
            raw_audio_duration=audio_duration
        )
        return response
    except UnauthorizedVoiceApprovalError as uve:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(uve))
    except VoiceError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        logger.error(f"Voice turn processing error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Conversational voice processing failed: {str(e)}"
        )


@router.post("/turn/text", response_model=VoiceTurnResponse)
def process_voice_turn_json(
    payload: VoiceTurnRequest,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db)
):
    """Convenience JSON endpoint for text-based turns in the conversational voice workflow."""
    if not payload.text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Text field cannot be empty.")

    voice_service = get_voice_service()
    try:
        return voice_service.process_turn(
            input_text=payload.text,
            session_id=payload.session_id,
            language_preference=payload.language_preference,
            tenant=tenant,
            db=db
        )
    except UnauthorizedVoiceApprovalError as uve:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(uve))
    except Exception as e:
        logger.error(f"Text voice turn error: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/transcribe", response_model=TranscriptResult)
async def transcribe_only(
    audio_file: UploadFile = File(...)
):
    """Transcribes an uploaded audio file without executing workflows."""
    voice_service = get_voice_service()
    try:
        audio_bytes = await audio_file.read()
        return voice_service.transcribe_audio(
            audio_bytes=audio_bytes,
            filename=audio_file.filename or "audio.wav",
            content_type=audio_file.content_type or "audio/wav"
        )
    except AudioValidationError as ave:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ave))
    except STTProcessingError as spe:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(spe))


@router.post("/speak", response_model=TTSResponse)
def synthesize_only(
    payload: TTSRequest
):
    """Synthesizes text into speech audio without workflow execution."""
    voice_service = get_voice_service()
    try:
        return voice_service.synthesize_speech(payload.text, language=payload.language or "en")
    except TTSProcessingError as tpe:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(tpe))


@router.get("/session/{session_id}")
def get_session_state(
    session_id: str,
    tenant: TenantContext = Depends(get_tenant_context)
):
    """Retrieves session state scoped to the authenticated tenant."""
    voice_service = get_voice_service()
    sess = voice_service.conv_mgr.get_session(str(tenant.business_id), session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    return sess


@router.delete("/session/{session_id}")
def clear_session_state(
    session_id: str,
    tenant: TenantContext = Depends(get_tenant_context)
):
    """Clears conversation session state."""
    voice_service = get_voice_service()
    success = voice_service.conv_mgr.clear_session(str(tenant.business_id), session_id)
    return {"session_id": session_id, "cleared": success}


@router.get("/agent")
def get_voice_agent_metadata():
    """Returns Voice Agent (Agent 7) runtime metadata and registration contract."""
    from backend.app.registries.runtime_registry import get_runtime_registry
    registry = get_runtime_registry()
    agent_def = registry.get_agent("voice_agent")
    if not agent_def:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Voice Agent is not registered in runtime registry."
        )
    return {
        "agent_id": agent_def.agent_id,
        "name": agent_def.name,
        "description": agent_def.description,
        "layer": agent_def.layer,
        "capabilities": agent_def.capabilities,
        "registry_version": agent_def.registry_version,
        "registered_agents_count": len(registry.list_agents()),
        "supported_languages": ["ta", "en", "thanglish"],
        "default_language": "thanglish",
        "stt_engine": "faster-whisper",
        "tts_engine": "edge-tts",
        "telephony_enabled": False
    }
