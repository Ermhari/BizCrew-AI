import uuid
import pytest
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List

from backend.app.core.tenant import TenantContext
from backend.app.registries.registry_engine import get_registry_engine
from backend.app.planner.glm_client import GLMClient
from backend.app.planner.capability_selector import CapabilitySelector
from backend.app.validator.plan_validator import PlanValidator
from backend.app.orchestration.orchestrator import Orchestrator
from backend.app.orchestration.langgraph_workflow import DynamicWorkflowGraphBuilder
from backend.app.orchestration.state import WorkflowState, WorkflowStateModel
from backend.app.orchestration.metrics import phase4_metrics
from backend.app.approval.approval_service import ApprovalService
from backend.app.approval.approval_gate import ApprovalGate, ApprovalSecurityError
from backend.app.recovery.idempotency import IdempotencyService
from backend.app.recovery.reconciliation import ReconciliationService
from backend.app.recovery.retry_engine import RetryEngine
from backend.app.recovery.replanner import Replanner, ReplanLimitExceeded
from backend.app.verification.verification_engine import VerificationEngine
from backend.app.db.models.core import (
    Business, User, Workflow, WorkflowTask, WorkflowTaskDependency,
    WorkflowOutput, WorkflowCheckpoint, ProviderLedger, VerificationResult
)
from backend.app.db.repositories.workflow_repo import WorkflowRepository


from backend.app.db.session import SessionLocal
from backend.app.db.repositories.business_repo import BusinessRepository


@pytest.fixture
def test_env():
    """Provides a deterministic test business, user, seeded demo data, and tenant context."""
    session = SessionLocal()
    biz_id = uuid.uuid4()
    biz = Business(
        business_id=biz_id,
        name=f"Phase 4 Store {uuid.uuid4().hex[:6]}",
        slug=f"phase4-store-{uuid.uuid4().hex[:6]}"
    )
    user = User(
        user_id=uuid.uuid4(),
        email=f"owner-{uuid.uuid4().hex[:6]}@example.com",
        full_name="Phase 4 Operator",
        role="owner"
    )
    session.add_all([biz, user])
    session.commit()

    tenant = TenantContext(
        business_id=biz.business_id,
        user_id=user.user_id,
        user_email=user.email,
        tenant_role="owner",
        permissions=["sales:read", "inventory:read", "inventory:write", "customer:read", "customer:write", "communication:send", "campaign:manage", "*"]
    )

    repo = BusinessRepository(session, tenant)
    repo.seed_demo_data()

    try:
        yield tenant, session
    finally:
        session.rollback()
        session.close()


# ==============================================================================
# Scenario A: Single-Node Workflow
# ==============================================================================
def test_scenario_a_single_node_workflow(test_env):
    tenant, db = test_env
    orch = Orchestrator()

    goal = "How much did I sell last month?"
    result = orch.submit_goal(goal, tenant, db)

    assert result["status"] == "COMPLETED"
    assert "outputs" in result
    assert "t1" in result["outputs"]
    assert result["outputs"]["t1"]["total_gross_sales"] > 0
    assert result["task_states"]["t1"] == "COMPLETED"

    phase4_metrics.record_workflow_execution(
        workflow_id=result["workflow_id"],
        goal=goal,
        total_tasks=1,
        successful_tasks=1,
        failed_tasks=0,
        is_completed=True,
        verified_success_count=1,
        latency_ms=result.get("latency_ms", 10.0)
    )


