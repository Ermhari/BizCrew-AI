"""Core Voice Service orchestrating the bilingual conversational voice interface."""

import uuid
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from backend.app.core.tenant import TenantContext
from backend.app.core.logging import get_logger
from backend.app.audit.audit_service import AuditService
from backend.app.orchestration.orchestrator import Orchestrator
from backend.app.approval.approval_service import ApprovalService

from backend.app.voice.models import (
    TranscriptResult,
    VoiceTurnResponse,
    TTSResponse,
    ConversationSession
)
from backend.app.voice.audio import validate_audio_payload
from backend.app.voice.exceptions import (
    VoiceError,
    AudioValidationError,
    STTProcessingError,
    UnauthorizedVoiceApprovalError
)
from backend.app.voice.stt.base import BaseSTTProvider
from backend.app.voice.stt.faster_whisper import FasterWhisperSTT
from backend.app.voice.tts.base import BaseTTSProvider
from backend.app.voice.tts.edge_tts_provider import EdgeTTSProvider
from backend.app.voice.language_manager import LanguageManager
from backend.app.voice.conversation_manager import ConversationManager
from backend.app.voice.voice_agent import VoiceAgent

logger = get_logger("VoiceService")


class VoiceService:
    """Coordinates STT, multi-turn conversational context, core BizCrew orchestration, and TTS."""

    def __init__(
        self,
        stt_provider: Optional[BaseSTTProvider] = None,
        tts_provider: Optional[BaseTTSProvider] = None,
        orchestrator: Optional[Orchestrator] = None,
        language_manager: Optional[LanguageManager] = None,
        conversation_manager: Optional[ConversationManager] = None
    ):
        self.stt = stt_provider or FasterWhisperSTT()
        self.tts = tts_provider or EdgeTTSProvider()
        self.orchestrator = orchestrator or Orchestrator()
        self.lang_mgr = language_manager or LanguageManager()
        self.conv_mgr = conversation_manager or ConversationManager()
        self.voice_agent = VoiceAgent()

    def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        content_type: str = "audio/wav"
    ) -> TranscriptResult:
        """Validates and transcribes raw audio bytes."""
        validate_audio_payload(audio_bytes, filename=filename, content_type=content_type)
        return self.stt.transcribe(audio_bytes, filename=filename)

    def synthesize_speech(self, text: str, language: str = "en") -> TTSResponse:
        """Synthesizes text into base64 speech."""
        return self.tts.synthesize(text, language=language)

    def process_turn(
        self,
        input_text: str,
        session_id: Optional[str],
        language_preference: Optional[str],
        tenant: TenantContext,
        db: Session,
        raw_audio_duration: float = 0.0
    ) -> VoiceTurnResponse:
        """Processes a conversational text or transcribed-audio turn through BizCrew."""
        if not input_text or not input_text.strip():
            raise VoiceError("Cannot process empty voice or text input.")

        cleaned_input = input_text.strip()
        b_id_str = str(tenant.business_id)
        u_id_str = str(tenant.user_id)
        role = tenant.tenant_role or "owner"

        # 1. Get or create conversation session
        session = self.conv_mgr.get_or_create_session(
            session_id=session_id,
            business_id=b_id_str,
            user_id=u_id_str,
            role=role,
            language_preference=language_preference or "auto"
        )

        # 2. Language Detection & Preference Resolution
        detected_lang, response_lang = self.lang_mgr.resolve_effective_language(
            input_text=cleaned_input,
            user_preference=session.language_preference,
            session_active_language=session.turns[-1].language if session.turns else "en"
        )

        # Update persistent session language preference if explicit switch
        explicit_switch = self.lang_mgr.check_explicit_language_switch(cleaned_input)
        if explicit_switch:
            session.language_preference = explicit_switch
            response_lang = explicit_switch

            if explicit_switch == "ta":
                ack_text = "சரி. இனிமே தமிழ்ல பேசுறேன்."
                ack_speak = "சரி. இனிமே தமிழ்ல பேசுறேன்."
            elif explicit_switch == "en":
                ack_text = "Sure. I'll continue in English."
                ack_speak = "Sure. I'll continue in English."
            else:
                ack_text = "Seri machan."
                ack_speak = "Seri machan."

            tts_res = None
            try:
                tts_res = self.synthesize_speech(ack_speak, language=response_lang)
            except Exception as e:
                logger.warning(f"TTS synthesis error on language switch: {e}")

            self.conv_mgr.add_turn(
                session=session,
                raw_input=cleaned_input,
                normalized_goal=cleaned_input,
                language=detected_lang,
                speaker="user",
                workflow_id=session.active_workflow_id,
                status="COMPLETED",
                response_text=ack_text,
                speakable_text=ack_speak,
                approval_required=False,
                approval_id=None
            )

            ack_warning = None
            if tts_res and tts_res.warning:
                ack_warning = tts_res.warning
            elif not tts_res or not tts_res.audio_base64:
                ack_warning = "Audio synthesis was unavailable. Text response provided."

            return VoiceTurnResponse(
                session_id=session.session_id,
                transcript=cleaned_input,
                input_language=detected_lang,
                response_language=response_lang,
                role=role,
                workflow_id=session.active_workflow_id,
                status="COMPLETED",
                text_response=ack_text,
                speakable_response=ack_speak,
                approval_required=False,
                approval_id=None,
                verification_status=None,
                audio_base64=tts_res.audio_base64 if tts_res else None,
                audio_content_type=tts_res.content_type if tts_res else "audio/mpeg",
                audio_warning=ack_warning,
                warning=ack_warning
            )

        # 3. Application questions are handled by the dedicated Voice Agent.
        # Business tasks continue through the existing Orchestrator pipeline below.
        app_answer = self.voice_agent.answer_application_question(cleaned_input, language=response_lang)
        if app_answer:
            tts_res = None
            try:
                tts_res = self.synthesize_speech(app_answer, language=response_lang)
            except Exception as e:
                logger.warning(f"TTS synthesis error for application answer: {e}")

            self.conv_mgr.add_turn(
                session=session,
                raw_input=cleaned_input,
                normalized_goal=None,
                language=detected_lang,
                speaker="user",
                workflow_id=None,
                status="COMPLETED",
                response_text=app_answer,
                speakable_text=app_answer,
                approval_required=False,
                approval_id=None
            )
            app_warning = None
            if tts_res and tts_res.warning:
                app_warning = tts_res.warning
            elif not tts_res or not tts_res.audio_base64:
                app_warning = "Audio synthesis was unavailable. Text response provided."

            return VoiceTurnResponse(
                session_id=session.session_id,
                transcript=cleaned_input,
                input_language=detected_lang,
                response_language=response_lang,
                role=role,
                workflow_id=None,
                status="COMPLETED",
                text_response=app_answer,
                speakable_response=app_answer,
                approval_required=False,
                approval_id=None,
                verification_status="DOCUMENTED_APPLICATION_ANSWER",
                audio_base64=tts_res.audio_base64 if tts_res else None,
                audio_content_type=tts_res.content_type if tts_res else "audio/mpeg",
                audio_warning=app_warning,
                warning=app_warning
            )

        # 4. Normalize business goals and send them through the existing Orchestrator.
        normalized_goal = self.lang_mgr.normalize_goal(cleaned_input, detected_lang)

        # 4. Contextual Goal Resolution (Handling approvals and follow-up turns)
        resolved_goal, approval_intent, approval_id_to_act = self.conv_mgr.resolve_contextual_goal(
            session=session,
            current_input=cleaned_input,
            normalized_goal=normalized_goal
        )

        workflow_id_str: Optional[str] = session.active_workflow_id
        wf_status = "COMPLETED"
        action_class = None
        approval_required = False
        approval_id_str = None
        verification_status = None
        details_for_response: Dict[str, Any] = {}

        # 5. Core Orchestration Execution
        # Case A: Owner Approval or Denial intent on a pending approval
        if approval_intent and approval_id_to_act:
            if role != "owner":
                raise UnauthorizedVoiceApprovalError(
                    f"User with role '{role}' is not authorized to approve consequential actions. Only owner can approve."
                )

            appr_uuid = uuid.UUID(approval_id_to_act)
            if approval_intent == "approve":
                logger.info(f"Executing owner approval for approval_id: {appr_uuid}")
                approval_result = ApprovalService.approve_request(
                    approval_id=appr_uuid,
                    tenant_context=tenant,
                    db=db,
                    reason="Approved via Voice Interface"
                )
                approved_tokens = {approval_result["task_id"]: str(appr_uuid)}
                
                # Resume paused workflow
                active_wf_uuid = uuid.UUID(session.active_workflow_id)
                resume_result = self.orchestrator.resume_workflow(
                    workflow_id=active_wf_uuid,
                    approved_tokens=approved_tokens,
                    tenant_context=tenant,
                    db=db
                )
                wf_status = resume_result.get("status", "COMPLETED")
                workflow_id_str = str(active_wf_uuid)
                session.active_approval_id = None
                details_for_response = {"approval_executed": True, "action_class": "money"}
            else:
                logger.info(f"Executing owner denial for approval_id: {appr_uuid}")
                ApprovalService.deny_request(
                    approval_id=appr_uuid,
                    tenant_context=tenant,
                    db=db,
                    reason="Denied via Voice Interface"
                )
                wf_status = "DENIED"
                session.active_approval_id = None
                details_for_response = {"approval_denied": True}

        # Case B: Standard Business Goal Submission
        else:
            logger.info(f"Submitting goal to BizCrew Orchestrator: '{resolved_goal}'")
            orchestrator_result = self.orchestrator.submit_goal(
                goal=resolved_goal,
                tenant_context=tenant,
                db=db
            )

            wf_status = orchestrator_result.get("status", "COMPLETED")
            workflow_id_str = orchestrator_result.get("workflow_id")
            if workflow_id_str:
                session.active_workflow_id = workflow_id_str

            if wf_status == "WAITING_APPROVAL":
                approval_required = True
                approval_id_str = orchestrator_result.get("approval_id")
                session.active_approval_id = approval_id_str
                action_class = orchestrator_result.get("action_class", "money")
                
                # Extract real draft amount from task outputs or inputs
                amount_fmt = None
                outputs = orchestrator_result.get("outputs", {})
                for tid, out in outputs.items():
                    if isinstance(out, dict):
                        if "total_estimated_cost" in out:
                            amount_fmt = f"₹{out['total_estimated_cost']:,.2f}"
                            break
                        if "max_authorized_amount" in out:
                            amount_fmt = f"₹{out['max_authorized_amount']:,.2f}"
                            break

                details_for_response = {
                    "approval_id": approval_id_str,
                    "action_class": action_class,
                    "amount_formatted": amount_fmt
                }

            elif wf_status == "NEEDS_CLARIFICATION":
                details_for_response = {
                    "clarification_question": orchestrator_result.get("clarification_question")
                }

            elif wf_status == "COMPLETED":
                verification_status = orchestrator_result.get("verification_status", "VERIFIED_SUCCESS")
                outputs = orchestrator_result.get("outputs", {})
                collector_summary = orchestrator_result.get("collector_summary", {})

                details_for_response = {
                    "collector_summary": collector_summary
                }

                # Extract verified metrics strictly from real task outputs across all tasks
                for tid, out in outputs.items():
                    if not isinstance(out, dict):
                        continue
                    if "total_net_sales" in out or "total_gross_sales" in out:
                        sales_val = out.get("total_net_sales", out.get("total_gross_sales"))
                        details_for_response["revenue"] = f"₹{sales_val:,.2f}" if isinstance(sales_val, (int, float)) else str(sales_val)
                    if "revenue_trend_percentage" in out or "trend" in out:
                        trend_val = out.get("revenue_trend_percentage", out.get("trend"))
                        details_for_response["trend"] = f"{trend_val:+.1f}%" if isinstance(trend_val, (int, float)) else str(trend_val)
                    if "net_profit" in out:
                        profit_val = out["net_profit"]
                        details_for_response["profit"] = f"₹{profit_val:,.2f}" if isinstance(profit_val, (int, float)) else str(profit_val)
                    if "profit_margin_pct" in out:
                        margin_val = out["profit_margin_pct"]
                        details_for_response["margin"] = f"{margin_val:.1f}%" if isinstance(margin_val, (int, float)) else str(margin_val)
                    if "low_stock_count" in out:
                        details_for_response["low_stock_count"] = out["low_stock_count"]
                    if "inactive_count" in out:
                        details_for_response["customer_count"] = out["inactive_count"]
                    if "total_estimated_cost" in out:
                        cost_val = out["total_estimated_cost"]
                        details_for_response["amount_formatted"] = f"₹{cost_val:,.2f}" if isinstance(cost_val, (int, float)) else str(cost_val)
                    if "total_committed_amount" in out:
                        cost_val = out["total_committed_amount"]
                        details_for_response["amount_formatted"] = f"₹{cost_val:,.2f}" if isinstance(cost_val, (int, float)) else str(cost_val)

            elif wf_status == "FAILED":
                details_for_response = {
                    "error_message": orchestrator_result.get("error") or "Validation or tool execution failed."
                }

        # 6. Natural Language Response Generation
        text_resp, speakable_resp = self.lang_mgr.format_spoken_response(
            response_language=response_lang,
            goal_summary=resolved_goal,
            workflow_status=wf_status,
            action_class=action_class,
            approval_required=approval_required,
            verification_status=verification_status,
            details=details_for_response
        )

        # 7. Synthesize Speech Audio
        tts_res: Optional[TTSResponse] = None
        try:
            tts_res = self.synthesize_speech(speakable_resp, language=response_lang)
        except Exception as e:
            logger.warning(f"TTS synthesis error: {e}. Returning text response without audio.")

        # 8. Record Turn in Conversation History
        self.conv_mgr.add_turn(
            session=session,
            raw_input=cleaned_input,
            normalized_goal=resolved_goal,
            language=detected_lang,
            speaker="user",
            workflow_id=workflow_id_str,
            status=wf_status,
            response_text=text_resp,
            speakable_text=speakable_resp,
            approval_required=approval_required,
            approval_id=approval_id_str
        )

        # 9. Structured Audit Logging
        if workflow_id_str:
            try:
                AuditService.log_event(
                    workflow_id=uuid.UUID(workflow_id_str),
                    event_type="VOICE_TURN_PROCESSED",
                    actor=role,
                    payload={
                        "input_language": detected_lang,
                        "response_language": response_lang,
                        "raw_input_snippet": cleaned_input[:64],
                        "status": wf_status,
                        "approval_required": approval_required
                    },
                    tenant_context=tenant,
                    db=db,
                    step=99
                )
            except Exception as e:
                logger.warning(f"AuditService voice event logging skipped: {e}")

        # 10. Construct Final Strongly Typed Response
        turn_warning = None
        if tts_res and tts_res.warning:
            turn_warning = tts_res.warning
        elif not tts_res or not tts_res.audio_base64:
            turn_warning = "Audio synthesis was unavailable. Text response provided."

        return VoiceTurnResponse(
            session_id=session.session_id,
            transcript=cleaned_input,
            input_language=detected_lang,
            response_language=response_lang,
            role=role,
            workflow_id=workflow_id_str,
            status=wf_status,
            text_response=text_resp,
            speakable_response=speakable_resp,
            approval_required=approval_required,
            approval_id=approval_id_str,
            verification_status=verification_status,
            audio_base64=tts_res.audio_base64 if tts_res else None,
            audio_content_type=tts_res.content_type if tts_res else "audio/mpeg",
            audio_warning=turn_warning,
            warning=turn_warning
        )


_voice_service_instance: Optional[VoiceService] = None


def get_voice_service() -> VoiceService:
    """Singleton accessor for VoiceService."""
    global _voice_service_instance
    if _voice_service_instance is None:
        _voice_service_instance = VoiceService()
    return _voice_service_instance
