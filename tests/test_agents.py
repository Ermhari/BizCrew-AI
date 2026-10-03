import pytest
from backend.app.agents.agent_factory import get_agent
from backend.app.agents.base_agent import AgentExecutionError
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal

def test_agent_resolution_and_execution():
    agent = get_agent("finance_agent")
    assert agent.agent_id == "finance_agent"

    tenant = TenantContext(business_id="biz_agent_test")
    session = SessionLocal()
    try:
        # analyze_sales is owned by finance_agent using postgres_repo
        result = agent.execute(
            capability="analyze_sales",
            inputs={"start_date": "2026-01-01", "end_date": "2026-01-31"},
            tool_name="postgres_repo",
            tenant_context=tenant,
            task_id="t1",
            workflow_id="wf_agent_test",
            db_session=session
        )
        assert "total_gross_sales" in result
        assert "total_orders" in result
    finally:
        session.close()

def test_agent_rejects_unowned_capability():
    agent = get_agent("finance_agent")
    tenant = TenantContext(business_id="biz_agent_test")
    session = SessionLocal()
    try:
        with pytest.raises(AgentExecutionError, match="is assigned to 'customer_agent'"):
            agent.execute(
                capability="detect_inactive_customers",
                inputs={"inactive_days": 60},
                tool_name="postgres_repo",
                tenant_context=tenant,
                task_id="t1",
                workflow_id="wf_agent_test",
                db_session=session
            )
    finally:
        session.close()

def test_agent_rejects_unauthorized_tool():
    agent = get_agent("finance_agent")
    tenant = TenantContext(business_id="biz_agent_test")
    session = SessionLocal()
    try:
        with pytest.raises(AgentExecutionError, match="not authorized for capability"):
            agent.execute(
                capability="analyze_sales",
                inputs={"start_date": "2026-01-01", "end_date": "2026-01-31"},
                tool_name="smtp_mailpit",  # Not allowed for analyze_sales
                tenant_context=tenant,
                task_id="t1",
                workflow_id="wf_agent_test",
                db_session=session
            )
    finally:
        session.close()

