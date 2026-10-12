"""Tests for ConversationManager multi-turn tracking and context resolution."""

import pytest
from backend.app.voice.conversation_manager import ConversationManager


@pytest.fixture
def conv_mgr():
    return ConversationManager()


def test_session_creation_and_tenant_isolation(conv_mgr):
    biz_a = "00000000-0000-0000-0000-000000000001"
    biz_b = "00000000-0000-0000-0000-000000000009"
    sess_id = "test-session-123"

    sess_a = conv_mgr.get_or_create_session(
        session_id=sess_id,
        business_id=biz_a,
        user_id="user-1",
        role="owner"
    )
    assert sess_a.session_id == sess_id
    assert sess_a.business_id == biz_a

    # Tenant B querying the same session ID should get None
    sess_b = conv_mgr.get_session(biz_b, sess_id)
    assert sess_b is None

    # Tenant A querying should retrieve it
    assert conv_mgr.get_session(biz_a, sess_id) is not None


def test_multi_turn_context_followup_resolution(conv_mgr):
    biz = "00000000-0000-0000-0000-000000000001"
    session = conv_mgr.get_or_create_session("sess-followup", biz, "user-1")

    # Turn 1: Sales request
    conv_mgr.add_turn(
        session=session,
        raw_input="Show this month's sales",
        normalized_goal="Analyze sales for the current month.",
        language="en",
        workflow_id="wf-1",
        status="COMPLETED"
    )
    assert session.last_goal_topic == "sales"

    # Turn 2: Follow-up query: "Last month compare pannunga"
    resolved_goal, app_intent, app_id = conv_mgr.resolve_contextual_goal(
        session=session,
        current_input="Last month compare pannunga",
        normalized_goal="Last month compare pannunga"
    )
    assert "sales" in resolved_goal.lower()
    assert "last month" in resolved_goal.lower()
    assert app_intent is None

    # Record Turn 2
    conv_mgr.add_turn(
        session=session,
        raw_input="Last month compare pannunga",
        normalized_goal=resolved_goal,
        language="thanglish",
        workflow_id="wf-2",
        status="COMPLETED"
    )

    # Turn 3: Follow-up query: "Profit um check pannu"
    resolved_profit, _, _ = conv_mgr.resolve_contextual_goal(
        session=session,
        current_input="Profit um check pannu",
        normalized_goal="Profit um check pannu"
    )
    assert "profit" in resolved_profit.lower()


def test_approval_context_resolution(conv_mgr):
    biz = "00000000-0000-0000-0000-000000000001"
    session = conv_mgr.get_or_create_session("sess-appr", biz, "user-1")
    appr_id = "11111111-2222-3333-4444-555555555555"

    conv_mgr.add_turn(
        session=session,
        raw_input="Place supplier order",
        normalized_goal="Place supplier order for replenishment.",
        language="en",
        workflow_id="wf-supplier",
        status="WAITING_APPROVAL",
        approval_required=True,
        approval_id=appr_id
    )
    assert session.active_approval_id == appr_id

    # Owner speaks affirmative approval: "Approve it"
    _, intent, resolved_id = conv_mgr.resolve_contextual_goal(
        session=session,
        current_input="Approve it",
        normalized_goal="Approve it"
    )
    assert intent == "approve"
    assert resolved_id == appr_id

    # Owner speaks Tamil affirmative approval: "Approve pannunga"
    _, intent_ta, resolved_id_ta = conv_mgr.resolve_contextual_goal(
        session=session,
        current_input="Approve pannunga",
        normalized_goal="Approve pannunga"
    )
    assert intent_ta == "approve"
    assert resolved_id_ta == appr_id

    # Owner speaks denial: "Vendam cancel pannu"
    _, intent_deny, resolved_id_deny = conv_mgr.resolve_contextual_goal(
        session=session,
        current_input="Vendam cancel pannu",
        normalized_goal="Vendam cancel"
    )
    assert intent_deny == "deny"
    assert resolved_id_deny == appr_id
