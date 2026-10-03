import uuid
import pytest
from backend.app.recovery.idempotency import IdempotencyService
from backend.app.recovery.reconciliation import ReconciliationService
from backend.app.recovery.retry_engine import RetryEngine
from backend.app.recovery.replanner import Replanner, ReplanLimitExceeded
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import Business, User, Workflow, WorkflowTask

@pytest.fixture
def recovery_env():
    session = SessionLocal()
    biz_id = uuid.uuid4()
    biz = Business(
        business_id=biz_id,
        name=f"Recovery Test Store {uuid.uuid4().hex[:6]}",
        slug=f"recov-{uuid.uuid4().hex[:6]}"
    )
    user = User(
        user_id=uuid.uuid4(),
        email=f"recovery-{uuid.uuid4().hex[:6]}@example.com",
        full_name="Recovery Tester",
        role="owner"
    )
    session.add_all([biz, user])
    session.commit()

    tenant = TenantContext(business_id=biz.business_id, user_id=user.user_id, user_email=user.email)

    wf = Workflow(
        workflow_id=uuid.uuid4(),
        business_id=biz.business_id,
        created_by_user_id=user.user_id,
        natural_language_goal="Test recovery and idempotency",
        status="RUNNING"
    )
    t1 = WorkflowTask(
        workflow_id=wf.workflow_id,
        task_id="t1",
        business_id=biz.business_id,
        capability_id="analyze_sales",
        agent_id="finance_agent",
        action_class="read",
        status="COMPLETED",
        input_parameters={"start_date": "2026-01-01", "end_date": "2026-01-31"}
    )
    t2 = WorkflowTask(
        workflow_id=wf.workflow_id,
        task_id="t2",
        business_id=biz.business_id,
        capability_id="send_message_batch",
        agent_id="communication_agent",
        action_class="send",
        status="RUNNING",
        input_parameters={"channel": "email"}
    )
    session.add_all([wf, t1, t2])
    session.commit()

    try:
        yield tenant, session, wf
    finally:
        session.rollback()
        session.close()

def test_stable_idempotency_keys(recovery_env):
    tenant, db, wf = recovery_env
    wf_id = wf.workflow_id
    task_id = "t2"
    recipient_id = "cust_001"

    key1 = IdempotencyService.build_recipient_key(wf_id, task_id, recipient_id)
    # Attempt 2 must yield the identical key! (Attempt number is NOT in the key)
    key2 = IdempotencyService.build_recipient_key(wf_id, task_id, recipient_id)
    assert key1 == key2
    assert key1 == f"{wf_id}:t2:cust_001"

def test_three_phase_idempotency_and_reconciliation(recovery_env):
    tenant, db, wf = recovery_env
    wf_id = wf.workflow_id
    task_id = "t2"
    recipient_id = "cust_002"
    key = IdempotencyService.build_recipient_key(wf_id, task_id, recipient_id)

    # 1. Phase 1: Record Intent
    intent = IdempotencyService.record_intent(
        workflow_id=wf_id,
        task_id=task_id,
        idempotency_key=key,
        operation_type="send_email",
        tenant_context=tenant,
        db=db,
        recipient_id=recipient_id
    )
    assert intent.status == "INTENT_RECORDED"

    # Reconciliation before dispatch: Should not be executed yet
    already_exec, status, payload = ReconciliationService.check_prior_execution(key, tenant, db)
    assert already_exec is False

    # 2. Phase 2: Dispatch executed outside DB transaction (simulated)
    # 3. Phase 3: Record Outcome
    ledger = IdempotencyService.record_outcome(
        idempotency_key=key,
        tool_id="smtp_mailpit",
        dispatch_status="SENT",
        tenant_context=tenant,
        db=db,
        external_reference_id="mailpit_msg_12345",
        response_payload={"message_id": "mailpit_msg_12345", "accepted": True}
    )
    assert ledger.dispatch_status == "DELIVERED"

    # Second check (e.g. after crash / restart): Reconciliation detects prior execution!
    already_exec, status, payload = ReconciliationService.check_prior_execution(key, tenant, db)
    assert already_exec is True
    assert status == "DELIVERED"
    assert payload["message_id"] == "mailpit_msg_12345"