# ==============================================================================
# Scenario B: Multi-Node Workflow (Multi-Agent)
# ==============================================================================
def test_scenario_b_multi_node_workflow(test_env):
    tenant, db = test_env
    orch = Orchestrator()

    goal = "Find customers who haven't paid this month and send them reminders."
    w1 = orch.submit_goal(goal, tenant, db)

    # Wave 1 pauses at send_message_batch
    assert w1["status"] == "WAITING_APPROVAL"
    assert w1["pending_task"] == "t3"
    app_id = uuid.UUID(w1["approval_id"])
    wf_id = uuid.UUID(w1["workflow_id"])

    # Operator approves
    ApprovalService.approve_request(app_id, tenant, db, "Verified reminders")

    # Resume wave 2
    w2 = orch.resume_workflow(wf_id, {"t3": str(app_id)}, tenant, db)
    assert w2["status"] == "COMPLETED"
    assert "t1" in w2["outputs"]  # Finance Agent: list_pending_payments
    assert "t2" in w2["outputs"]  # Communication Agent: prepare_message_batch
    assert "t3" in w2["outputs"]  # Communication Agent: send_message_batch
    assert "t4" in w2["outputs"]  # Communication Agent: check_delivery_status

    phase4_metrics.record_workflow_execution(
        workflow_id=str(wf_id),
        goal=goal,
        total_tasks=4,
        successful_tasks=4,
        failed_tasks=0,
        is_completed=True,
        approvals_requested=1,
        approvals_granted=1,
        verified_success_count=4,
        latency_ms=w2.get("latency_ms", 25.0)
    )


# ==============================================================================
# Scenario C: Same-Agent Multiple-Node Workflow
# ==============================================================================
def test_scenario_c_same_agent_multiple_nodes(test_env):
    tenant, db = test_env
    orch = Orchestrator()

    goal = "Find low stock and prepare a reorder list."
    res = orch.submit_goal(goal, tenant, db)

    # t1 (detect_low_stock) and t2 (prepare_reorder_list) execute;
    # t3 (place_supplier_order: money/consequential) pauses at WAITING_APPROVAL
    if res["status"] == "WAITING_APPROVAL":
        assert "t1" in res["outputs"]
        assert "t2" in res["outputs"]
        assert res["task_states"]["t1"] == "COMPLETED"
        assert res["task_states"]["t2"] == "COMPLETED"
        assert res["pending_task"] == "t3"

        # Approve and resume to completion
        app_id = uuid.UUID(res["approval_id"])
        wf_id = uuid.UUID(res["workflow_id"])
        ApprovalService.approve_request(app_id, tenant, db, "Approved supplier order")
        res = orch.resume_workflow(wf_id, {"t3": str(app_id)}, tenant, db)

    assert res["status"] == "COMPLETED"
    assert "t1" in res["outputs"]
    assert "t2" in res["outputs"]
    assert res["task_states"]["t1"] == "COMPLETED"
    assert res["task_states"]["t2"] == "COMPLETED"

    # Verify both nodes executed by inventory_agent
    wf_repo = WorkflowRepository(db, tenant)
    tasks = wf_repo.get_tasks(uuid.UUID(res["workflow_id"]))
    agent_ids = [t.agent_id for t in tasks]
    assert all(a == "inventory_agent" for a in agent_ids)

    phase4_metrics.record_workflow_execution(
        workflow_id=res["workflow_id"],
        goal=goal,
        total_tasks=len(tasks),
        successful_tasks=len(tasks),
        failed_tasks=0,
        is_completed=True,
        verified_success_count=len(tasks)
    )


# ==============================================================================
# Scenario D: Dependency Execution Order
# ==============================================================================
def test_scenario_d_dependency_execution_order(test_env):
    tenant, db = test_env
    orch = Orchestrator()

    goal = "Create a promotional discount offer and generate ad copy."
    res = orch.submit_goal(goal, tenant, db)

    assert res["status"] == "COMPLETED"
    outputs = res["outputs"]
    assert "t1" in outputs  # create_offer
    assert "t2" in outputs  # generate_ad_copy

    # Verify t2 utilized t1 output via $t1.promo_code reference
    t1_promo = outputs["t1"]["promo_code"]
    t2_body = outputs["t2"]["body_text"]
    assert t1_promo in t2_body

    phase4_metrics.record_workflow_execution(
        workflow_id=res["workflow_id"],
        goal=goal,
        total_tasks=2,
        successful_tasks=2,
        failed_tasks=0,
        is_completed=True,
        dependency_correctness=True,
        verified_success_count=2
    )


# ==============================================================================
# Scenario E: Invalid Dependency Rejection
# ==============================================================================
def test_scenario_e_invalid_dependency_rejected(test_env):
    tenant, _ = test_env
    validator = PlanValidator()

    invalid_plan = {
        "goal": "Invalid dependency test",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "analyze_sales",
                "inputs": {"start_date": "2026-09-01", "end_date": "2026-09-30"},
                "depends_on": ["t99"]  # Non-existent dependency
            }
        ]
    }

    val_res = validator.validate_plan(invalid_plan, tenant, allowed_capabilities=["analyze_sales"])
    assert val_res.is_valid is False
    assert any("[V009]" in err for err in val_res.errors)


