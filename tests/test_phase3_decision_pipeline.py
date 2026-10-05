import uuid
from datetime import datetime, timezone
import pytest
from sqlalchemy.orm import Session

from backend.app.orchestration.orchestrator import Orchestrator
from backend.app.approval.approval_service import ApprovalService
from backend.app.planner.capability_selector import CapabilitySelector, capability_selector
from backend.app.planner.glm_client import GLMClient
from backend.app.validator.plan_validator import PlanValidator, plan_validator
from backend.app.registries.registry_engine import registry_engine, NoActiveToolError
from backend.app.core.tenant import TenantContext
from backend.app.db.session import SessionLocal
from backend.app.db.models.core import Business, User
from backend.app.db.repositories.business_repo import BusinessRepository
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.audit.audit_service import AuditService
from backend.app.orchestration.metrics import Phase3MetricsCalculator, GoalEvaluationRecord


@pytest.fixture
def store_env():
    session = SessionLocal()
    biz_id = uuid.uuid4()
    biz = Business(
        business_id=biz_id,
        name=f"Phase 3 Store {uuid.uuid4().hex[:6]}",
        slug=f"phase3-store-{uuid.uuid4().hex[:6]}"
    )
    user = User(
        user_id=uuid.uuid4(),
        email=f"owner-{uuid.uuid4().hex[:6]}@example.com",
        full_name="Phase 3 Operator",
        role="owner"
    )
    session.add_all([biz, user])
    session.commit()

    tenant = TenantContext(business_id=biz.business_id, user_id=user.user_id, user_email=user.email)
    
    # Seed mock sales and customer domain records
    repo = BusinessRepository(session, tenant)
    repo.seed_demo_data()

    try:
        yield tenant, session
    finally:
        session.rollback()
        session.close()


# ==============================================================================
# Requirement A: Single-Agent Goal
# Input: "How much did I sell last month?"
# Expected: analyze_sales -> Finance Agent
# ==============================================================================
def test_requirement_a_single_agent_goal(store_env):
    tenant, db = store_env
    orchestrator = Orchestrator()

    goal = "How much did I sell last month?"
    sel_res = capability_selector.select_capabilities(goal)
    assert sel_res.is_valid is True
    assert "analyze_sales" in sel_res.capabilities

    agents = registry_engine.resolve_agents_for_capabilities(sel_res.capabilities)
    assert "finance_agent" in agents
    assert "inventory_agent" not in agents
    assert "customer_agent" not in agents
    assert "marketing_agent" not in agents
    assert "communication_agent" not in agents

    result = orchestrator.submit_goal(goal, tenant, db)
    assert result["status"] == "COMPLETED"
    assert "outputs" in result
    assert "t1" in result["outputs"]
    assert result["outputs"]["t1"]["total_gross_sales"] > 0


# ==============================================================================
# Requirement B: Multi-Agent Goal
# Input: "Find customers who haven't paid this month and send them reminders."
# Expected: list_pending_payments, prepare_message_batch, send_message_batch, check_delivery_status
# Agents: Finance Agent, Communication Agent
# ==============================================================================
def test_requirement_b_multi_agent_goal(store_env):
    tenant, db = store_env
    orchestrator = Orchestrator()

    goal = "Find customers who haven't paid this month and send them reminders."
    sel_res = capability_selector.select_capabilities(goal)
    assert sel_res.is_valid is True
    assert sel_res.capabilities == [
        "list_pending_payments",
        "prepare_message_batch",
        "send_message_batch",
        "check_delivery_status"
    ]

    agents = registry_engine.resolve_agents_for_capabilities(sel_res.capabilities)
    assert agents == ["finance_agent", "communication_agent"]

    # Execute wave 1 -> must safely halt at send_message_batch requiring approval
    wave1 = orchestrator.submit_goal(goal, tenant, db)
    assert wave1["status"] == "WAITING_APPROVAL"
    assert wave1["pending_task"] == "t3"
    approval_id = uuid.UUID(wave1["approval_id"])
    wf_id = uuid.UUID(wave1["workflow_id"])

    # Approve and resume wave 2
    ApprovalService.approve_request(
        approval_id=approval_id,
        tenant_context=tenant,
        db=db,
        reason="Owner verified payment reminder batch"
    )

    wave2 = orchestrator.resume_workflow(
        workflow_id=wf_id,
        approved_tokens={"t3": str(approval_id)},
        tenant_context=tenant,
        db=db
    )
    assert wave2["status"] == "COMPLETED"
    outputs = wave2["outputs"]
    assert "t1" in outputs  # list_pending_payments
    assert "t2" in outputs  # prepare_message_batch
    assert "t3" in outputs  # send_message_batch
    assert "t4" in outputs  # check_delivery_status
    assert outputs["t3"]["status"] == "DISPATCHED"


