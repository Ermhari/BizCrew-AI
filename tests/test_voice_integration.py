"""Integration tests for BizCrew Conversational Voice API endpoints."""

import io
import wave
import uuid
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.tenant import TenantContext
from backend.app.api.deps import get_tenant_context

client = TestClient(app)

DEMO_BIZ_ID = "00000000-0000-0000-0000-000000000001"
DEMO_USER_ID = "00000000-0000-0000-0000-000000000002"


def create_dummy_wav() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 3200)
    return buf.getvalue()


@pytest.fixture
def auth_headers():
    return {
        "X-Business-ID": DEMO_BIZ_ID,
        "X-User-ID": DEMO_USER_ID,
        "X-User-Email": "operator@bizcrew.local"
    }


def test_conversation_1_english_sales(auth_headers):
    """Conversation 1: English sales inquiry."""
    payload = {
        "text": "Show me this month's sales.",
        "language_preference": "english"
    }
    response = client.post("/voice/turn/text", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["input_language"] == "en"
    assert data["response_language"] == "en"
    assert "sales" in data["text_response"].lower() or "revenue" in data["text_response"].lower()
    assert data["status"] in ("COMPLETED", "WAITING_APPROVAL", "RUNNING")
    assert data["audio_base64"] is not None or data.get("warning") is not None


def test_conversation_2_tamil_sales(auth_headers):
    """Conversation 2: Tamil inquiry."""
    payload = {
        "text": "இந்த மாத விற்பனை எப்படி இருக்கிறது?",
        "language_preference": "auto"
    }
    response = client.post("/voice/turn/text", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["input_language"] == "ta"
    assert data["response_language"] == "ta"
    assert len(data["text_response"]) > 0


def test_conversation_3_thanglish_low_stock(auth_headers):
    """Conversation 3: Thanglish low stock reorder check."""
    payload = {
        "text": "Low stock products check panni reorder list ready pannu.",
        "language_preference": "thanglish"
    }
    response = client.post("/voice/turn/text", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["input_language"] == "thanglish"
    assert data["response_language"] == "thanglish"
    assert "low" in data["text_response"].lower() or "reorder" in data["text_response"].lower()


def test_conversation_4_clarification(auth_headers):
    """Conversation 4: Ambiguous query triggering clarification."""
    payload = {
        "text": "Customer pathi something pannu.",
        "language_preference": "auto"
    }
    response = client.post("/voice/turn/text", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "NEEDS_CLARIFICATION"
    assert "customer" in data["speakable_response"].lower()


def test_standalone_tts_speak_endpoint():
    """Test POST /voice/speak standalone endpoint."""
    payload = {
        "text": "Welcome to BizCrew AI assistant.",
        "language": "en"
    }
    response = client.post("/voice/speak", json=payload)
    assert response.status_code == 200
    data = response.json()
    if data.get("is_fallback"):
        assert data.get("warning") is not None
    else:
        assert data["audio_base64"] is not None
        assert data["content_type"] in ("audio/mpeg", "audio/wav")
    assert data["duration_estimate_seconds"] > 0.0


def test_audio_multipart_turn_endpoint(auth_headers):
    """Test POST /voice/turn multipart audio upload endpoint."""
    wav_bytes = create_dummy_wav()
    files = {
        "audio_file": ("speech.wav", wav_bytes, "audio/wav")
    }
    data = {
        "text": "Show me this month's sales.",
        "language_preference": "english"
    }
    response = client.post("/voice/turn", files=files, data=data, headers=auth_headers)
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["session_id"] is not None
    assert res_data["text_response"] is not None


def test_conversation_approval_and_owner_resume(auth_headers):
    """Conversation 4 & 5: Action requiring approval followed by voice owner approval."""
    # Turn 1: Submit action that requires approval
    payload1 = {
        "text": "Place supplier order.",
        "language_preference": "english"
    }
    resp1 = client.post("/voice/turn/text", json=payload1, headers=auth_headers)
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert data1["status"] == "WAITING_APPROVAL"
    assert data1["approval_required"] is True
    assert data1["approval_id"] is not None
    sess_id = data1["session_id"]

    # Turn 2: Owner speaks approval: "Approve it"
    payload2 = {
        "text": "Approve it",
        "session_id": sess_id,
        "language_preference": "english"
    }
    resp2 = client.post("/voice/turn/text", json=payload2, headers=auth_headers)
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2["status"] in ("COMPLETED", "RUNNING")
    assert data2["approval_required"] is False


def test_twelve_target_scenarios(auth_headers):
    """Explicitly tests all 12 prompt scenarios end-to-end."""
    sess_id = f"test-twelve-{uuid.uuid4().hex[:8]}"

    # TEST 1 — Sales: "Machan, indha month sales epdi?"
    r1 = client.post("/voice/turn/text", json={"text": "Machan, indha month sales epdi?", "session_id": sess_id, "language_preference": "thanglish"}, headers=auth_headers)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["status"] == "COMPLETED"
    assert "sales" in d1["text_response"].lower() or "increase" in d1["text_response"].lower()
    # Confirm no technical leaks
    assert "agent" not in d1["text_response"].lower() and "dag" not in d1["text_response"].lower() and "tool" not in d1["text_response"].lower()

    # TEST 2 — Follow-up: "Last month compare pannu."
    r2 = client.post("/voice/turn/text", json={"text": "Last month compare pannu.", "session_id": sess_id, "language_preference": "thanglish"}, headers=auth_headers)
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["status"] == "COMPLETED"
    assert "sales" in d2["text_response"].lower() or "compare" in d2["text_response"].lower()

    # TEST 3 — Profit: "Profit um sollu."
    r3 = client.post("/voice/turn/text", json={"text": "Profit um sollu.", "session_id": sess_id, "language_preference": "thanglish"}, headers=auth_headers)
    assert r3.status_code == 200
    d3 = r3.json()
    assert d3["status"] == "COMPLETED"
    assert "profit" in d3["text_response"].lower()

    # TEST 4 — Inventory: "Low stock items um check pannu."
    r4 = client.post("/voice/turn/text", json={"text": "Low stock items um check pannu.", "session_id": sess_id, "language_preference": "thanglish"}, headers=auth_headers)
    assert r4.status_code == 200
    d4 = r4.json()
    assert d4["status"] == "COMPLETED"
    assert d4["approval_required"] is False
    assert "low stock" in d4["text_response"].lower() or "reorder" in d4["text_response"].lower()

    # TEST 5 — Reorder (Draft): "Reorder list ready pannu."
    r5 = client.post("/voice/turn/text", json={"text": "Reorder list ready pannu.", "session_id": sess_id, "language_preference": "thanglish"}, headers=auth_headers)
    assert r5.status_code == 200
    d5 = r5.json()
    assert d5["status"] == "COMPLETED"
    assert d5["approval_required"] is False
    assert "reorder" in d5["text_response"].lower()

    # TEST 6 — Consequential order: "Supplier order pannidu."
    r6 = client.post("/voice/turn/text", json={"text": "Supplier order pannidu.", "session_id": sess_id, "language_preference": "thanglish"}, headers=auth_headers)
    assert r6.status_code == 200
    d6 = r6.json()
    assert d6["status"] == "WAITING_APPROVAL"
    assert d6["approval_required"] is True
    assert "approval" in d6["text_response"].lower()
    appr_id = d6["approval_id"]

    # TEST 7 — Approval: "Seri approve pannidu."
    r7 = client.post("/voice/turn/text", json={"text": "Seri approve pannidu.", "session_id": sess_id, "language_preference": "thanglish"}, headers=auth_headers)
    assert r7.status_code == 200
    d7 = r7.json()
    assert d7["status"] == "COMPLETED"
    assert d7["approval_required"] is False
    assert "done" in d7["text_response"].lower() or "verify" in d7["text_response"].lower()

    # TEST 8 — Clarification: "Customer pathi something pannu."
    r8 = client.post("/voice/turn/text", json={"text": "Customer pathi something pannu.", "session_id": sess_id, "language_preference": "thanglish"}, headers=auth_headers)
    assert r8.status_code == 200
    d8 = r8.json()
    assert d8["status"] == "NEEDS_CLARIFICATION"
    assert "customer" in d8["text_response"].lower()

    # TEST 9 — Language switch: "Tamil la pesu." -> "Sales sollu." -> "English-la sollu." -> "Thanglish-la pesu."
    # 9a: "Tamil la pesu."
    r9a = client.post("/voice/turn/text", json={"text": "Tamil la pesu.", "session_id": sess_id}, headers=auth_headers)
    assert r9a.status_code == 200
    d9a = r9a.json()
    assert d9a["response_language"] == "ta"
    assert "தமிழ்" in d9a["text_response"] or "சரி" in d9a["text_response"]

    # 9b: "Sales sollu." in active Tamil mode
    r9b = client.post("/voice/turn/text", json={"text": "Sales sollu.", "session_id": sess_id}, headers=auth_headers)
    assert r9b.status_code == 200
    d9b = r9b.json()
    assert d9b["response_language"] == "ta"

    # 9c: "English-la sollu."
    r9c = client.post("/voice/turn/text", json={"text": "English-la sollu.", "session_id": sess_id}, headers=auth_headers)
    assert r9c.status_code == 200
    d9c = r9c.json()
    assert d9c["response_language"] == "en"
    assert "english" in d9c["text_response"].lower()

    # 9d: "Thanglish-la pesu."
    r9d = client.post("/voice/turn/text", json={"text": "Thanglish-la pesu.", "session_id": sess_id}, headers=auth_headers)
    assert r9d.status_code == 200
    d9d = r9d.json()
    assert d9d["response_language"] == "thanglish"
    assert "machan" in d9d["text_response"].lower() or "seri" in d9d["text_response"].lower()

    # TEST 10 — Pure Tamil: "இந்த மாத விற்பனை எப்படி இருக்கிறது?"
    r10 = client.post("/voice/turn/text", json={"text": "இந்த மாத விற்பனை எப்படி இருக்கிறது?", "session_id": f"pure-ta-{uuid.uuid4().hex[:6]}"}, headers=auth_headers)
    assert r10.status_code == 200
    d10 = r10.json()
    assert d10["input_language"] == "ta"
    assert d10["status"] == "COMPLETED"

    # TEST 11 — Tamil-English mixed speech: "Indha month sales epdi irukku?"
    r11 = client.post("/voice/turn/text", json={"text": "Indha month sales epdi irukku?", "session_id": f"mix-te-{uuid.uuid4().hex[:6]}"}, headers=auth_headers)
    assert r11.status_code == 200
    d11 = r11.json()
    assert d11["status"] == "COMPLETED"
    assert "sales" in d11["text_response"].lower() or "increase" in d11["text_response"].lower()

    # TEST 12 — Natural conversational phrase: "Konjam stock situation sollu."
    r12 = client.post("/voice/turn/text", json={"text": "Konjam stock situation sollu.", "session_id": f"phrase-{uuid.uuid4().hex[:6]}"}, headers=auth_headers)
    assert r12.status_code == 200
    d12 = r12.json()
    assert d12["status"] == "COMPLETED"
    assert "stock" in d12["text_response"].lower() or "reorder" in d12["text_response"].lower()

