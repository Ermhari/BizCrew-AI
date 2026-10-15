"""Dedicated seventh BizCrew agent for conversational voice and application guidance.

This agent owns conversation intent and verified application Q&A. Business execution
continues through the existing VoiceService/Orchestrator pipeline; this module never
executes tools or approves consequential actions.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional

VoiceIntent = Literal["application_question", "business_task", "approval_response", "unclear"]


@dataclass(frozen=True)
class VoiceClassification:
    intent: VoiceIntent
    confidence: float
    reason: str


class VoiceAgent:
    """Conversation-facing agent; deterministic boundaries protect task execution."""

    _APP_TERMS = (
        "bizcrew", "this app", "this application", "voice agent", "orchestrator",
        "agent", "feature", "how does", "what can", "explain", "how to use",
        "approval workflow", "connected apps", "dashboard", "how it works",
    )
    _TASK_VERBS = (
        "analyse", "analyze", "check", "show", "prepare", "create", "send",
        "publish", "launch", "compare", "calculate", "find", "update",
        "sales", "revenue", "stock", "inventory", "customer", "campaign",
        "report", "profit", "invoice", "supplier", "order",
    )
    _APP_KNOWLEDGE = {
        "overview": (
            "BizCrew AI is a goal-driven multi-agent workforce for small-business "
            "operations. You can ask questions about the app or describe a business goal. "
            "For tasks, the Voice Agent sends your request to the existing Orchestrator, "
            "which plans, checks permissions, coordinates agents, and verifies outcomes."
        ),
        "agents": (
            "BizCrew AI has six business-workflow agents: Finance, Inventory, Customer, "
            "Marketing, Communication, and the Orchestrator that coordinates them. The "
            "seventh Voice Agent is the conversation-facing agent: it understands your "
            "spoken request, answers application questions, delegates business tasks to "
            "the Orchestrator, and explains the result. It does not bypass the Orchestrator."
        ),
        "approval": (
            "Analysis and read-only requests can run without a separate marketing approval. "
            "Marketing campaigns and advertisements require explicit owner approval before "
            "launch. Approval is enforced by the backend, not by the spoken response alone."
        ),
        "languages": (
            "The voice workflow is designed for Tamil, Tanglish, and English. Speech "
            "recognition currently uses Faster-Whisper as the baseline; spoken output uses "
            "the configured TTS provider. Language quality and provider availability depend "
            "on the installed models and runtime configuration."
        ),
        "status": (
            "I can explain documented BizCrew features, but I cannot claim that a live "
            "integration, task, or provider is working unless the backend reports and "
            "verifies that status."
        ),
    }

    def classify(self, text: str) -> VoiceClassification:
        value = (text or "").strip().lower()
        if not value:
            return VoiceClassification("unclear", 0.0, "empty input")

        approval_terms = ("approve", "approved", "reject", "deny", "don't launch", "do not launch")
        if any(term in value for term in approval_terms):
            return VoiceClassification("approval_response", 0.9, "approval language detected")

        is_app_question = (
            any(term in value for term in self._APP_TERMS)
            or value.startswith(("what is ", "what are ", "how do ", "how can ", "explain "))
        )
        is_task = any(term in value for term in self._TASK_VERBS)

        # When an utterance includes an actionable business verb, prefer task routing.
        if is_task:
            return VoiceClassification("business_task", 0.85, "business action or metric detected")
        if is_app_question:
            return VoiceClassification("application_question", 0.8, "application-help question detected")
        if value.endswith("?"):
            return VoiceClassification("application_question", 0.55, "question; answer only from verified app knowledge")
        return VoiceClassification("business_task", 0.6, "default to existing orchestrator goal pipeline")

    def answer_application_question(self, text: str, language: str = "en") -> Optional[str]:
        """Return a documented answer for known app topics, localized to the active voice language."""
        value = (text or "").strip().lower()
        if self.classify(value).intent != "application_question":
            return None

        if any(term in value for term in ("approval", "approve", "marketing", "advertisement", "ads")):
            topic = "approval"
        elif any(term in value for term in ("language", "tamil", "tanglish", "speak", "voice")):
            topic = "languages"
        elif any(term in value for term in ("agent", "orchestrator", "who does", "roles")):
            topic = "agents"
        elif any(term in value for term in ("status", "connected", "working", "live", "integration")):
            topic = "status"
        elif any(term in value for term in ("bizcrew", "application", "app", "feature", "how does", "how to use")):
            topic = "overview"
        else:
            topic = "unknown"

        tamil_answers = {
            "overview": "BizCrew AI என்பது small business operations-க்கு உதவும் multi-agent system. நீங்க application பற்றி கேள்வி கேட்கலாம் அல்லது business task சொல்லலாம். Task-ஐ Orchestrator plan செய்து, permissions check பண்ணி, agents மூலம் execute செய்து result verify பண்ணும்.",
            "agents": "BizCrew AI-ல் Finance, Inventory, Customer, Marketing, Communication agents மற்றும் Orchestrator உள்ளன. ஏழாவது Voice Agent உங்க பேச்சைப் புரிந்து application questions-க்கு பதில் சொல்லும்; business tasks-ஐ Orchestrator-க்கு அனுப்பும். இது tools-ஐ நேரடியாக execute செய்யாது.",
            "approval": "Analysis மற்றும் read-only tasks-க்கு தனி marketing approval தேவையில்லை. Marketing campaign அல்லது advertisement launch செய்வதற்கு முன் owner-ன் explicit approval கட்டாயம். Backend தான் approval-ஐ validate செய்யும்.",
            "languages": "Voice workflow Tamil, Tanglish, English-க்கு design செய்யப்படுகிறது. Speech recognition-க்கு Faster-Whisper baseline பயன்படுத்தப்படுகிறது; spoken response configured TTS provider-ஐப் பொறுத்தது. Tamil voice quality மற்றும் latency-ஐ test செய்ய வேண்டும்.",
            "status": "Documented features பற்றி சொல்ல முடியும். ஆனால் live integration அல்லது task working என்று backend status மூலம் verify செய்த பிறகுதான் உறுதியாகச் சொல்ல முடியும்.",
            "unknown": "இந்த detail-க்கு verified application documentation இன்னும் இல்லை. தெரிந்த feature அல்லது workflow பற்றி நான் விளக்க முடியும்.",
        }
        thanglish_answers = {
            "overview": "BizCrew AI small business operations-ku help pannura multi-agent system. Application pathi kelvi kekkalaam, illa business task sollalaam. Task-a Orchestrator plan panni, permissions check panni, agents moolama execute panni result verify pannum.",
            "agents": "BizCrew AI-la Finance, Inventory, Customer, Marketing, Communication agents-um Orchestrator-um irukku. Seventh Voice Agent unga speech-a purinjukittu app questions-ku answer pannum; business tasks-a Orchestrator-kku anuppum. Idhu tools-a direct-ah execute pannaadhu.",
            "approval": "Analysis and read-only tasks-ku separate marketing approval thevai illa. Marketing campaign illa advertisement launch panna munnaadi owner explicit-ah approve pannanum. Backend thaan approval-a validate pannum.",
            "languages": "Voice workflow Tamil, Tanglish, English-ku design pannirukkom. Speech recognition-ku Faster-Whisper baseline; spoken response configured TTS provider-a depend pannum. Tamil voice quality and speed test pannanum.",
            "status": "Documented features pathi solla mudiyum. Aana live integration illa task working-nu backend status-la verify pannina piraguthaan confirm panna mudiyum.",
            "unknown": "Indha detail-ku verified application documentation innum illa. Verified feature illa workflow pathi explain panna mudiyum.",
        }
        if language == "ta":
            return tamil_answers[topic]
        if language == "thanglish":
            return thanglish_answers[topic]
        if topic == "unknown":
            return "I don't have verified application documentation for that detail yet. I can explain documented features and workflows."
        return self._APP_KNOWLEDGE[topic]