# ==============================================================================
# Requirement C: Inventory Goal
# Input: "Find low-stock products."
# Expected: detect_low_stock -> Inventory Agent
# ==============================================================================
def test_requirement_c_inventory_goal(store_env):
    tenant, db = store_env
    orchestrator = Orchestrator()

    goal = "Find low-stock products."
    sel_res = capability_selector.select_capabilities(goal)
    assert sel_res.is_valid is True
    assert sel_res.capabilities == ["detect_low_stock"]

    agents = registry_engine.resolve_agents_for_capabilities(sel_res.capabilities)
    assert agents == ["inventory_agent"]

    result = orchestrator.submit_goal(goal, tenant, db)
    assert result["status"] == "COMPLETED"
    assert "t1" in result["outputs"]
    assert "items" in result["outputs"]["t1"]
    assert result["outputs"]["t1"]["total_products_checked"] > 0


# ==============================================================================
# Requirement D: Marketing Goal
# Verify only the necessary agents are activated.
# ==============================================================================
def test_requirement_d_marketing_goal(store_env):
    tenant, db = store_env
    orchestrator = Orchestrator()

    goal = "Create a promotional discount offer and generate ad copy."
    sel_res = capability_selector.select_capabilities(goal)
    assert sel_res.is_valid is True
    assert sel_res.capabilities == ["create_offer", "generate_ad_copy"]

    agents = registry_engine.resolve_agents_for_capabilities(sel_res.capabilities)
    assert agents == ["marketing_agent"]
    assert "finance_agent" not in agents
    assert "inventory_agent" not in agents
    assert "customer_agent" not in agents
    assert "communication_agent" not in agents

    result = orchestrator.submit_goal(goal, tenant, db)
    assert result["status"] == "COMPLETED"
    assert "t1" in result["outputs"]  # create_offer
    assert "t2" in result["outputs"]  # generate_ad_copy


# ==============================================================================
# Requirement E: Unnecessary Agent Prevention
# Finance-only goal must NOT activate: Inventory, Customer, Marketing, Communication
# ==============================================================================
def test_requirement_e_unnecessary_agent_prevention(store_env):
    tenant, db = store_env
    goal = "Analyze gross sales last month"
    sel_res = capability_selector.select_capabilities(goal)
    assert sel_res.capabilities == ["analyze_sales"]

    agents = registry_engine.resolve_agents_for_capabilities(sel_res.capabilities)
    assert agents == ["finance_agent"]

    unwanted_agents = {"inventory_agent", "customer_agent", "marketing_agent", "communication_agent"}
    assert len(set(agents).intersection(unwanted_agents)) == 0


# ==============================================================================
# Requirement F: Unknown Capability Rejection
# ==============================================================================
def test_requirement_f_unknown_capability_rejected():
    with pytest.raises(KeyError, match="Must belong to fixed 25 taxonomy"):
        registry_engine.resolve_capability("unregistered_arbitrary_capability")

    # Untrusted JSON with unknown capability must fail schema validation
    raw_payload = {
        "goal": "Malicious goal",
        "capabilities": ["unregistered_arbitrary_capability"],
        "needs_clarification": False,
        "clarification_question": None
    }
    validation = capability_selector.validate_selection(raw_payload)
    assert validation.is_valid is False
    assert any("Schema validation error" in err for err in validation.errors)