def test_ambiguous_provider_state_halts_blind_retry(recovery_env):
    tenant, db, wf = recovery_env
    wf_id = wf.workflow_id
    task_id = "t2"
    recipient_id = "cust_003"
    key = IdempotencyService.build_recipient_key(wf_id, task_id, recipient_id)

    IdempotencyService.record_intent(wf_id, task_id, key, "send_email", tenant, db, recipient_id)
    # Provider timed out ambiguously
    IdempotencyService.record_outcome(
        idempotency_key=key,
        tool_id="smtp_mailpit",
        dispatch_status="AMBIGUOUS",
        tenant_context=tenant,
        db=db,
        error_details="Socket read timeout during delivery confirmation"
    )

    already_exec, status, payload = ReconciliationService.check_prior_execution(key, tenant, db)
    assert already_exec is True
    assert status == "PENDING_UNVERIFIED"

def test_bounded_retries_and_exponential_backoff():
    # Error categorization
    assert RetryEngine.categorize_error(Exception("Connection timeout to gateway")) == "transient"
    assert RetryEngine.categorize_error(Exception("HTTP 429 Too Many Requests")) == "transient"
    assert RetryEngine.categorize_error(Exception("Pydantic schema validation error on input")) == "schema"
    assert RetryEngine.categorize_error(Exception("Security error: cross-tenant boundary")) == "security"

    # Transient: up to 3 retries
    assert RetryEngine.can_retry("transient", current_retries=0) is True
    assert RetryEngine.can_retry("transient", current_retries=2) is True
    assert RetryEngine.can_retry("transient", current_retries=3) is False

    # Schema: up to 2 retries
    assert RetryEngine.can_retry("schema", current_retries=0) is True
    assert RetryEngine.can_retry("schema", current_retries=1) is True
    assert RetryEngine.can_retry("schema", current_retries=2) is False

    # Security / Fatal: 0 retries
    assert RetryEngine.can_retry("security", current_retries=0) is False
    assert RetryEngine.can_retry("fatal", current_retries=0) is False

    # Workflow total retry budget exhausted
    assert RetryEngine.can_retry("transient", current_retries=1, workflow_total_retries=10) is False

def test_bounded_replanning(recovery_env):
    tenant, db, wf = recovery_env

    new_tasks = [
        {"task_id": "t3", "capability": "compile_report", "inputs": {}}
    ]

    # First replan should succeed
    replan = Replanner.execute_replan(
        workflow_id=wf.workflow_id,
        failed_task_id="t2",
        error_message="SMTP unreachable after 3 retries",
        new_tasks=new_tasks,
        tenant_context=tenant,
        db=db,
        rationale="Report failure to owner via compile_report"
    )
    assert replan.triggering_task_id == "t2"
    assert "t1" in replan.preserved_task_ids
    assert "t3" in replan.new_task_ids

    # Second replan must be rejected! (Max 1 replan per workflow)
    with pytest.raises(ReplanLimitExceeded, match="Replan limit reached"):
        Replanner.execute_replan(
            workflow_id=wf.workflow_id,
            failed_task_id="t3",
            error_message="Another error",
            new_tasks=[{"task_id": "t4"}],
            tenant_context=tenant,
            db=db
        )

def test_replanning_cannot_re_execute_completed_tasks(recovery_env):
    tenant, db, wf = recovery_env

    # Attempting to re-run completed task t1 in the replan must fail
    with pytest.raises(ValueError, match="cannot re-execute completed tasks"):
        Replanner.execute_replan(
            workflow_id=wf.workflow_id,
            failed_task_id="t2",
            error_message="Some error",
            new_tasks=[{"task_id": "t1"}],  # t1 was already COMPLETED
            tenant_context=tenant,
            db=db
        )
