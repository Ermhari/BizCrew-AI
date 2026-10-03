import uuid
import pytest
from backend.app.tools.tool_runner import tool_runner
from backend.app.tools.base import ToolExecutionError
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal


@pytest.fixture
def test_ctx():
    return TenantContext(
        business_id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        user_email="test@store.local"
    )


@pytest.fixture
def db_sess():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def test_cost_calculator(test_ctx, db_sess):
    res = tool_runner.execute_tool(
        "cost_calculator",
        {"target_audience_size": 200, "channel": "email", "estimated_discount_cost_per_user": 0.5},
        test_ctx, "t1", "wf_1", db_sess
    )
    assert res["total_estimated_cost"] == 101.0
    assert res["is_within_budget"] is True


def test_template_renderer_hashes(test_ctx, db_sess):
    res = tool_runner.execute_tool(
        "template_renderer",
        {
            "channel": "email",
            "customer_ids": ["cust_001", "cust_002"],
            "template_body": "Special Promo 20% off!"
        },
        test_ctx, "t1", "wf_1", db_sess
    )
    assert "content_hash" in res
    assert "recipient_list_hash" in res
    assert len(res["content_hash"]) == 64
    assert res["recipient_count"] == 2


def test_failure_injection_timeout(test_ctx, db_sess):
    tool_runner.inject_failure("smtp_mailpit", "timeout")
    with pytest.raises(ToolExecutionError) as exc_info:
        tool_runner.execute_tool("smtp_mailpit", {"batch_id": "b1"}, test_ctx, "t1", "wf_1", db_sess)
    assert exc_info.value.is_transient is True
    assert exc_info.value.category == "timeout"

    # Reset failure injection
    tool_runner.inject_failure("smtp_mailpit", None)
    res = tool_runner.execute_tool("smtp_mailpit", {"batch_id": "b1"}, test_ctx, "t1", "wf_1", db_sess)
    assert res["status"] == "DISPATCHED"


def test_failure_injection_429(test_ctx, db_sess):
    tool_runner.inject_failure("whatsapp_simulator", "429")
    with pytest.raises(ToolExecutionError) as exc_info:
        tool_runner.execute_tool("whatsapp_simulator", {}, test_ctx, "t1", "wf_1", db_sess)
    assert exc_info.value.is_transient is True
    assert exc_info.value.category == "rate_limit"

    tool_runner.inject_failure("whatsapp_simulator", None)