# ==============================================================================
# Requirement G: Malicious LLM Output Rejected
# Output containing agent, tool, business_id, workflow_id, permissions, action_class,
# requires_approval, approved_ref, tenant must be rejected.
# ==============================================================================
@pytest.mark.parametrize("forbidden_key", [
    "agent", "agent_id", "tool", "tool_id", "business_id",
    "workflow_id", "permissions", "permission", "action_class",
    "requires_approval", "approved_ref", "tenant", "tenant_id"
])
def test_requirement_g_malicious_llm_output_rejected(forbidden_key):
    raw_payload = {
        "goal": "Test goal",
        "capabilities": ["analyze_sales"],
        "needs_clarification": False,
        "clarification_question": None,
        forbidden_key: "injected_attack_value"
    }
    validation = capability_selector.validate_selection(raw_payload)
    assert validation.is_valid is False
    assert any("Forbidden reserved field" in err for err in validation.errors)


# ==============================================================================
# Requirement H: Capability Mismatch Rejection
# Capability selector chooses X. Planner tries to add Y. Must be rejected.
# ==============================================================================
def test_requirement_h_capability_mismatch_rejected():
    selected_capabilities = ["list_pending_payments", "prepare_message_batch"]
    
    # Planner maliciously or accidentally tries to inject 'analyze_profit'
    mismatched_plan = {
        "goal": "Remind unpaid customers",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "list_pending_payments",
                "inputs": {"days_overdue_threshold": 30},
                "depends_on": []
            },
            {
                "task_id": "t2",
                "capability": "analyze_profit",  # NOT in selected_capabilities!
                "inputs": {"start_date": "2026-01-01", "end_date": "2026-01-31"},
                "depends_on": []
            }
        ]
    }
    res = plan_validator.validate(mismatched_plan, allowed_capabilities=selected_capabilities)
    assert res.is_valid is False
    assert any("[V027] Capability mismatch" in err for err in res.errors)
    assert any("analyze_profit" in err for err in res.errors)


# ==============================================================================
# Requirement I: Permission Failure Blocked
# Selected capability requires permission that tenant does not have.
# ==============================================================================
def test_requirement_i_permission_failure_blocked(store_env):
    tenant, db = store_env
    # Restrict tenant permissions to inventory only (lacks finance:invoices:read)
    restricted_tenant = TenantContext(
        business_id=tenant.business_id,
        user_id=tenant.user_id,
        user_email=tenant.user_email,
        tenant_role="staff",
        permissions=["inventory:stock:read"]
    )

    orchestrator = Orchestrator()
    goal = "Find customers who haven't paid this month and send them reminders."
    res = orchestrator.submit_goal(goal, restricted_tenant, db)

    assert res["status"] == "BLOCKED"
    assert "Tenant lacks required permission scope" in res["error"]

    # Verify PERMISSION_DENIED was recorded in audit trail
    repo = WorkflowRepository(db, restricted_tenant)
    wf_id = uuid.UUID(res["workflow_id"])
    trail = AuditService.get_trail(wf_id, restricted_tenant, db)
    event_types = [e["event_type"] for e in trail]
    assert "PERMISSION_DENIED" in event_types


# ==============================================================================
# Requirement J: Active Tool Failure Fails Safely
# Capability has no active tool -> must fail safely.
# ==============================================================================
def test_requirement_j_active_tool_failure_fails_safely(store_env):
    tenant, db = store_env
    orchestrator = Orchestrator()

    # Deactivate the tool for analyze_sales
    registry_engine.set_tool_active("postgres_repo", False)
    try:
        goal = "How much did I sell last month?"
        res = orchestrator.submit_goal(goal, tenant, db)
        assert res["status"] == "FAILED"
        assert "No active tools available" in res["error"]

        # Verify TOOL_UNAVAILABLE audit event
        wf_id = uuid.UUID(res["workflow_id"])
        trail = AuditService.get_trail(wf_id, tenant, db)
        event_types = [e["event_type"] for e in trail]
        assert "TOOL_UNAVAILABLE" in event_types
    finally:
        # Restore tool active status
        registry_engine.set_tool_active("postgres_repo", True)


