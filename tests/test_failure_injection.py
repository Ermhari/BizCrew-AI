import uuid
import pytest
from backend.app.tools.tool_runner import get_tool_runner
from backend.app.tools.base import ToolExecutionError
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.recovery.retry_engine import RetryEngine
from backend.app.verification.verification_engine import VerificationEngine
from backend.app.db.models.core import Business, User, Workflow

@pytest.fixture
def fi_env():
    session = SessionLocal()
    biz = Business(business_id=uuid.uuid4(), name="Failure Injection Biz", slug=f"fi-{uuid.uuid4().hex[:4]}")
    user = User(user_id=uuid.uuid4(), email=f"fi-{uuid.uuid4().hex[:4]}@test.local", full_name="FI User", role="owner")
    session.add_all([biz, user])
    session.commit()
    tenant = TenantContext(business_id=biz.business_id, user_id=user.user_id, user_email=user.email)
    wf = Workflow(workflow_id=uuid.uuid4(), business_id=biz.business_id, created_by_user_id=user.user_id, natural_language_goal="Test FI", status="RUNNING")
    session.add(wf)
    session.commit()
    runner = get_tool_runner()
    try:
        yield tenant, session, wf, runner
    finally:
        # Clear failure injections
        for tool_name in ["smtp_mailpit", "whatsapp_simulator", "llm_generate", "supplier_simulator"]:
            try:
                runner.inject_failure(tool_name, None)
            except Exception:
                pass
        session.rollback()
        session.close()

def test_failure_injection_timeout(fi_env):
    tenant, db, wf, runner = fi_env
    runner.inject_failure("smtp_mailpit", "timeout")

    with pytest.raises(ToolExecutionError) as exc_info:
        runner.execute_tool(
            tool_id="smtp_mailpit",
            params={"batch_id": "b1", "channel": "email"},
            tenant_context=tenant,
            task_id="t1",
            workflow_id=str(wf.workflow_id),
            db_session=db
        )
    assert "timeout" in str(exc_info.value).lower()
    # Retry engine must categorize as transient
    category = RetryEngine.categorize_error(exc_info.value)
    assert category == "transient"
    assert RetryEngine.can_retry(category, current_retries=0) is True

def test_failure_injection_429_rate_limit(fi_env):
    tenant, db, wf, runner = fi_env
    runner.inject_failure("whatsapp_simulator", "429")

    with pytest.raises(ToolExecutionError) as exc_info:
        runner.execute_tool(
            tool_id="whatsapp_simulator",
            params={"batch_id": "b1", "channel": "whatsapp"},
            tenant_context=tenant,
            task_id="t1",
            workflow_id=str(wf.workflow_id),
            db_session=db
        )
    assert "429" in str(exc_info.value)
    category = RetryEngine.categorize_error(exc_info.value)
    assert category == "transient"

def test_failure_injection_schema_error(fi_env):
    tenant, db, wf, runner = fi_env
    runner.inject_failure("llm_generate", "schema_error")

    with pytest.raises(ToolExecutionError) as exc_info:
        runner.execute_tool(
            tool_id="llm_generate",
            params={"offer_type": "percentage_discount", "discount_value": 15.0},
            tenant_context=tenant,
            task_id="t2",
            workflow_id=str(wf.workflow_id),
            db_session=db
        )
    assert "schema error" in str(exc_info.value).lower()
    category = RetryEngine.categorize_error(exc_info.value)
    assert category == "schema"
    assert RetryEngine.can_retry(category, current_retries=0) is True
    assert RetryEngine.can_retry(category, current_retries=2) is False  # Max 2

def test_failure_injection_tool_unavailable(fi_env):
    tenant, db, wf, runner = fi_env
    runner.inject_failure("supplier_simulator", "tool_unavailable")

    with pytest.raises(ToolExecutionError) as exc_info:
        runner.execute_tool(
            tool_id="supplier_simulator",
            params={"po_id": "PO123"},
            tenant_context=tenant,
            task_id="t3",
            workflow_id=str(wf.workflow_id),
            db_session=db
        )
    assert "tool unavailable" in str(exc_info.value).lower()

def test_failure_injection_silent_failure_caught_by_verification(fi_env):
    tenant, db, wf, runner = fi_env
    runner.inject_failure("smtp_mailpit", "silent_failure")

    # Tool executes without raising exception, but returns corrupted/empty output
    corrupted_output = runner.execute_tool(
        tool_id="smtp_mailpit",
        params={"batch_id": "b1", "channel": "email"},
        tenant_context=tenant,
        task_id="t4",
        workflow_id=str(wf.workflow_id),
        db_session=db
    )
    assert corrupted_output.get("status") == "SILENT_FAILURE"

    # Independent verification engine evaluates outcome
    verif = VerificationEngine()
    verif_res = verif.verify_task_outcome(
        workflow_id=wf.workflow_id,
        task_id="t4",
        capability_id="send_message_batch",
        inputs={"batch_id": "b1", "channel": "email"},
        output=corrupted_output,
        tenant_context=tenant,
        db=db
    )
    # The silent failure must be detected and caught by verification!
    assert verif_res.status in ("VERIFIED_FAILURE", "PENDING_UNVERIFIED")
