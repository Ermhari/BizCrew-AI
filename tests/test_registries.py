import pytest
from backend.app.registries.registry_engine import RegistryEngine, registry_engine
from backend.app.db.session import SessionLocal


def test_registry_count():
    assert len(registry_engine.list_capabilities()) == 25
    assert len(registry_engine.list_agents()) == 6


def test_control_plane_capabilities():
    assert registry_engine.resolve_agent_for_capability("request_owner_clarification") == "orchestrator"
    assert registry_engine.resolve_agent_for_capability("compile_report") == "orchestrator"
    assert registry_engine.get_action_class("request_owner_clarification") == "read"
    assert registry_engine.get_action_class("compile_report") == "draft"
    assert registry_engine.requires_approval("request_owner_clarification") is False
    assert registry_engine.requires_approval("compile_report") is False


def test_worker_agent_capabilities():
    assert registry_engine.resolve_agent_for_capability("analyze_sales") == "finance_agent"
    assert registry_engine.resolve_agent_for_capability("detect_inactive_customers") == "customer_agent"
    assert registry_engine.resolve_agent_for_capability("get_stock_level") == "inventory_agent"
    assert registry_engine.resolve_agent_for_capability("create_offer") == "marketing_agent"
    assert registry_engine.resolve_agent_for_capability("send_message_batch") == "communication_agent"


def test_action_classes_and_approval_derivation():
    # Approval required: send, money, modify
    assert registry_engine.get_action_class("send_message_batch") == "send"
    assert registry_engine.requires_approval("send_message_batch") is True

    assert registry_engine.get_action_class("place_supplier_order") == "money"
    assert registry_engine.requires_approval("place_supplier_order") is True

    assert registry_engine.get_action_class("update_customer_segment") == "modify"
    assert registry_engine.requires_approval("update_customer_segment") is True

    # Automatic: read, draft
    assert registry_engine.get_action_class("analyze_sales") == "read"
    assert registry_engine.requires_approval("analyze_sales") is False

    assert registry_engine.get_action_class("prepare_reorder_list") == "draft"
    assert registry_engine.requires_approval("prepare_reorder_list") is False


def test_tool_resolution():
    sales_tools = registry_engine.resolve_tools_for_capability("analyze_sales")
    assert "postgres_repo" in sales_tools

    msg_tools = registry_engine.resolve_tools_for_capability("send_message_batch")
    assert "smtp_mailpit" in msg_tools


def test_unknown_capability_rejected():
    with pytest.raises(KeyError, match="Must belong to fixed 25 taxonomy"):
        registry_engine.resolve_capability("invented_hack_capability")


def test_db_backed_registry_engine():
    session = SessionLocal()
    try:
        db_engine = RegistryEngine(session)
        assert len(db_engine.list_capabilities()) == 25
        assert len(db_engine.list_agents()) == 6
    finally:
        session.close()
