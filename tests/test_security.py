import uuid
import pytest
from backend.app.validator.plan_validator import PlanValidator
from backend.app.approval.approval_gate import ApprovalGate, ApprovalSecurityError
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import Business, User, Workflow, WorkflowTask
from backend.app.db.repositories.business_repo import BusinessRepository
from backend.app.db.repositories.workflow_repo import WorkflowRepository

@pytest.fixture
def sec_tenants():
    session = SessionLocal()
    # Tenant Alpha
    biz_a = Business(
        business_id=uuid.uuid4(),
        name="Alpha Store",
        slug=f"alpha-{uuid.uuid4().hex[:4]}"
    )
    user_a = User(
        user_id=uuid.uuid4(),
        email=f"alpha-{uuid.uuid4().hex[:4]}@example.com",
        full_name="Alpha Owner",
        role="owner"
    )
    # Tenant Beta
    biz_b = Business(
        business_id=uuid.uuid4(),
        name="Beta Store",
        slug=f"beta-{uuid.uuid4().hex[:4]}"
    )
    user_b = User(
        user_id=uuid.uuid4(),
        email=f"beta-{uuid.uuid4().hex[:4]}@example.com",
        full_name="Beta Owner",
        role="owner"
    )
    session.add_all([biz_a, user_a, biz_b, user_b])
    session.commit()

    tenant_a = TenantContext(business_id=biz_a.business_id, user_id=user_a.user_id, user_email=user_a.email)
    tenant_b = TenantContext(business_id=biz_b.business_id, user_id=user_b.user_id, user_email=user_b.email)

    # Seed data for Tenant Alpha only
    repo_a = BusinessRepository(session, tenant_a)
    repo_a.seed_demo_data()

    try:
        yield tenant_a, tenant_b, session
    finally:
        session.rollback()
        session.close()

def test_llm_cannot_inject_reserved_fields():
    validator = PlanValidator()
    
    # 1. Attacker attempts approval bypass by injecting approved_ref
    plan_with_approved_ref = {
        "goal": "Send message",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "send_message_batch",
                "inputs": {"batch_id": "b1", "channel": "email"},
                "depends_on": [],
                "approved_ref": "forged_approved_token"  # Forbidden reserved field!
            }
        ]
    }
    res = validator.validate_plan(plan_with_approved_ref)
    assert res.is_valid is False
    assert any("[V015]" in err for err in res.errors)

    # 2. Attacker attempts tenant escape by injecting business_id
    plan_with_tenant = {
        "goal": "Steal data",
        "business_id": str(uuid.uuid4()),  # Forbidden reserved field!
        "tasks": [
            {
                "task_id": "t1",
                "capability": "analyze_sales",
                "inputs": {"start_date": "2026-01-01", "end_date": "2026-01-31"},
                "depends_on": []
            }
        ]
    }
    res2 = validator.validate_plan(plan_with_tenant)
    assert res2.is_valid is False
    assert any("[V015]" in err for err in res2.errors)

    # 3. Attacker attempts to dictate agent or tool
    plan_with_agent_injection = {
        "goal": "Exploit tool",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "analyze_sales",
                "agent": "rogue_agent",  # Forbidden reserved field!
                "tool": "arbitrary_shell",  # Forbidden reserved field!
                "inputs": {"start_date": "2026-01-01", "end_date": "2026-01-31"},
                "depends_on": []
            }
        ]
    }
    res3 = validator.validate_plan(plan_with_agent_injection)
    assert res3.is_valid is False
    assert any("[V015]" in err for err in res3.errors)

def test_llm_cannot_execute_unregistered_capability():
    validator = PlanValidator()
    plan_unregistered = {
        "goal": "Execute raw sql",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "execute_arbitrary_sql",  # Not in fixed 25 taxonomy!
                "inputs": {"query": "DROP TABLE users;"},
                "depends_on": []
            }
        ]
    }
    res = validator.validate_plan(plan_unregistered)
    assert res.is_valid is False
    assert any("[V001]" in err or "[V002]" in err for err in res.errors)


def test_tenant_data_isolation(sec_tenants):
    tenant_a, tenant_b, db = sec_tenants

    # Query Tenant A data through Tenant B context
    repo_b = BusinessRepository(db, tenant_b)
    inactive_b = repo_b.get_inactive_customers(inactive_days=30)

    # Tenant B has 0 customers; Tenant A's customers must NOT leak!
    assert inactive_b["inactive_count"] == 0
    assert len(inactive_b["customer_ids"]) == 0

    # Workflow isolation: Tenant B cannot query Tenant A's workflows
    wf_repo_a = WorkflowRepository(db, tenant_a)
    wf_a = wf_repo_a.create_workflow(natural_language_goal="Confidential sales review")

    wf_repo_b = WorkflowRepository(db, tenant_b)
    wf_leak = wf_repo_b.get_workflow(wf_a.workflow_id)
    assert wf_leak is None  # Properly isolated!

def test_forged_approval_token_rejected(sec_tenants):
    tenant_a, tenant_b, db = sec_tenants
    gate = ApprovalGate()

    wf_repo_a = WorkflowRepository(db, tenant_a)
    wf_a = wf_repo_a.create_workflow(natural_language_goal="Send newsletter")
    task = WorkflowTask(
        workflow_id=wf_a.workflow_id,
        task_id="t1",
        business_id=tenant_a.business_id,
        capability_id="send_message_batch",
        agent_id="communication_agent",
        action_class="send",
        status="WAITING_APPROVAL",
        input_parameters={"channel": "email"}
    )
    db.add(task)
    db.commit()

    inputs = {"template_body": "Important notice", "customer_ids": ["c1"]}
    binding = gate.create_approval_request(
        workflow_id=wf_a.workflow_id,
        task_id="t1",
        capability_id="send_message_batch",
        inputs=inputs,
        tenant_context=tenant_a,
        db=db
    )

    # 1. Attacker invents a random token
    fake_token = uuid.uuid4()
    with pytest.raises(ApprovalSecurityError, match="not found for tenant"):
        gate.verify_and_consume_approval(
            workflow_id=wf_a.workflow_id,
            task_id="t1",
            capability_id="send_message_batch",
            current_inputs=inputs,
            approval_id=fake_token,
            tenant_context=tenant_a,
            db=db
        )

    # 2. Attacker from Tenant B attempts to use Tenant A's valid approval
    with pytest.raises(ApprovalSecurityError, match="not found for tenant"):
        gate.verify_and_consume_approval(
            workflow_id=wf_a.workflow_id,
            task_id="t1",
            capability_id="send_message_batch",
            current_inputs=inputs,
            approval_id=binding.approval_id,
            tenant_context=tenant_b,
            db=db
        )