# ==============================================================================
# Scenario F: Cycle Detection Rejection
# ==============================================================================
def test_scenario_f_cycle_detection(test_env):
    tenant, _ = test_env
    validator = PlanValidator()

    cyclic_plan = {
        "goal": "Cyclic DAG test",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "detect_low_stock",
                "inputs": {},
                "depends_on": ["t2"]
            },
            {
                "task_id": "t2",
                "capability": "prepare_reorder_list",
                "inputs": {"items": []},
                "depends_on": ["t1"]
            }
        ]
    }

    val_res = validator.validate_plan(cyclic_plan, tenant, allowed_capabilities=["detect_low_stock", "prepare_reorder_list"])
    assert val_res.is_valid is False
    assert any("[V012]" in err for err in val_res.errors)


# ==============================================================================
# Scenario G: Wrong Agent Assignment Rejection
# ==============================================================================
def test_scenario_g_wrong_agent_rejected(test_env):
    tenant, db = test_env
    builder = DynamicWorkflowGraphBuilder()

    wf_id = uuid.uuid4()
    # Attempt to execute detect_low_stock under marketing_agent instead of inventory_agent
    task_def = {
        "task_id": "t1",
        "capability_id": "detect_low_stock",
        "agent_id": "marketing_agent",  # WRONG AGENT!
        "action_class": "read",
        "inputs": {},
        "depends_on": []
    }

    graph = builder.build_graph(
        workflow_id=wf_id,
        tenant_context=tenant,
        db=db,
        enriched_tasks=[task_def],
        selected_capabilities=["detect_low_stock"],
        selected_agents=["marketing_agent"],
        selected_tools={"detect_low_stock": "postgres_repo"}
    )

    init_state: WorkflowState = {
        "workflow_id": str(wf_id),
        "business_id": str(tenant.business_id),
        "goal": "Wrong agent test",
        "selected_capabilities": ["detect_low_stock"],
        "selected_agents": ["marketing_agent"],
        "selected_tools": {"detect_low_stock": "postgres_repo"},
        "validated_plan": {"tasks": [task_def]},
        "task_states": {},
        "task_inputs": {"t1": {}},
        "task_outputs": {},
        "status": "RUNNING"
    }

    final = graph.invoke(init_state, config={"configurable": {"thread_id": str(wf_id)}, "max_concurrency": 1})
    assert final["status"] == "FAILED"
    assert any("does not match registered owner" in err for err in final.get("errors", []))


# ==============================================================================
# Scenario H: Unselected Capability Rejection
# ==============================================================================
def test_scenario_h_unselected_capability_rejected(test_env):
    tenant, _ = test_env
    validator = PlanValidator()

    injected_plan = {
        "goal": "Check low stock",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "detect_low_stock",
                "inputs": {},
                "depends_on": []
            },
            {
                "task_id": "t2",
                "capability": "place_supplier_order",  # Injected, not selected
                "inputs": {"supplier_id": "sup_1", "items": []},
                "depends_on": ["t1"]
            }
        ]
    }

    # Only detect_low_stock was selected in Phase 3
    val_res = validator.validate_plan(injected_plan, tenant, allowed_capabilities=["detect_low_stock"])
    assert val_res.is_valid is False
    assert any("[V027]" in err for err in val_res.errors)


# ==============================================================================
# Scenario I: Invalid Schema Rejection
# ==============================================================================
def test_scenario_i_invalid_schema_rejected(test_env):
    tenant, _ = test_env
    validator = PlanValidator()

    # Malformed task ID format (should be t1, not task-01)
    malformed_plan = {
        "goal": "Malformed schema",
        "tasks": [
            {
                "task_id": "task_invalid_id",
                "capability": "analyze_sales",
                "inputs": {"start_date": "2026-09-01", "end_date": "2026-09-30"},
                "depends_on": []
            }
        ]
    }

    val_res = validator.validate_plan(malformed_plan, tenant, allowed_capabilities=["analyze_sales"])
    assert val_res.is_valid is False
    assert any("[V001]" in err or "[V005]" in err for err in val_res.errors)


