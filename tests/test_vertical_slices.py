import uuid
import pytest
from backend.app.orchestration.orchestrator import Orchestrator
from backend.app.approval.approval_service import ApprovalService
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import Business, User
from backend.app.db.repositories.business_repo import BusinessRepository

@pytest.fixture
def store_env():
    session = SessionLocal()
    biz_id = uuid.uuid4()
    biz = Business(
        business_id=biz_id,
        name=f"Main Street Retail {uuid.uuid4().hex[:6]}",
        slug=f"main-street-{uuid.uuid4().hex[:6]}"
    )
    user = User(
        user_id=uuid.uuid4(),
        email=f"owner-{uuid.uuid4().hex[:6]}@example.com",
        full_name="Sarah Owner",
        role="owner"
    )
    session.add_all([biz, user])
    session.commit()

    tenant = TenantContext(business_id=biz.business_id, user_id=user.user_id, user_email=user.email)
    
    # Seed mock sales and customer database domain records
    repo = BusinessRepository(session, tenant)
    repo.seed_demo_data()

    try:
        yield tenant, session
    finally:
        session.rollback()
        session.close()

def test_vertical_slice_a_sales_query(store_env):
    """
    Vertical Slice A:
    Goal: "How much did I sell last month?"
    Pipeline: Goal -> analyze_sales -> compile_report -> independent verification -> final report.
    Approval: No approval required (read + draft).
    """
    tenant, db = store_env
    orchestrator = Orchestrator()

    result = orchestrator.submit_goal(
        goal="How much did I sell last month?",
        tenant_context=tenant,
        db=db
    )

    assert result["status"] == "COMPLETED"
    assert "outputs" in result
    outputs = result["outputs"]

    # Verify task 1 (analyze_sales) outputs
    assert "t1" in outputs
    sales_data = outputs["t1"]
    assert "total_gross_sales" in sales_data
    assert "total_orders" in sales_data
    assert sales_data["total_gross_sales"] > 0
    assert sales_data["total_orders"] > 0

    # Verify task 2 (compile_report) outputs
    assert "t2" in outputs
    report_data = outputs["t2"]
    assert "report_id" in report_data
    assert "generated_content" in report_data
    assert "Sales" in report_data["generated_content"]


def test_vertical_slice_b_win_back_campaign(store_env):
    """
    Vertical Slice B:
    Goal: "Win back customers who haven't purchased recently."
    Pipeline:
      detect_inactive_customers -> create_offer -> prepare_message_batch ->
      WAITING_APPROVAL -> Operator Approve -> send_message_batch -> compile_report.
    """
    tenant, db = store_env
    orchestrator = Orchestrator()

    # Step 1: Submit goal and execute wave 1 (detect, offer, prepare)
    wave1_result = orchestrator.submit_goal(
        goal="Win back customers who haven't purchased recently.",
        tenant_context=tenant,
        db=db
    )

    # Must cleanly halt at WAITING_APPROVAL before any message is sent!
    assert wave1_result["status"] == "WAITING_APPROVAL"
    wf_id = uuid.UUID(wave1_result["workflow_id"])
    approval_id = uuid.UUID(wave1_result["approval_id"])
    pending_task = wave1_result["pending_task"]
    assert pending_task == "t4"  # send_message_batch

    # Step 2: Operator reviews and approves via ApprovalService
    approval_outcome = ApprovalService.approve_request(
        approval_id=approval_id,
        tenant_context=tenant,
        db=db,
        reason="Campaign text and audience verified by business owner"
    )
    assert approval_outcome["status"] == "APPROVED"

    # Step 3: Resume workflow execution wave 2 with approved token
    wave2_result = orchestrator.resume_workflow(
        workflow_id=wf_id,
        approved_tokens={pending_task: str(approval_id)},
        tenant_context=tenant,
        db=db
    )

    # Must complete successfully
    assert wave2_result["status"] == "COMPLETED"
    outputs = wave2_result["outputs"]

    # Verify all tasks succeeded
    assert "t1" in outputs  # detect_inactive_customers
    assert "t2" in outputs  # create_offer
    assert "t3" in outputs  # prepare_message_batch
    assert "t4" in outputs  # send_message_batch
    assert "t5" in outputs  # compile_report

    # Check send dispatch outcome
    send_out = outputs["t4"]
    assert send_out["status"] == "DISPATCHED"
    assert send_out["accepted_count"] > 0

    # Check report content
    report_out = outputs["t5"]
    assert "Customer Win-Back" in report_out["generated_content"]

