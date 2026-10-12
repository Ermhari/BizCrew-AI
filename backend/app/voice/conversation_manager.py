"""Multi-turn conversation management, session tracking, and contextual follow-up resolution."""

import uuid
from datetime import datetime, timezone
from typing import Dict, Optional, List, Tuple
from backend.app.core.logging import get_logger
from backend.app.voice.models import ConversationSession, ConversationTurn

logger = get_logger("ConversationManager")

APPROVAL_AFFIRMATIVE_TERMS = {
    "approve", "approve it", "approve pannunga", "approve pannu", "approve pannidu",
    "approve pannidunga", "seri approve", "seri approve pannidu", "seri approve pannu",
    "yes approve", "proceed", "confirm", "yes", "sari", "seri", "aama", "okay proceed",
    "make it happen", "two installment okay", "two installment okay nu sollidu",
    "சரி", "ஒப்புதல்"
}

APPROVAL_NEGATIVE_TERMS = {
    "deny", "reject", "cancel", "vendam", "stop", "no", "vendaam", "don't approve",
    "வேண்டாம்", "நிராகரி"
}


class ConversationManager:
    """Manages multi-turn dialogue state, tenant isolation, and contextual topic linking."""

    def __init__(self):
        # In-memory ephemeral storage indexed by (business_id, session_id)
        self._sessions: Dict[str, ConversationSession] = {}

    def _session_key(self, business_id: str, session_id: str) -> str:
        return f"{business_id}::{session_id}"

    def get_or_create_session(
        self,
        session_id: Optional[str],
        business_id: str,
        user_id: str,
        role: str = "owner",
        language_preference: str = "auto"
    ) -> ConversationSession:
        """Retrieves existing tenant-scoped conversation session or initializes a new one."""
        sid = session_id or str(uuid.uuid4())
        key = self._session_key(business_id, sid)

        if key in self._sessions:
            sess = self._sessions[key]
            # Update dynamic preferences if explicitly passed
            if language_preference and language_preference != "auto":
                sess.language_preference = language_preference
            return sess

        new_session = ConversationSession(
            session_id=sid,
            business_id=business_id,
            user_id=user_id,
            role=role,
            language_preference=language_preference or "auto",
            turns=[]
        )
        self._sessions[key] = new_session
        logger.info(f"Initialized new voice conversation session '{sid}' for business '{business_id}'.")
        return new_session

    def get_session(self, business_id: str, session_id: str) -> Optional[ConversationSession]:
        """Safely gets a session strictly matching the tenant boundary."""
        key = self._session_key(business_id, session_id)
        return self._sessions.get(key)

    def clear_session(self, business_id: str, session_id: str) -> bool:
        """Removes a conversation session."""
        key = self._session_key(business_id, session_id)
        if key in self._sessions:
            del self._sessions[key]
            return True
        return False

    def add_turn(
        self,
        session: ConversationSession,
        raw_input: str,
        normalized_goal: Optional[str],
        language: str,
        speaker: str = "user",
        workflow_id: Optional[str] = None,
        status: Optional[str] = None,
        response_text: Optional[str] = None,
        speakable_text: Optional[str] = None,
        approval_required: bool = False,
        approval_id: Optional[str] = None
    ) -> ConversationTurn:
        """Appends a turn to the session history and updates topic markers."""
        now_iso = datetime.now(timezone.utc).isoformat()
        turn = ConversationTurn(
            turn_id=str(uuid.uuid4()),
            speaker=speaker,
            raw_input=raw_input,
            normalized_goal=normalized_goal,
            language=language,
            timestamp=now_iso,
            workflow_id=workflow_id,
            status=status,
            response_text=response_text,
            speakable_text=speakable_text,
            approval_required=approval_required,
            approval_id=approval_id
        )
        session.turns.append(turn)

        # Update session markers
        if workflow_id:
            session.active_workflow_id = workflow_id
        if approval_id:
            session.active_approval_id = approval_id
        elif approval_required is False and status in ("COMPLETED", "FAILED"):
            session.active_approval_id = None

        # Infer topic from normalized goal
        if normalized_goal:
            g_low = normalized_goal.lower()
            if "sale" in g_low or "revenue" in g_low:
                session.last_goal_topic = "sales"
            elif "stock" in g_low or "inventory" in g_low or "reorder" in g_low:
                session.last_goal_topic = "inventory"
            elif "customer" in g_low or "inactive" in g_low:
                session.last_goal_topic = "customers"
            elif "profit" in g_low or "margin" in g_low:
                session.last_goal_topic = "profit"

        return turn

    def resolve_contextual_goal(
        self,
        session: ConversationSession,
        current_input: str,
        normalized_goal: str
    ) -> Tuple[str, Optional[str], Optional[str]]:
        """Resolves follow-ups and conversational intents across turns.
        
        Returns:
            (resolved_goal, approval_intent, approval_id_to_act_on)
            where approval_intent is 'approve', 'deny', or None.
        """
        lowered = current_input.strip().lower()

        # 1. Check for spoken Approval / Denial commands
        if session.active_approval_id:
            is_approve = any(term in lowered for term in APPROVAL_AFFIRMATIVE_TERMS)
            is_deny = any(term in lowered for term in APPROVAL_NEGATIVE_TERMS)
            if is_approve:
                logger.info(f"Resolved spoken approval for approval_id '{session.active_approval_id}'.")
                return normalized_goal, "approve", session.active_approval_id
            if is_deny:
                logger.info(f"Resolved spoken denial for approval_id '{session.active_approval_id}'.")
                return normalized_goal, "deny", session.active_approval_id

        # 2. Check for Contextual Follow-up (e.g., "compare last month", "profit check pannu")
        # If user says "Last month compare pannunga" without mentioning "sales"
        if ("compare" in lowered or "last month" in lowered or "munthaiya" in lowered) and session.last_goal_topic == "sales":
            resolved = "Analyze sales for the current month and compare with last month revenue trend."
            logger.info(f"Resolved follow-up against topic 'sales': {resolved}")
            return resolved, None, None

        # If user says "Profit um check pannu"
        if "profit" in lowered and session.last_goal_topic in ("sales", "finance"):
            resolved = "Analyze profit margins and compute net revenue."
            logger.info(f"Resolved follow-up against topic 'sales' -> profit: {resolved}")
            return resolved, None, None

        return normalized_goal, None, None