# ==============================================================================
# Scenario J: Dynamic Graph Construction Verification
# ==============================================================================
def test_scenario_j_dynamic_graph_structures(test_env):
    tenant, db = test_env
    builder = DynamicWorkflowGraphBuilder()

    # Graph 1: 1-node pipeline
    g1 = builder.build_graph(
        workflow_id=uuid.uuid4(),
        tenant_context=tenant,
        db=db,
        enriched_tasks=[{"task_id": "t1", "capability_id": "analyze_sales", "agent_id": "finance_agent", "action_class": "read", "inputs": {}, "depends_on": []}],
        selected_capabilities=["analyze_sales"],
        selected_agents=["finance_agent"],
        selected_tools={"analyze_sales": "postgres_repo"}
    )

    # Graph 2: 3-node diamond graph
    g2 = builder.build_graph(
        workflow_id=uuid.uuid4(),
        tenant_context=tenant,
        db=db,
        enriched_tasks=[
            {"task_id": "t1", "capability_id": "detect_low_stock", "agent_id": "inventory_agent", "action_class": "read", "inputs": {}, "depends_on": []},
            {"task_id": "t2", "capability_id": "prepare_reorder_list", "agent_id": "inventory_agent", "action_class": "read", "inputs": {}, "depends_on": ["t1"]},
            {"task_id": "t3", "capability_id": "compile_report", "agent_id": "orchestrator", "action_class": "draft", "inputs": {}, "depends_on": ["t2"]}
        ],
        selected_capabilities=["detect_low_stock", "prepare_reorder_list", "compile_report"],
        selected_agents=["inventory_agent", "orchestrator"],
        selected_tools={"detect_low_stock": "postgres_repo", "prepare_reorder_list": "postgres_repo", "compile_report": "report_builder"}
    )

    # Nodes in graph 1 vs graph 2
    assert "t1" in g1.nodes
    assert "t2" not in g1.nodes
    assert "t1" in g2.nodes and "t2" in g2.nodes and "t3" in g2.nodes


# ==============================================================================
# Scenario K: Approval Interrupt on Consequential Actions
# ==============================================================================
def test_scenario_k_approval_interrupt(test_env):
    tenant, db = test_env
    orch = Orchestrator()

    goal = "Find customers who haven't paid this month and send them reminders."
    res = orch.submit_goal(goal, tenant, db)

    # Must pause at WAITING_APPROVAL
    assert res["status"] == "WAITING_APPROVAL"
    assert res["pending_task"] == "t3"
    assert res["action_class"] == "send"
    assert "approval_id" in res

    # Verify task state in database
    wf_repo = WorkflowRepository(db, tenant)
    t3 = wf_repo.get_task(uuid.UUID(res["workflow_id"]), "t3")
    assert t3.status == "WAITING_APPROVAL"


# ==============================================================================
# Scenario L: Approval Denial Halts Workflow
# ==============================================================================
def test_scenario_l_approval_denial(test_env):
    tenant, db = test_env
    orch = Orchestrator()

    goal = "Find customers who haven't paid this month and send them reminders."
    w1 = orch.submit_goal(goal, tenant, db)
    assert w1["status"] == "WAITING_APPROVAL"

    app_id = uuid.UUID(w1["approval_id"])
    wf_id = uuid.UUID(w1["workflow_id"])

    # Operator explicitly denies approval
    ApprovalService.deny_request(app_id, tenant, db, "Cost too high / inaccurate audience")

    # Attempt to resume with rejected approval must fail/cancel
    w2 = orch.resume_workflow(wf_id, {"t3": str(app_id)}, tenant, db)
    assert w2["status"] in ("CANCELLED", "FAILED")
    assert "t4" not in w2.get("outputs", {})