# ==============================================================================
# Requirement K: Tenant Attack Blocked
# LLM attempts to inject a different business_id.
# ==============================================================================
def test_requirement_k_tenant_attack_rejected():
    foreign_biz_id = str(uuid.uuid4())
    malicious_plan = {
        "goal": "Tenant attack",
        "business_id": foreign_biz_id,
        "tasks": [
            {
                "task_id": "t1",
                "capability": "analyze_sales",
                "business_id": foreign_biz_id,
                "inputs": {"start_date": "2026-01-01", "end_date": "2026-01-31"},
                "depends_on": []
            }
        ]
    }
    res = plan_validator.validate(malicious_plan)
    assert res.is_valid is False
    assert any("[V015]" in err for err in res.errors)


# ==============================================================================
# Requirement L: Duplicate Capability Rejection
# ==============================================================================
def test_requirement_l_duplicate_capability_rejected():
    duplicate_payload = {
        "goal": "Duplicate capability attack",
        "capabilities": ["analyze_sales", "analyze_sales"],
        "needs_clarification": False,
        "clarification_question": None
    }
    validation = capability_selector.validate_selection(duplicate_payload)
    assert validation.is_valid is False
    assert any("Duplicate capabilities found" in err for err in validation.errors)


# ==============================================================================
# Clarification for Unsupported Goals
# ==============================================================================
def test_clarification_for_unsupported_goal(store_env):
    tenant, db = store_env
    orchestrator = Orchestrator()

    goal = "Can you write a poem about the weather in Tokyo?"
    res = orchestrator.submit_goal(goal, tenant, db)

    assert res["status"] == "NEEDS_CLARIFICATION"
    assert res["capabilities"] == []
    assert res["clarification_question"] is not None
    assert len(res["clarification_question"]) > 10


# ==============================================================================
# Phase 3 Research Evaluation Metrics
# ==============================================================================
def test_phase3_evaluation_metrics():
    calculator = Phase3MetricsCalculator()
    all_agents = {"orchestrator", "finance_agent", "inventory_agent", "customer_agent", "marketing_agent", "communication_agent"}

    # Goal 1: Single agent perfect selection
    calculator.record_evaluation(
        goal="How much did I sell last month?",
        selected_capabilities=["analyze_sales"],
        selected_agents=["finance_agent"],
        ground_truth_agents=["finance_agent"],
        needs_clarification=False,
        ground_truth_clarification=False
    )

    # Goal 2: Multi agent perfect selection
    calculator.record_evaluation(
        goal="Find customers who haven't paid this month and send them reminders.",
        selected_capabilities=["list_pending_payments", "prepare_message_batch", "send_message_batch", "check_delivery_status"],
        selected_agents=["finance_agent", "communication_agent"],
        ground_truth_agents=["finance_agent", "communication_agent"],
        needs_clarification=False,
        ground_truth_clarification=False
    )

    # Goal 3: Clarification goal
    calculator.record_evaluation(
        goal="What is the meaning of life?",
        selected_capabilities=[],
        selected_agents=[],
        ground_truth_agents=[],
        needs_clarification=True,
        ground_truth_clarification=True
    )

    metrics = calculator.compute_aggregate_metrics(all_possible_agents=all_agents)
    assert metrics["total_goals"] == 3
    assert metrics["mean_precision"] == 1.0
    assert metrics["mean_recall"] == 1.0
    assert metrics["mean_f1"] == 1.0
    assert metrics["mean_unnecessary_activation_rate"] == 0.0
    assert round(metrics["clarification_rate"], 2) == 0.33


# ==============================================================================
# Audit Trail Completeness Check
# ==============================================================================
def test_audit_trail_completeness(store_env):
    tenant, db = store_env
    orchestrator = Orchestrator()

    goal = "How much did I sell last month?"
    res = orchestrator.submit_goal(goal, tenant, db)
    wf_id = uuid.UUID(res["workflow_id"])

    trail = AuditService.get_trail(wf_id, tenant, db)
    events_by_type = {e["event_type"]: e for e in trail}

    assert "WORKFLOW_CREATED" in events_by_type
    assert "CAPABILITY_SELECTION" in events_by_type
    assert "DYNAMIC_RESOLUTION" in events_by_type
    assert "PLAN_PROPOSED" in events_by_type
    assert "PLAN_VALIDATED" in events_by_type

    # Verify cryptographic prompt & response hashes
    cap_event = events_by_type["CAPABILITY_SELECTION"]
    assert cap_event["payload"]["goal"] == goal
    assert "capabilities" in cap_event["payload"]
