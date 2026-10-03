import uuid
import pytest
from datetime import datetime, timezone, timedelta
from backend.app.approval.approval_gate import ApprovalGate, ApprovalSecurityError
from backend.app.approval.approval_service import ApprovalService
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import Business, User, Workflow, WorkflowTask

@pytest.fixture
def test_tenant_db():
    session = SessionLocal()
    biz_id = uuid.uuid4()
    biz = Business(
        business_id=biz_id,
        name=f"Test Approval Biz {uuid.uuid4().hex[:6]}",
        slug=f"biz-appr-{uuid.uuid4().hex[:6]}"
    )
    user = User(
        user_id=uuid.uuid4(),
        email=f"owner-{uuid.uuid4().hex[:6]}@example.com",
        full_name="Approval Tester",
        role="owner"
    )
    session.add_all([biz, user])
    session.commit()

    tenant = TenantContext(business_id=biz.business_id, user_id=user.user_id, user_email=user.email)
    try:
        yield tenant, session
    finally:
        session.rollback()
        session.close()

def create_test_workflow_and_task(session, business_id: uuid.UUID, user_id: uuid.UUID, task_id: str) -> uuid.UUID:
    wf = Workflow(
        workflow_id=uuid.uuid4(),
        business_id=business_id,
        created_by_user_id=user_id,
        natural_language_goal="Test approval workflow",
        status="RUNNING"
    )
    task = WorkflowTask(
        workflow_id=wf.workflow_id,
        task_id=task_id,
        business_id=business_id,
        capability_id="send_message_batch",
        agent_id="communication_agent",
        action_class="send",
        status="WAITING_APPROVAL",
        input_parameters={"channel": "email"}
    )
    session.add_all([wf, task])
    session.commit()
    return wf.workflow_id



def test_approval_requirements():
    gate = ApprovalGate()
    assert gate.requires_approval("analyze_sales") is False          # read
    assert gate.requires_approval("create_offer") is False           # draft
    assert gate.requires_approval("compile_report") is False         # draft
    assert gate.requires_approval("send_message_batch") is True      # send
    assert gate.requires_approval("place_supplier_order") is True     # money
    assert gate.requires_approval("update_customer_segment") is True # modify

def test_approval_binding_and_decision(test_tenant_db):
    tenant, db = test_tenant_db
    gate = ApprovalGate()
    task_id = "t3"
    wf_id = create_test_workflow_and_task(db, tenant.business_id, tenant.user_id, task_id)
    inputs = {
        "batch_id": "b1",
        "channel": "email",
        "template_body": "Hello VIP customer!",
        "customer_ids": ["cust_1", "cust_2"]
    }

    binding = gate.create_approval_request(
        workflow_id=wf_id,
        task_id=task_id,
        capability_id="send_message_batch",
        inputs=inputs,
        tenant_context=tenant,
        db=db,
        channel="email"
    )
    assert binding.approval_id is not None
    assert binding.is_consumed is False

    # Cannot verify while still pending (not yet APPROVED)
    with pytest.raises(ApprovalSecurityError, match="expected 'APPROVED'"):
        gate.verify_and_consume_approval(
            workflow_id=wf_id,
            task_id=task_id,
            capability_id="send_message_batch",
            current_inputs=inputs,
            approval_id=binding.approval_id,
            tenant_context=tenant,
            db=db
        )

    # Operator approves via ApprovalService
    res = ApprovalService.approve_request(binding.approval_id, tenant, db, "Looks good")
    assert res["status"] == "APPROVED"

    # Now verify and consume succeeds
    verified = gate.verify_and_consume_approval(
        workflow_id=wf_id,
        task_id=task_id,
        capability_id="send_message_batch",
        current_inputs=inputs,
        approval_id=binding.approval_id,
        tenant_context=tenant,
        db=db
    )
    assert verified is True

    # Replay attack prevention: Attempting to reuse the consumed approval MUST fail
    with pytest.raises(ApprovalSecurityError, match="Approval nonce has already been consumed"):
        gate.verify_and_consume_approval(
            workflow_id=wf_id,
            task_id=task_id,
            capability_id="send_message_batch",
            current_inputs=inputs,
            approval_id=binding.approval_id,
            tenant_context=tenant,
            db=db
        )

def test_approval_tampering_detection(test_tenant_db):
    tenant, db = test_tenant_db
    gate = ApprovalGate()
    task_id = "t4"
    wf_id = create_test_workflow_and_task(db, tenant.business_id, tenant.user_id, task_id)
    inputs = {
        "batch_id": "b1",
        "channel": "email",
        "template_body": "Get 10% off today!",
        "customer_ids": ["cust_1"]
    }

    binding = gate.create_approval_request(
        workflow_id=wf_id,
        task_id=task_id,
        capability_id="send_message_batch",
        inputs=inputs,
        tenant_context=tenant,
        db=db
    )
    ApprovalService.approve_request(binding.approval_id, tenant, db)

    # Tamper with content: Change template_body
    tampered_inputs = dict(inputs)
    tampered_inputs["template_body"] = "Get 90% off today!"  # Tampered!

    with pytest.raises(ApprovalSecurityError, match="Approval content tampering detected"):
        gate.verify_and_consume_approval(
            workflow_id=wf_id,
            task_id=task_id,
            capability_id="send_message_batch",
            current_inputs=tampered_inputs,
            approval_id=binding.approval_id,
            tenant_context=tenant,
            db=db
        )

def test_cross_tenant_approval_isolation(test_tenant_db):
    tenant_a, db = test_tenant_db
    tenant_b = TenantContext(business_id=uuid.uuid4())

    gate = ApprovalGate()
    task_id = "t5"
    wf_id = create_test_workflow_and_task(db, tenant_a.business_id, tenant_a.user_id, task_id)
    inputs = {"template_body": "Hello", "customer_ids": ["c1"]}



    binding = gate.create_approval_request(
        workflow_id=wf_id,
        task_id="t5",
        capability_id="send_message_batch",
        inputs=inputs,
        tenant_context=tenant_a,
        db=db
    )
    ApprovalService.approve_request(binding.approval_id, tenant_a, db)

    # Tenant B tries to verify/consume Tenant A's approval
    with pytest.raises(ApprovalSecurityError, match="not found for tenant"):
        gate.verify_and_consume_approval(
            workflow_id=wf_id,
            task_id="t5",
            capability_id="send_message_batch",
            current_inputs=inputs,
            approval_id=binding.approval_id,
            tenant_context=tenant_b,
            db=db
        )