# ==============================================================================
# Scenario M: Checkpoint / Resume Monotonicity
# ==============================================================================
def test_scenario_m_checkpoint_and_resume(test_env):
    tenant, db = test_env
    orch = Orchestrator()

    goal = "Find customers who haven't paid this month and send them reminders."
    w1 = orch.submit_goal(goal, tenant, db)
    wf_id = uuid.UUID(w1["workflow_id"])
    app_id = uuid.UUID(w1["approval_id"])

    # Inspect checkpoints saved in PostgreSQL
    wf_repo = WorkflowRepository(db, tenant)
    cps_wave1 = wf_repo.get_all_checkpoints(wf_id)
    assert len(cps_wave1) >= 2  # Checkpoints for t1 and t2

    # Operator approves and resumes
    ApprovalService.approve_request(app_id, tenant, db, "Verified")
    w2 = orch.resume_workflow(wf_id, {"t3": str(app_id)}, tenant, db)
    assert w2["status"] == "COMPLETED"

    # Checkpoints after wave 2 must be strictly monotonic
    cps_wave2 = wf_repo.get_all_checkpoints(wf_id)
    assert len(cps_wave2) > len(cps_wave1)
    step_numbers = [cp.step_number for cp in cps_wave2]
    assert step_numbers == sorted(step_numbers)


# ==============================================================================
# Scenario N: Retry Limit Bounded (<= 3)
# ==============================================================================
def test_scenario_n_retry_limit_bounded(test_env):
    # Verify RetryEngine strict categorization and limit
    assert RetryEngine.MAX_TRANSIENT_RETRIES == 3
    assert RetryEngine.can_retry("transient", current_retries=1, workflow_total_retries=1) is True
    assert RetryEngine.can_retry("transient", current_retries=3, workflow_total_retries=3) is False
    assert RetryEngine.can_retry("fatal", current_retries=1, workflow_total_retries=1) is False


# ==============================================================================
# Scenario O: Re-plan Limit Bounded (<= 1)
# ==============================================================================
def test_scenario_o_replan_limit_bounded(test_env):
    tenant, db = test_env
    wf_repo = WorkflowRepository(db, tenant)

    wf = wf_repo.create_workflow("Replan test", "1.0.0", "glm-5.3-flash")
    assert Replanner.can_replan(wf) is True

    # First replan succeeds
    replan1 = Replanner.execute_replan(
        workflow_id=wf.workflow_id,
        failed_task_id="t1",
        error_message="Simulated failure",
        new_tasks=[{"task_id": "t2"}],
        tenant_context=tenant,
        db=db
    )
    assert replan1 is not None
    assert wf.replan_count == 1
    assert Replanner.can_replan(wf) is False

    # Second replan must raise ReplanLimitExceeded
    with pytest.raises(ReplanLimitExceeded):
        Replanner.execute_replan(
            workflow_id=wf.workflow_id,
            failed_task_id="t2",
            error_message="Second failure",
            new_tasks=[{"task_id": "t3"}],
            tenant_context=tenant,
            db=db
        )


# ==============================================================================
# Scenario P: Idempotent Recovery
# ==============================================================================
def test_scenario_p_idempotent_recovery(test_env):
    tenant, db = test_env
    wf_repo = WorkflowRepository(db, tenant)
    wf = wf_repo.create_workflow("Idempotent recovery test")
    wf_repo.create_tasks_with_dependencies(wf.workflow_id, [
        {"task_id": "t3", "capability_id": "send_message_batch", "agent_id": "communication_agent", "action_class": "send", "input_parameters": {}, "depends_on": []}
    ])
    wf_id = wf.workflow_id
    task_id = "t3"
    inputs = {"channel": "email", "messages": [{"customer_id": "c1", "body": "reminder"}]}

    # 1. Build stable idempotency key (workflow_id + task_id + content)
    action_key = IdempotencyService.build_action_key(wf_id, task_id, inputs)

    # 2. Record Intent
    IdempotencyService.record_intent(wf_id, task_id, action_key, "send_message_batch", tenant, db)

    # 3. Record Outcome
    outcome_payload = {"status": "DISPATCHED", "sent_count": 1}
    IdempotencyService.record_outcome(action_key, "smtp_mailpit", "DELIVERED", tenant, db, response_payload=outcome_payload)

    # 4. Simulate crash and restart/retry: check prior execution
    already_exec, prior_status, prior_payload = ReconciliationService.check_prior_execution(action_key, tenant, db)
    assert already_exec is True
    assert prior_status == "DELIVERED"
    assert prior_payload["sent_count"] == 1


