"""Tests for Voice Agent registration as Agent 7 via Runtime Registry Extension.

Proves:
1. The live application registers exactly seven agents.
2. The frozen research registry remains unchanged (exactly 6 agents).
3. All 25 canonical business capabilities remain intact across both views.
4. Existing worker-agent capability routing continues functioning.
5. Voice Agent cannot bypass approval or execute tools independently.
6. The live FastAPI health endpoint exposes all seven agents.
7. The /voice/agent metadata endpoint returns valid Agent 7 metadata.
8. Ambiguous conversational updates (e.g., 'Adha update pannu') prompt for clarification.
9. All 16 frozen research SHA-256 hashes match byte-for-byte.
"""
import json
import hashlib
import os
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.registries.registry_engine import registry_engine, RegistryEngine
from backend.app.registries.runtime_registry import (
    runtime_registry,
    RuntimeRegistryEngine,
    get_runtime_registry,
    VOICE_AGENT_DEFINITION
)

client = TestClient(app)

DEMO_BIZ_ID = "00000000-0000-0000-0000-000000000001"
DEMO_USER_ID = "00000000-0000-0000-0000-000000000002"


@pytest.fixture
def auth_headers():
    return {
        "X-Business-ID": DEMO_BIZ_ID,
        "X-User-ID": DEMO_USER_ID,
        "X-User-Email": "operator@bizcrew.local"
    }


def test_live_application_registers_exactly_seven_agents():
    """Requirement: The live application registers exactly seven agents."""
    agents = runtime_registry.list_agents()
    assert len(agents) == 7
    expected_agents = [
        "communication_agent",
        "customer_agent",
        "finance_agent",
        "inventory_agent",
        "marketing_agent",
        "orchestrator",
        "voice_agent"
    ]
    assert agents == sorted(expected_agents)

    # Check Voice Agent definition contract
    voice_def = runtime_registry.get_agent("voice_agent")
    assert voice_def is not None
    assert voice_def.agent_id == "voice_agent"
    assert voice_def.name == "Voice Agent"
    assert voice_def.layer == "conversation_agent"
    assert voice_def.capabilities == []  # Zero business capabilities
    assert voice_def.registry_version == "1.0.0"


def test_frozen_research_registry_remains_unchanged():
    """Requirement: The frozen research registry remains unchanged (exactly 6 agents)."""
    frozen_agents = registry_engine.list_agents()
    assert len(frozen_agents) == 6
    expected_frozen = [
        "communication_agent",
        "customer_agent",
        "finance_agent",
        "inventory_agent",
        "marketing_agent",
        "orchestrator"
    ]
    assert frozen_agents == sorted(expected_frozen)
    assert "voice_agent" not in frozen_agents


def test_all_twenty_five_capabilities_remain_unchanged():
    """Requirement: All 25 capabilities remain unchanged in both registries."""
    live_caps = runtime_registry.list_capabilities()
    frozen_caps = registry_engine.list_capabilities()
    assert len(live_caps) == 25
    assert len(frozen_caps) == 25
    assert live_caps == frozen_caps


def test_existing_worker_agent_routing_unaffected():
    """Requirement: Existing worker-agent routing continues functioning."""
    mappings = {
        "analyze_sales": "finance_agent",
        "compute_revenue_trend": "finance_agent",
        "summarize_expenses": "finance_agent",
        "list_pending_payments": "finance_agent",
        "estimate_campaign_cost": "finance_agent",
        "analyze_profit": "finance_agent",
        "detect_inactive_customers": "customer_agent",
        "segment_customers": "customer_agent",
        "get_purchase_history": "customer_agent",
        "update_customer_segment": "customer_agent",
        "get_stock_level": "inventory_agent",
        "detect_low_stock": "inventory_agent",
        "predict_stockout": "inventory_agent",
        "rank_product_movement": "inventory_agent",
        "prepare_reorder_list": "inventory_agent",
        "place_supplier_order": "inventory_agent",
        "create_offer": "marketing_agent",
        "generate_ad_copy": "marketing_agent",
        "measure_campaign_response": "marketing_agent",
        "prepare_message_batch": "communication_agent",
        "send_message_batch": "communication_agent",
        "check_delivery_status": "communication_agent",
        "publish_social_post": "communication_agent",
        "request_owner_clarification": "orchestrator",
        "compile_report": "orchestrator",
    }
    for cap_id, expected_agent in mappings.items():
        assert runtime_registry.resolve_agent_for_capability(cap_id) == expected_agent
        assert registry_engine.resolve_agent_for_capability(cap_id) == expected_agent


def test_voice_agent_has_no_tools_and_cannot_bypass_approval():
    """Requirement: Voice Agent cannot execute tools independently or bypass approval."""
    # Voice Agent owns no capabilities
    assert VOICE_AGENT_DEFINITION.capabilities == []

    # Voice Agent has no direct tools
    assert "voice_agent" not in runtime_registry._tools

    # Consequential actions still require approval
    assert runtime_registry.requires_approval("place_supplier_order") is True
    assert runtime_registry.requires_approval("send_message_batch") is True
    assert runtime_registry.requires_approval("update_customer_segment") is True


def test_health_endpoint_exposes_seven_agents():
    """Requirement: Live API health check exposes all 7 registered agents."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["registries"]["agents_count"] == 7
    assert "voice_agent" in data["registries"]["agents"]
    assert data["registries"]["capabilities_count"] == 25


def test_voice_agent_metadata_endpoint():
    """Requirement: GET /voice/agent exposes Agent 7 metadata."""
    response = client.get("/voice/agent")
    assert response.status_code == 200
    data = response.json()
    assert data["agent_id"] == "voice_agent"
    assert data["name"] == "Voice Agent"
    assert data["layer"] == "conversation_agent"
    assert data["registered_agents_count"] == 7
    assert data["telephony_enabled"] is False


def test_ambiguous_request_clarification_dialogue(auth_headers):
    """Requirement: Ambiguous request produces targeted clarification rather than guessed execution."""
    payload = {
        "text": "Adha update pannu.",
        "language_preference": "thanglish"
    }
    response = client.post("/voice/turn/text", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "NEEDS_CLARIFICATION"
    assert "update" in data["text_response"].lower() or "product" in data["text_response"].lower()
    # Confirm conversational clarification question
    assert "Endha item update pannanum?" in data["speakable_response"] or "details" in data["speakable_response"].lower()


def test_sixteen_frozen_hashes_byte_for_byte():
    """Requirement: All 16 frozen evaluation artifacts match their SHA-256 hashes byte-for-byte."""
    manifest_path = "results/phase5c/dev_calibration/experiment_freeze_manifest.json"
    assert os.path.exists(manifest_path), "Freeze manifest missing!"
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    assert len(manifest) == 16
    mismatches = []
    for rel_path, expected_hash in manifest.items():
        assert os.path.exists(rel_path), f"Frozen file missing: {rel_path}"
        actual_hash = hashlib.sha256(open(rel_path, "rb").read()).hexdigest()
        if actual_hash != expected_hash:
            mismatches.append(f"{rel_path}: expected {expected_hash}, got {actual_hash}")

    assert not mismatches, f"Frozen hash mismatches detected:\n" + "\n".join(mismatches)
