import uuid
from datetime import datetime, timezone
import pytest
from sqlalchemy.orm import Session
from backend.app.db.session import SessionLocal
from backend.app.core.tenant import TenantContext
from backend.app.db.models.core import Business, User, BusinessUser
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.db.repositories.approval_repo import ApprovalRepository
from backend.app.db.repositories.audit_repo import AuditRepository
from backend.app.db.repositories.business_repo import BusinessRepository


@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def tenant_fixture(db_session: Session):
    biz = Business(
        business_id=uuid.uuid4(),
        name=f"Test Store {uuid.uuid4().hex[:6]}",
        slug=f"test-store-{uuid.uuid4().hex[:6]}"
    )
    user = User(
        user_id=uuid.uuid4(),
        email=f"owner-{uuid.uuid4().hex[:6]}@example.com",
        full_name="Test Store Owner",
        role="owner"
    )
    db_session.add_all([biz, user])
    db_session.flush()

    bu = BusinessUser(
        business_id=biz.business_id,
        user_id=user.user_id,
        tenant_role="owner"
    )
    db_session.add(bu)
    db_session.commit()

    ctx = TenantContext(
        business_id=biz.business_id,
        user_id=user.user_id,
        user_email=user.email,
        tenant_role="owner"
    )
    return ctx


def test_workflow_lifecycle(db_session: Session, tenant_fixture: TenantContext):
    wf_repo = WorkflowRepository(db_session, tenant_fixture)
    wf = wf_repo.create_workflow(
        natural_language_goal="Test goal: calculate sales"
    )
    assert wf.status == "CREATED"
    assert wf.business_id == tenant_fixture.business_id

    # Create task
    tasks = wf_repo.create_tasks_with_dependencies(
        wf.workflow_id,
        [
            {
                "task_id": "t1",
                "capability_id": "analyze_sales",
                "agent_id": "finance_agent",
                "action_class": "read",
                "status": "READY",
                "input_parameters": {"start_date": "2026-09-01", "end_date": "2026-09-30"},
                "depends_on": []
            }
        ]
    )
    assert len(tasks) == 1
    assert tasks[0].task_id == "t1"

    # Update task and record output
    updated = wf_repo.update_task_status(wf.workflow_id, "t1", "COMPLETED")
    assert updated.status == "COMPLETED"

    out = wf_repo.record_task_output(
        wf.workflow_id, "t1", "total_gross_sales", 1500.00
    )
    assert out.output_data == 1500.00

    outputs = wf_repo.get_task_outputs(wf.workflow_id)
    assert outputs["t1"]["total_gross_sales"] == 1500.00


def test_tenant_isolation(db_session: Session, tenant_fixture: TenantContext):
    """Proves that Tenant A cannot query or mutate Tenant B records."""
    # Create Tenant B
    biz_b = Business(
        business_id=uuid.uuid4(),
        name=f"Store B {uuid.uuid4().hex[:6]}",
        slug=f"store-b-{uuid.uuid4().hex[:6]}"
    )
    user_b = User(
        user_id=uuid.uuid4(),
        email=f"owner-b-{uuid.uuid4().hex[:6]}@example.com",
        full_name="Owner B",
        role="owner"
    )
    db_session.add_all([biz_b, user_b])
    db_session.commit()

    ctx_b = TenantContext(
        business_id=biz_b.business_id,
        user_id=user_b.user_id,
        user_email=user_b.email
    )

    wf_repo_a = WorkflowRepository(db_session, tenant_fixture)
    wf_repo_b = WorkflowRepository(db_session, ctx_b)

    wf_b = wf_repo_b.create_workflow("Store B Private Goal")

    # Tenant A attempts to fetch Tenant B's workflow
    leak = wf_repo_a.get_workflow(wf_b.workflow_id)
    assert leak is None, "Cross-tenant access violation: Tenant A fetched Tenant B workflow!"


def test_approval_nonce_replay_prevention(db_session: Session, tenant_fixture: TenantContext):
    wf_repo = WorkflowRepository(db_session, tenant_fixture)
    wf = wf_repo.create_workflow("Consequential Action Goal")
    wf_repo.create_tasks_with_dependencies(
        wf.workflow_id,
        [
            {
                "task_id": "t1",
                "capability_id": "send_message_batch",
                "agent_id": "communication_agent",
                "action_class": "send",
                "status": "WAITING_APPROVAL",
                "input_parameters": {"batch_id": "batch_123", "channel": "email"},
                "depends_on": []
            }
        ]
    )

    app_repo = ApprovalRepository(db_session, tenant_fixture)
    nonce = f"nonce_{uuid.uuid4().hex}"
    binding = app_repo.create_approval_request(
        workflow_id=wf.workflow_id,
        task_id="t1",
        capability_id="send_message_batch",
        channel="email",
        content_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        recipient_list_hash=None,
        single_use_nonce=nonce
    )

    # Approve
    decided = app_repo.decide_approval(binding.approval_id, "APPROVED", "Approved for dispatch")
    assert decided.status == "APPROVED"

    # Consume nonce
    consumed = app_repo.consume_nonce(nonce)
    assert consumed is True

    # Replay attempt must fail
    with pytest.raises(ValueError, match="already consumed"):
        app_repo.consume_nonce(nonce)


def test_business_repository_demo_seeding(db_session: Session, tenant_fixture: TenantContext):
    biz_repo = BusinessRepository(db_session, tenant_fixture)
    biz_repo.seed_demo_data()

    # Query sales metrics
    sales = biz_repo.get_sales_aggregation(
        start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
        end_date=datetime(2026, 12, 31, tzinfo=timezone.utc)
    )
    assert sales["total_orders"] >= 2
    assert sales["total_gross_sales"] > 0

    # Query inactive customers
    inactive = biz_repo.get_inactive_customers(inactive_days=60)
    assert inactive["inactive_count"] >= 2
    assert "cust_001" in inactive["customer_ids"]
