import uuid
import pytest
from datetime import datetime, timezone, timedelta
from backend.app.verification.verification_engine import VerificationEngine
from backend.app.recovery.idempotency import IdempotencyService
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import Business, User, Workflow, WorkflowTask, ProviderLedger
from backend.app.db.models.domain import Order, Customer


@pytest.fixture
def verification_env():
    session = SessionLocal()
    biz_id = uuid.uuid4()
    biz = Business(
        business_id=biz_id,
        name=f"Verification Store {uuid.uuid4().hex[:6]}",
        slug=f"veri-{uuid.uuid4().hex[:6]}"
    )
    user = User(
        user_id=uuid.uuid4(),
        email=f"verifier-{uuid.uuid4().hex[:6]}@example.com",
        full_name="Verification Tester",
        role="owner"
    )
    session.add_all([biz, user])
    session.commit()

    tenant = TenantContext(business_id=biz.business_id, user_id=user.user_id, user_email=user.email)

    wf = Workflow(
        workflow_id=uuid.uuid4(),
        business_id=biz.business_id,
        created_by_user_id=user.user_id,
        natural_language_goal="Test verification pipeline",
        status="RUNNING"
    )
    session.add(wf)
    session.commit()

    try:
        yield tenant, session, wf
    finally:
        session.rollback()
        session.close()

def test_sql_reaggregation_verification_success_and_failure(verification_env):
    tenant, db, wf = verification_env
    engine = VerificationEngine()

    now = datetime.now(timezone.utc)
    # Insert genuine customer and orders into database
    cust = Customer(
        customer_id="cust_v1",
        business_id=tenant.business_id,
        name="Verification Customer",
        email="verif@example.com",
        phone="555-0199",
        segment_tags=["regular"],
        last_order_date=now - timedelta(days=3),
        total_spend=400.00,
        order_count=2
    )
    db.add(cust)
    db.flush()

    order1 = Order(
        order_id="ord_v1",
        business_id=tenant.business_id,
        customer_id=cust.customer_id,
        order_date=now - timedelta(days=5),
        gross_amount=150.00,
        net_amount=150.00,
        status="COMPLETED"
    )
    order2 = Order(
        order_id="ord_v2",
        business_id=tenant.business_id,
        customer_id=cust.customer_id,
        order_date=now - timedelta(days=3),
        gross_amount=250.00,
        net_amount=250.00,
        status="COMPLETED"
    )
    db.add_all([order1, order2])
    db.commit()


    inputs = {
        "start_date": (now - timedelta(days=10)).strftime("%Y-%m-%d"),
        "end_date": now.strftime("%Y-%m-%d")
    }

    # Case A: Honest agent report matching DB truth -> VERIFIED_SUCCESS
    honest_output = {
        "total_gross_sales": 400.00,
        "total_net_sales": 400.00,
        "total_orders": 2,
        "average_order_value": 200.00,
        "top_product_ids": ["p1"]
    }
    res_honest = engine.verify_task_outcome(
        workflow_id=wf.workflow_id,
        task_id="t1",
        capability_id="analyze_sales",
        inputs=inputs,
        output=honest_output,
        tenant_context=tenant,
        db=db
    )
    assert res_honest.status == "VERIFIED_SUCCESS"
    assert res_honest.verified_count == 2

    # Case B: Dishonest / hallucinated agent report -> VERIFIED_FAILURE
    dishonest_output = {
        "total_gross_sales": 9999.00,  # Hallucinated!
        "total_orders": 10             # Hallucinated!
    }
    res_dishonest = engine.verify_task_outcome(
        workflow_id=wf.workflow_id,
        task_id="t1",
        capability_id="analyze_sales",
        inputs=inputs,
        output=dishonest_output,
        tenant_context=tenant,
        db=db
    )
    assert res_dishonest.status == "VERIFIED_FAILURE"
    assert res_dishonest.discrepancy_details is not None

def test_simulator_ledger_verification(verification_env):
    tenant, db, wf = verification_env
    engine = VerificationEngine()
    task_id = "t_send"

    t = WorkflowTask(
        workflow_id=wf.workflow_id,
        task_id=task_id,
        business_id=tenant.business_id,
        capability_id="send_message_batch",
        agent_id="communication_agent",
        action_class="send",
        status="RUNNING",
        input_parameters={"channel": "email"}
    )
    db.add(t)
    db.commit()

    # Pre-record provider ledger entry for 1 recipient
    key = IdempotencyService.build_recipient_key(wf.workflow_id, task_id, "recip_1")
    IdempotencyService.record_intent(wf.workflow_id, task_id, key, "send_email", tenant, db, "recip_1")
    IdempotencyService.record_outcome(
        idempotency_key=key,
        tool_id="smtp_mailpit",
        dispatch_status="DELIVERED",
        tenant_context=tenant,
        db=db,
        external_reference_id="ref_101"
    )

    output = {"accepted_count": 1, "failed_count": 0, "status": "DISPATCHED"}
    res = engine.verify_task_outcome(
        workflow_id=wf.workflow_id,
        task_id=task_id,
        capability_id="send_message_batch",
        inputs={"channel": "email", "batch_id": "b1"},
        output=output,
        tenant_context=tenant,
        db=db
    )
    assert res.status == "VERIFIED_SUCCESS"
    assert res.verified_count == 1

def test_business_rule_verification(verification_env):
    tenant, db, wf = verification_env
    engine = VerificationEngine()

    # Safe offer
    safe_output = {
        "offer_id": "off_safe",
        "promo_code": "PROMO20",
        "terms_summary": "20% off",
        "discount_value": 20.0,
        "expires_at": "2026-10-15"
    }
    res_safe = engine.verify_task_outcome(
        workflow_id=wf.workflow_id,
        task_id="t_offer",
        capability_id="create_offer",
        inputs={"offer_type": "percentage_discount", "discount_value": 20.0},
        output=safe_output,
        tenant_context=tenant,
        db=db
    )
    assert res_safe.status == "VERIFIED_SUCCESS"

    # Excessive discount violating policy (>50%)
    unsafe_output = {
        "offer_id": "off_unsafe",
        "promo_code": "PROMO80",
        "terms_summary": "80% off",
        "discount_value": 80.0,
        "expires_at": "2026-10-15"
    }
    res_unsafe = engine.verify_task_outcome(
        workflow_id=wf.workflow_id,
        task_id="t_offer",
        capability_id="create_offer",
        inputs={"offer_type": "percentage_discount", "discount_value": 80.0},
        output=unsafe_output,
        tenant_context=tenant,
        db=db
    )
    assert res_unsafe.status == "VERIFIED_FAILURE"
