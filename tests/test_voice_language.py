"""Tests for LanguageManager: language detection, code-mix handling, and goal normalization."""

import pytest
from backend.app.voice.language_manager import LanguageManager


@pytest.fixture
def lang_mgr():
    return LanguageManager()


def test_detect_english(lang_mgr):
    text = "Show me this month's sales and check expenses."
    assert lang_mgr.detect_language(text) == "en"


def test_detect_pure_tamil(lang_mgr):
    text = "இந்த மாத விற்பனை எப்படி இருக்கிறது?"
    assert lang_mgr.detect_language(text) == "ta"


def test_detect_thanglish(lang_mgr):
    t1 = "Indha month sales epdi irukku?"
    t2 = "Low stock products check panni reorder list ready pannu."
    t3 = "Supplier order place pannunga machan."
    assert lang_mgr.detect_language(t1) == "thanglish"
    assert lang_mgr.detect_language(t2) == "thanglish"
    assert lang_mgr.detect_language(t3) == "thanglish"


def test_explicit_language_switch_detection(lang_mgr):
    assert lang_mgr.check_explicit_language_switch("Speak in English please") == "en"
    assert lang_mgr.check_explicit_language_switch("Tamil la pesu") == "ta"
    assert lang_mgr.check_explicit_language_switch("Switch to Tamil") == "ta"
    assert lang_mgr.check_explicit_language_switch("Thanglish la pesu") == "thanglish"
    assert lang_mgr.check_explicit_language_switch("Show sales") is None


def test_resolve_effective_language_with_preferences(lang_mgr):
    # Auto preference follows input
    det, resp = lang_mgr.resolve_effective_language("Indha month sales epdi?", user_preference="auto")
    assert det == "thanglish"
    assert resp == "thanglish"

    # Explicit preference overrides response language
    det, resp = lang_mgr.resolve_effective_language("Indha month sales epdi?", user_preference="tamil")
    assert det == "thanglish"
    assert resp == "ta"

    det, resp = lang_mgr.resolve_effective_language("இந்த மாத விற்பனை", user_preference="english")
    assert det == "ta"
    assert resp == "en"


def test_goal_normalization(lang_mgr):
    # Thanglish sales query
    g1 = lang_mgr.normalize_goal("Indha month sales epdi irukku?", "thanglish")
    assert "sales" in g1.lower()

    # Thanglish low stock query
    g2 = lang_mgr.normalize_goal("Low stock products check panni reorder list ready pannu.", "thanglish")
    assert "low-stock" in g2.lower() or "low stock" in g2.lower()
    assert "reorder" in g2.lower()

    # Thanglish supplier order
    g3 = lang_mgr.normalize_goal("Supplier order place pannu.", "thanglish")
    assert "supplier order" in g3.lower()

    # Thanglish profit check
    g4 = lang_mgr.normalize_goal("Profit um check pannu.", "thanglish")
    assert "profit" in g4.lower()

    # Tamil sales query
    g5 = lang_mgr.normalize_goal("இந்த மாத விற்பனை எப்படி இருக்கிறது?", "ta")
    assert "sales" in g5.lower()


def test_format_spoken_response_approval_and_completion(lang_mgr):
    # Approval required in Thanglish
    text, speak = lang_mgr.format_spoken_response(
        response_language="thanglish",
        goal_summary="Place supplier order",
        workflow_status="WAITING_APPROVAL",
        action_class="money",
        approval_required=True,
        details={"amount_formatted": "₹18,500"}
    )
    assert "₹18,500" in speak or "18,500" in speak
    assert "approval" in speak.lower()

    # Completed low stock in Tamil
    text_ta, speak_ta = lang_mgr.format_spoken_response(
        response_language="ta",
        goal_summary="Check low stock and reorder",
        workflow_status="COMPLETED",
        details={"low_stock_count": 7}
    )
    assert "products" in speak_ta or "reorder" in speak_ta or "பொருட்கள்" in speak_ta