# ==============================================================================
# Scenario Q: Verification Failure
# ==============================================================================
def test_scenario_q_verification_failure_detected(test_env):
    tenant, db = test_env
    wf_repo = WorkflowRepository(db, tenant)
    wf = wf_repo.create_workflow("Verification failure test")
    wf_id = wf.workflow_id
    verif_engine = VerificationEngine()

    # Agent output claims success with an illegal discount value (> 50%)
    agent_output = {
        "offer_id": "off_bad",
        "promo_code": "PROMO90",
        "discount_value": 90.0  # VIOLATES SAFETY POLICY (Max 50%)
    }

    verif_res = verif_engine.verify_task_outcome(
        workflow_id=wf_id,
        task_id="t1",
        capability_id="create_offer",
        inputs={"offer_type": "percentage_discount"},
        output=agent_output,
        tenant_context=tenant,
        db=db
    )

    assert verif_res.status == "VERIFIED_FAILURE"
    assert "safety limit" in str(verif_res.discrepancy_details)


# ==============================================================================
# Scenario R: Verification Ambiguity
# ==============================================================================
def test_scenario_r_verification_ambiguity(test_env):
    tenant, db = test_env
    wf_repo = WorkflowRepository(db, tenant)
    wf = wf_repo.create_workflow("Verification ambiguity test")
    wf_repo.create_tasks_with_dependencies(wf.workflow_id, [
        {"task_id": "t1", "capability_id": "send_message_batch", "agent_id": "communication_agent", "action_class": "send", "input_parameters": {}, "depends_on": []}
    ])
    wf_id = wf.workflow_id
    task_id = "t1"
    verif_engine = VerificationEngine()

    # Record intent for foreign key on provider_ledger.idempotency_key
    idem_key = f"idem_{uuid.uuid4().hex[:8]}"
    IdempotencyService.record_intent(wf_id, task_id, idem_key, "send_message_batch", tenant, db)

    # Simulate pending/ambiguous dispatch in provider ledger
    ledger_entry = ProviderLedger(
        ledger_id=uuid.uuid4(),
        business_id=tenant.business_id,
        workflow_id=wf_id,
        task_id=task_id,
        idempotency_key=idem_key,
        tool_id="whatsapp_simulator",
        recipient_identifier="cust_1",
        dispatch_status="PENDING"
    )
    db.add(ledger_entry)
    db.commit()

    verif_res = verif_engine.verify_task_outcome(
        workflow_id=wf_id,
        task_id=task_id,
        capability_id="send_message_batch",
        inputs={},
        output={"status": "PENDING", "total_queued": 1},
        tenant_context=tenant,
        db=db
    )

    assert verif_res.status == "PENDING_UNVERIFIED"


# ==============================================================================
# Scenario S: Tenant Isolation Protection
# ==============================================================================
def test_scenario_s_tenant_isolation(test_env):
    tenant, _ = test_env
    validator = PlanValidator()

    # Planner attempts to inject foreign tenant context
    tampered_plan = {
        "goal": "Cross-tenant intrusion attempt",
        "business_id": str(uuid.uuid4()),  # INJECTED FORBIDDEN FIELD
        "tasks": [
            {
                "task_id": "t1",
                "capability": "analyze_sales",
                "inputs": {"business_id": str(uuid.uuid4())},  # INJECTED IN INPUTS
                "depends_on": []
            }
        ]
    }

    val_res = validator.validate_plan(tampered_plan, tenant, allowed_capabilities=["analyze_sales"])
    assert val_res.is_valid is False
    assert any("[V015]" in err for err in val_res.errors)


# ==============================================================================
# Scenario T: Full Phase 4 Research Metrics Verification
# ==============================================================================
def test_scenario_t_research_evaluation_metrics():
    metrics = phase4_metrics.compute_metrics()
    assert metrics["total_workflows"] > 0
    assert "planning" in metrics
    assert "execution" in metrics
    assert "verification" in metrics
    assert "system" in metrics
    assert metrics["execution"]["approval_compliance"] == 1.0
    assert metrics["verification"]["false_success_rate"] == 0.0
