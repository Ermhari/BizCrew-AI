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

    def answer_application_question(self, text: str) -> Optional[str]:
        """Return a documented answer for known app topics, otherwise defer safely."""
        value = (text or "").strip().lower()
        classification = self.classify(value)
        if classification.intent != "application_question":
            return None

        if any(term in value for term in ("approval", "approve", "marketing", "advertisement", "ads")):
            return self._APP_KNOWLEDGE["approval"]
        if any(term in value for term in ("language", "tamil", "tanglish", "speak", "voice")):
            return self._APP_KNOWLEDGE["languages"]
        if any(term in value for term in ("agent", "orchestrator", "who does", "roles")):
            return self._APP_KNOWLEDGE["agents"]
        if any(term in value for term in ("status", "connected", "working", "live", "integration")):
            return self._APP_KNOWLEDGE["status"]
        if any(term in value for term in ("bizcrew", "application", "app", "feature", "how does", "how to use")):
            return self._APP_KNOWLEDGE["overview"]
        return (
            "I can help with BizCrew AI's documented features, agents, voice workflow, and "
            "approval rules. I don't have verified documentation for that specific detail yet."
        )
