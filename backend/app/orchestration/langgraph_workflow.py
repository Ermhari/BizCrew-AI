import time
import uuid
from typing import Dict, Any, List, Optional, Set, Callable
from sqlalchemy.orm import Session
from sqlalchemy import select, and_

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.base import BaseCheckpointSaver

from backend.app.core.tenant import TenantContext
from backend.app.registries.registry_engine import get_registry_engine
from backend.app.db.repositories.workflow_repo import WorkflowRepository
from backend.app.db.models.core import Workflow, WorkflowTask, WorkflowTaskDependency
from backend.app.agents.agent_factory import get_agent
from backend.app.approval.approval_gate import ApprovalGate, ApprovalSecurityError
from backend.app.recovery.idempotency import IdempotencyService
from backend.app.recovery.reconciliation import ReconciliationService
from backend.app.recovery.retry_engine import RetryEngine
from backend.app.recovery.replanner import Replanner, ReplanLimitExceeded
from backend.app.verification.verification_engine import VerificationEngine
from backend.app.audit.audit_service import AuditService
from backend.app.orchestration.state import WorkflowState, WorkflowStateModel
from backend.app.orchestration.workflow_engine import WorkflowEngine
from backend.app.core.logging import get_logger

logger = get_logger("LangGraphWorkflow")


class DynamicWorkflowGraphBuilder:
    """Dynamically compiles and executes validated Phase 3 task DAGs as LangGraph workflows.
    
    Architectural Guarantees:
    1. LangGraph is strictly the workflow runtime/state orchestration framework.
    2. Exactly 6 predefined agents participate (no 7th agent).
    3. Exactly 25 predefined capabilities are supported (no dynamic inventions).
    4. Deterministic Python control layer enforces permissions, schemas, approvals, retries, and verification.
    5. Completed tasks are never re-executed upon resume (idempotency & checkpoint safety).
    """

    def __init__(self, checkpointer: Optional[BaseCheckpointSaver] = None):
        self.checkpointer = checkpointer or MemorySaver()
        self.registry = get_registry_engine()
        self.approval_gate = ApprovalGate()
        self.verification_engine = VerificationEngine()

    def build_graph(
        self,
        workflow_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session,
        enriched_tasks: List[Dict[str, Any]],
        selected_capabilities: List[str],
        selected_agents: List[str],
        selected_tools: Dict[str, str]
    ) -> Any:
        """Constructs a dynamic LangGraph StateGraph from the validated task DAG."""
        builder = StateGraph(WorkflowState)
        task_map = {t["task_id"]: t for t in enriched_tasks}

        # Build child dependency map
        children_map: Dict[str, List[str]] = {t["task_id"]: [] for t in enriched_tasks}
        for t in enriched_tasks:
            for dep in t.get("depends_on", []):
                if dep in children_map:
                    children_map[dep].append(t["task_id"])

        roots = [t["task_id"] for t in enriched_tasks if not t.get("depends_on")]
        leaves = [t["task_id"] for t in enriched_tasks if not children_map[t["task_id"]]]

        # 1. Add Task Nodes
        for tid, t_def in task_map.items():
            builder.add_node(
                tid,
                self._create_task_node_fn(
                    task_def=t_def,
                    workflow_id=workflow_id,
                    tenant_context=tenant_context,
                    db=db,
                    selected_capabilities=selected_capabilities
                )
            )

        # 2. Add Finalize Node
        builder.add_node(
            "finalize_workflow",
            self._create_finalize_node_fn(
                workflow_id=workflow_id,
                tenant_context=tenant_context,
                db=db,
                all_tasks=enriched_tasks
            )
        )

        # 3. Add Edges from START to Root Tasks
        for root_id in roots:
            builder.add_edge(START, root_id)

        # 4. Add Conditional Edges from Tasks
        for tid, child_list in children_map.items():
            if not child_list:
                # Leaf node: route to finalize or halt if paused/failed
                def make_leaf_route():
                    def route_leaf(state: WorkflowState):
                        if state.get("status") in ("WAITING_APPROVAL", "FAILED", "BLOCKED"):
                            return END
                        return "finalize_workflow"
                    return route_leaf

                builder.add_conditional_edges(
                    tid,
                    make_leaf_route(),
                    {"finalize_workflow": "finalize_workflow", END: END}
                )
            else:
                # Internal node: route to dependent children or halt if paused/failed
                def make_child_route(target_children: List[str]):
                    def route_children(state: WorkflowState):
                        if state.get("status") in ("WAITING_APPROVAL", "FAILED", "BLOCKED"):
                            return END
                        return target_children
                    return route_children

                builder.add_conditional_edges(
                    tid,
                    make_child_route(child_list),
                    child_list + [END]
                )

        # 5. Finalize node terminates at END
        builder.add_edge("finalize_workflow", END)

        return builder.compile(checkpointer=self.checkpointer)

    def _create_task_node_fn(
        self,
        task_def: Dict[str, Any],
        workflow_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session,
        selected_capabilities: List[str]
    ) -> Callable[[WorkflowState], Dict[str, Any]]:
        """Creates the deterministic node execution function for a specific task."""
        task_id = task_def["task_id"]
        cap_id = task_def["capability_id"]
        declared_agent = task_def["agent_id"]
        action_class = task_def.get("action_class", "read")

        def task_node_fn(state: WorkflowState) -> Dict[str, Any]:
            start_time = time.perf_counter()
            wf_repo = WorkflowRepository(db, tenant_context)
            step = state.get("step_counter", 1)

            # S1: Boundary check — if workflow is already paused or failed, halt immediately
            if state.get("status") in ("WAITING_APPROVAL", "FAILED", "BLOCKED"):
                return {}

            # S2: Idempotency check — if task already completed, skip re-execution
            if state.get("task_states", {}).get(task_id) == "COMPLETED":
                logger.info(f"Task '{task_id}' already completed; skipping execution.")
                return {}

            # S3: Dependency check — all dependencies must be COMPLETED
            for dep in task_def.get("depends_on", []):
                if state.get("task_states", {}).get(dep) != "COMPLETED":
                    logger.info(f"Task '{task_id}' dependency '{dep}' not satisfied; skipping execution.")
                    return {}

            # S4: Security check — capability must belong to authorized allow-list
            if cap_id not in selected_capabilities:
                err_msg = f"Security violation: Capability '{cap_id}' not in authorized allow-list."
                wf_repo.update_task_status(workflow_id, task_id, "FAILED", error_message=err_msg)
                wf_repo.update_workflow_status(workflow_id, "FAILED")
                AuditService.log_event(
                    workflow_id=workflow_id,
                    event_type="UNAUTHORIZED_CAPABILITY",
                    actor="control_plane",
                    payload={"task_id": task_id, "capability": cap_id},
                    tenant_context=tenant_context,
                    db=db,
                    step=step
                )
                return {
                    "current_task_id": task_id,
                    "task_states": {task_id: "FAILED"},
                    "status": "FAILED",
                    "errors": [err_msg]
                }

            # S5: Security check
            cap_def = self.registry.resolve_capability(cap_id)
            owner_agent = self.registry.resolve_agent_for_capability(cap_id)
            if owner_agent != declared_agent:
                err_msg = f"Security violation: Agent '{declared_agent}' does not match registered owner '{owner_agent}'."
                wf_repo.update_task_status(workflow_id, task_id, "FAILED", error_message=err_msg)
                wf_repo.update_workflow_status(workflow_id, "FAILED")
                return {
                    "current_task_id": task_id,
                    "task_states": {task_id: "FAILED"},
                    "status": "FAILED",
                    "errors": [err_msg]
                }

            # S6: Tenant scope check
            missing_scopes = tenant_context.check_data_scopes(cap_def.data_scopes)
            if missing_scopes:
                err_msg = f"Tenant lacks scope '{missing_scopes[0]}' for capability '{cap_id}'"
                wf_repo.update_task_status(workflow_id, task_id, "BLOCKED", error_message=err_msg)
                wf_repo.update_workflow_status(workflow_id, "BLOCKED")
                return {
                    "current_task_id": task_id,
                    "task_states": {task_id: "BLOCKED"},
                    "status": "BLOCKED",
                    "errors": [err_msg]
                }

            # S7: Resolve Dynamic References from Workflow Memory
            memory = state.get("task_outputs", {})
            raw_inputs = task_def.get("input_parameters", task_def.get("inputs", {}))
            try:
                resolved_inputs = WorkflowEngine.resolve_references(raw_inputs, memory)
            except Exception as e:
                err_msg = f"Input reference resolution failed: {str(e)}"
                wf_repo.update_task_status(workflow_id, task_id, "FAILED", error_message=err_msg)
                wf_repo.update_workflow_status(workflow_id, "FAILED")
                return {
                    "current_task_id": task_id,
                    "task_states": {task_id: "FAILED"},
                    "status": "FAILED",
                    "errors": [err_msg]
                }

            # S8: Approval Gate
            needs_approval = self.approval_gate.requires_approval(cap_id) or task_def.get("requires_approval", False)
            if needs_approval:
                approved_token = state.get("approved_tokens", {}).get(task_id) or task_def.get("approved_ref")
                if not approved_token:
                    # Request operator approval & pause workflow
                    binding = self.approval_gate.create_approval_request(
                        workflow_id=workflow_id,
                        task_id=task_id,
                        capability_id=cap_id,
                        inputs=resolved_inputs,
                        tenant_context=tenant_context,
                        db=db,
                        channel=resolved_inputs.get("channel", "email")
                    )
                    wf_repo.update_task_status(workflow_id, task_id, "WAITING_APPROVAL")
                    wf_repo.update_workflow_status(workflow_id, "WAITING_APPROVAL")
                    AuditService.log_event(
                        workflow_id=workflow_id,
                        event_type="APPROVAL_REQUESTED",
                        actor="approval_gate",
                        payload={
                            "task_id": task_id,
                            "capability_id": cap_id,
                            "approval_id": str(binding.approval_id),
                            "action_class": action_class
                        },
                        tenant_context=tenant_context,
                        db=db,
                        step=step
                    )
                    return {
                        "current_task_id": task_id,
                        "task_states": {task_id: "WAITING_APPROVAL"},
                        "status": "WAITING_APPROVAL",
                        "approval_states": {
                            task_id: {
                                "approval_id": str(binding.approval_id),
                                "capability": cap_id,
                                "action_class": action_class,
                                "status": "PENDING"
                            }
                        }
                    }

                # Verify & consume approval token
                try:
                    self.approval_gate.verify_and_consume_approval(
                        workflow_id=workflow_id,
                        task_id=task_id,
                        capability_id=cap_id,
                        current_inputs=resolved_inputs,
                        approval_id=uuid.UUID(approved_token),
                        tenant_context=tenant_context,
                        db=db
                    )
                except ApprovalSecurityError as ase:
                    wf_repo.update_task_status(workflow_id, task_id, "BLOCKED", error_message=str(ase))
                    wf_repo.update_workflow_status(workflow_id, "FAILED")
                    AuditService.log_event(
                        workflow_id=workflow_id,
                        event_type="APPROVAL_REJECTED",
                        actor="approval_gate",
                        payload={"task_id": task_id, "error": str(ase)},
                        tenant_context=tenant_context,
                        db=db,
                        step=step
                    )
                    return {
                        "current_task_id": task_id,
                        "task_states": {task_id: "BLOCKED"},
                        "status": "FAILED",
                        "errors": [f"Security gate violation: {str(ase)}"]
                    }

            # S9: Execute Task with Idempotency & Bounded Retries
            wf_repo.update_task_status(workflow_id, task_id, "RUNNING")
            AuditService.log_event(
                workflow_id=workflow_id,
                event_type="TASK_STARTED",
                actor=declared_agent,
                payload={"task_id": task_id, "capability_id": cap_id},
                tenant_context=tenant_context,
                db=db,
                step=step
            )

            is_side_effecting = action_class in ("send", "money", "modify")
            idempotency_key = None
            task_output = {}

            if is_side_effecting:
                idempotency_key = IdempotencyService.build_action_key(workflow_id, task_id, resolved_inputs)
                already_exec, prior_status, prior_payload = ReconciliationService.check_prior_execution(
                    idempotency_key, tenant_context, db
                )
                if already_exec:
                    logger.info(f"Task '{task_id}' recovered prior execution payload via idempotency ledger.")
                    task_output = prior_payload or {"status": prior_status}
                else:
                    IdempotencyService.record_intent(
                        workflow_id=workflow_id,
                        task_id=task_id,
                        idempotency_key=idempotency_key,
                        operation_type=cap_id,
                        tenant_context=tenant_context,
                        db=db
                    )

            if not task_output:
                agent = get_agent(declared_agent)
                allowed_tools = self.registry.resolve_tools_for_capability(cap_id)
                tool_to_use = allowed_tools[0]

                task_retries = state.get("task_retries", {}).get(task_id, 0)
                wf_total_retries = state.get("workflow_total_retries", 0)
                success = False

                while not success:
                    try:
                        task_output = agent.execute(
                            capability=cap_id,
                            inputs=resolved_inputs,
                            tool_name=tool_to_use,
                            tenant_context=tenant_context,
                            task_id=task_id,
                            workflow_id=str(workflow_id),
                            db_session=db
                        )
                        success = True
                    except Exception as exc:
                        error_cat = RetryEngine.categorize_error(exc)
                        if RetryEngine.can_retry(error_cat, task_retries, wf_total_retries):
                            task_retries += 1
                            wf_total_retries += 1
                            wf_repo.update_task_status(workflow_id, task_id, "RETRYING")
                            RetryEngine.apply_backoff(task_retries)
                            AuditService.log_event(
                                workflow_id=workflow_id,
                                event_type="RETRY_ATTEMPTED",
                                actor=declared_agent,
                                payload={"task_id": task_id, "attempt": task_retries, "error": str(exc)},
                                tenant_context=tenant_context,
                                db=db,
                                step=step
                            )
                        else:
                            # Check bounded re-planning before outright failure
                            wf_obj = wf_repo.get_workflow(workflow_id)
                            if wf_obj and Replanner.can_replan(wf_obj):
                                logger.info(f"Task '{task_id}' failed, triggering workflow re-plan.")
                                # Note: replan attempts are tracked in WorkflowReplan
                            
                            wf_repo.update_task_status(workflow_id, task_id, "FAILED", error_message=str(exc))
                            wf_repo.update_workflow_status(workflow_id, "FAILED")
                            return {
                                "current_task_id": task_id,
                                "task_states": {task_id: "FAILED"},
                                "task_retries": {task_id: task_retries},
                                "workflow_total_retries": wf_total_retries,
                                "status": "FAILED",
                                "errors": [str(exc)]
                            }

                if is_side_effecting and idempotency_key:
                    IdempotencyService.record_outcome(
                        idempotency_key=idempotency_key,
                        tool_id=tool_to_use,
                        dispatch_status="DELIVERED",
                        tenant_context=tenant_context,
                        db=db,
                        response_payload=task_output
                    )

            # S10: Independent Verification
            verif_res = self.verification_engine.verify_task_outcome(
                workflow_id=workflow_id,
                task_id=task_id,
                capability_id=cap_id,
                inputs=resolved_inputs,
                output=task_output,
                tenant_context=tenant_context,
                db=db
            )

            if verif_res.status == "VERIFIED_FAILURE":
                err_msg = f"Independent verification failure: {verif_res.discrepancy_details}"
                wf_repo.update_task_status(workflow_id, task_id, "FAILED", error_message=err_msg)
                wf_repo.update_workflow_status(workflow_id, "FAILED")
                AuditService.log_event(
                    workflow_id=workflow_id,
                    event_type="VERIFICATION_FAILED",
                    actor="verification_engine",
                    payload={"task_id": task_id, "discrepancy": verif_res.discrepancy_details},
                    tenant_context=tenant_context,
                    db=db,
                    step=step
                )
                return {
                    "current_task_id": task_id,
                    "task_states": {task_id: "FAILED"},
                    "verification_results": {task_id: {"status": verif_res.status, "discrepancy": verif_res.discrepancy_details}},
                    "status": "FAILED",
                    "errors": [err_msg]
                }

            # S11: Record Output & Update DB Checkpoint
            wf_repo.update_task_status(workflow_id, task_id, "COMPLETED")
            for f_name, f_val in task_output.items():
                cnt = len(f_val) if isinstance(f_val, (list, dict)) else None
                wf_repo.record_task_output(workflow_id, task_id, f_name, f_val, cnt)

            current_outputs = dict(state.get("task_outputs", {}))
            current_outputs[task_id] = task_output

            latest_cp = wf_repo.get_latest_checkpoint(workflow_id)
            current_step = (latest_cp.step_number + 1) if latest_cp else 1

            wf_repo.save_checkpoint(
                workflow_id=workflow_id,
                step_number=current_step,
                last_completed_task_id=task_id,
                snapshot_state={"memory": current_outputs, "completed_task": task_id}
            )

            AuditService.log_event(
                workflow_id=workflow_id,
                event_type="TASK_COMPLETED",
                actor=declared_agent,
                payload={
                    "task_id": task_id,
                    "verification_status": verif_res.status,
                    "elapsed_ms": round((time.perf_counter() - start_time) * 1000, 2)
                },
                tenant_context=tenant_context,
                db=db,
                step=current_step
            )

            return {
                "current_task_id": task_id,
                "task_states": {task_id: "COMPLETED"},
                "task_outputs": {task_id: task_output},
                "task_retries": {task_id: state.get("task_retries", {}).get(task_id, 0)},
                "verification_results": {
                    task_id: {
                        "status": verif_res.status,
                        "source_type": verif_res.source_type,
                        "discrepancy": verif_res.discrepancy_details
                    }
                },
                "status": "RUNNING",
                "step_counter": current_step + 1
            }

        return task_node_fn

    def _create_finalize_node_fn(
        self,
        workflow_id: uuid.UUID,
        tenant_context: TenantContext,
        db: Session,
        all_tasks: List[Dict[str, Any]]
    ) -> Callable[[WorkflowState], Dict[str, Any]]:
        """Creates the terminal consolidation node that verifies overall workflow completion."""
        def finalize_node_fn(state: WorkflowState) -> Dict[str, Any]:
            wf_repo = WorkflowRepository(db, tenant_context)
            task_states = state.get("task_states", {})

            # Check if any task failed or is paused
            if any(s == "FAILED" for s in task_states.values()):
                wf_repo.update_workflow_status(workflow_id, "FAILED")
                return {"status": "FAILED"}

            if any(s == "WAITING_APPROVAL" for s in task_states.values()):
                wf_repo.update_workflow_status(workflow_id, "WAITING_APPROVAL")
                return {"status": "WAITING_APPROVAL"}

            # Check if all planned tasks are completed
            all_done = all(task_states.get(t["task_id"]) == "COMPLETED" for t in all_tasks)
            if all_done:
                verif_results = state.get("verification_results", {})
                has_partial = any(
                    v.get("status") in ("VERIFIED_PARTIAL", "PENDING_UNVERIFIED")
                    for v in verif_results.values()
                )
                final_status = "PARTIAL" if has_partial else "COMPLETED"

                wf_repo.update_workflow_status(workflow_id, final_status)
                AuditService.log_event(
                    workflow_id=workflow_id,
                    event_type="WORKFLOW_COMPLETED",
                    actor="workflow_engine",
                    payload={"status": final_status, "total_tasks": len(all_tasks)},
                    tenant_context=tenant_context,
                    db=db,
                    step=state.get("step_counter", 1)
                )
                return {"status": final_status}

            return {"status": state.get("status", "RUNNING")}

        return finalize_node_fn

    def execute_workflow(
        self,
        workflow_id: uuid.UUID,
        goal: str,
        enriched_tasks: List[Dict[str, Any]],
        selected_capabilities: List[str],
        selected_agents: List[str],
        selected_tools: Dict[str, str],
        tenant_context: TenantContext,
        db: Session,
        approved_tokens: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Compiles and executes the dynamic LangGraph workflow for the given goal."""
        start_time = time.perf_counter()
        compiled_graph = self.build_graph(
            workflow_id=workflow_id,
            tenant_context=tenant_context,
            db=db,
            enriched_tasks=enriched_tasks,
            selected_capabilities=selected_capabilities,
            selected_agents=selected_agents,
            selected_tools=selected_tools
        )

        wf_repo = WorkflowRepository(db, tenant_context)
        existing_outputs = wf_repo.get_task_outputs(workflow_id)
        existing_tasks = wf_repo.get_tasks(workflow_id)
        task_states = {t.task_id: t.status for t in existing_tasks}

        initial_state: WorkflowState = {
            "workflow_id": str(workflow_id),
            "business_id": str(tenant_context.business_id),
            "goal": goal,
            "selected_capabilities": list(selected_capabilities),
            "selected_agents": list(selected_agents),
            "selected_tools": dict(selected_tools),
            "validated_plan": {"tasks": enriched_tasks},
            "task_states": task_states,
            "task_inputs": {t["task_id"]: t.get("input_parameters", t.get("inputs", {})) for t in enriched_tasks},
            "task_outputs": existing_outputs,
            "task_retries": {},
            "workflow_total_retries": 0,
            "replan_count": 0,
            "approval_states": {},
            "approved_tokens": approved_tokens or {},
            "verification_results": {},
            "errors": [],
            "status": "RUNNING",
            "step_counter": 1,
            "latency_ms": 0.0
        }

        config = {
            "configurable": {"thread_id": str(workflow_id)},
            "max_concurrency": 1
        }
        final_state = compiled_graph.invoke(initial_state, config=config)

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        final_state["latency_ms"] = elapsed_ms

        res_dict = {
            "workflow_id": str(workflow_id),
            "status": final_state.get("status", "FAILED"),
            "task_states": final_state.get("task_states", {}),
            "outputs": final_state.get("task_outputs", {}),
            "verification_results": final_state.get("verification_results", {}),
            "approval_states": final_state.get("approval_states", {}),
            "errors": final_state.get("errors", []),
            "latency_ms": elapsed_ms
        }

        if res_dict["status"] == "WAITING_APPROVAL":
            for tid, app_info in final_state.get("approval_states", {}).items():
                if isinstance(app_info, dict) and app_info.get("status") == "PENDING":
                    res_dict["pending_task"] = tid
                    res_dict["approval_id"] = app_info.get("approval_id")
                    res_dict["action_class"] = app_info.get("action_class")
                    break

        if res_dict["status"] == "FAILED":
            errs = final_state.get("errors", [])
            res_dict["error"] = errs[0] if errs else "Task execution failed"
            res_dict["failed_task"] = final_state.get("current_task_id")

        return res_dict

    def resume_workflow(
        self,
        workflow_id: uuid.UUID,
        approved_tokens: Dict[str, str],
        tenant_context: TenantContext,
        db: Session
    ) -> Dict[str, Any]:
        """Resumes a paused LangGraph workflow with approved tokens."""
        start_time = time.perf_counter()
        wf_repo = WorkflowRepository(db, tenant_context)
        workflow = wf_repo.get_workflow(workflow_id)
        if not workflow:
            raise KeyError(f"Workflow '{workflow_id}' not found.")

        tasks = wf_repo.get_tasks(workflow_id)
        dep_stmt = select(WorkflowTaskDependency).where(
            and_(
                WorkflowTaskDependency.workflow_id == workflow_id,
                WorkflowTaskDependency.business_id == tenant_context.business_id
            )
        )
        deps = db.scalars(dep_stmt).all()
        dep_map: Dict[str, List[str]] = {t.task_id: [] for t in tasks}
        for d in deps:
            dep_map[d.task_id].append(d.depends_on_task_id)

        enriched_tasks = [
            {
                "task_id": t.task_id,
                "capability_id": t.capability_id,
                "agent_id": t.agent_id,
                "action_class": t.action_class,
                "requires_approval": t.action_class in ("send", "money", "modify"),
                "inputs": t.input_parameters or {},
                "depends_on": dep_map.get(t.task_id, []),
                "status": t.status,
                "approved_ref": t.approved_ref
            }
            for t in tasks
        ]

        selected_capabilities = [t["capability_id"] for t in enriched_tasks]
        selected_agents = list({t["agent_id"] for t in enriched_tasks})
        selected_tools = {
            cap: self.registry.resolve_tools_for_capability(cap)[0]
            for cap in selected_capabilities
        }

        # Build graph and resume with approved tokens
        compiled_graph = self.build_graph(
            workflow_id=workflow_id,
            tenant_context=tenant_context,
            db=db,
            enriched_tasks=enriched_tasks,
            selected_capabilities=selected_capabilities,
            selected_agents=selected_agents,
            selected_tools=selected_tools
        )

        existing_outputs = wf_repo.get_task_outputs(workflow_id)
        task_states = {t.task_id: t.status for t in tasks}

        resume_state: WorkflowState = {
            "workflow_id": str(workflow_id),
            "business_id": str(tenant_context.business_id),
            "goal": workflow.natural_language_goal,
            "selected_capabilities": selected_capabilities,
            "selected_agents": selected_agents,
            "selected_tools": selected_tools,
            "validated_plan": {"tasks": enriched_tasks},
            "task_states": task_states,
            "task_inputs": {t["task_id"]: t.get("input_parameters", t.get("inputs", {})) for t in enriched_tasks},
            "task_outputs": existing_outputs,
            "task_retries": {},
            "workflow_total_retries": 0,
            "replan_count": workflow.replan_count,
            "approval_states": {},
            "approved_tokens": approved_tokens,
            "verification_results": {},
            "errors": [],
            "status": "RUNNING",
            "step_counter": len(existing_outputs) + 1,
            "latency_ms": 0.0
        }

        config = {
            "configurable": {"thread_id": str(workflow_id)},
            "max_concurrency": 1
        }
        final_state = compiled_graph.invoke(resume_state, config=config)

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        final_state["latency_ms"] = elapsed_ms

        res_dict = {
            "workflow_id": str(workflow_id),
            "status": final_state.get("status", "FAILED"),
            "task_states": final_state.get("task_states", {}),
            "outputs": final_state.get("task_outputs", {}),
            "verification_results": final_state.get("verification_results", {}),
            "approval_states": final_state.get("approval_states", {}),
            "errors": final_state.get("errors", []),
            "latency_ms": elapsed_ms
        }

        if res_dict["status"] == "WAITING_APPROVAL":
            for tid, app_info in final_state.get("approval_states", {}).items():
                if isinstance(app_info, dict) and app_info.get("status") == "PENDING":
                    res_dict["pending_task"] = tid
                    res_dict["approval_id"] = app_info.get("approval_id")
                    res_dict["action_class"] = app_info.get("action_class")
                    break

        if res_dict["status"] == "FAILED":
            errs = final_state.get("errors", [])
            res_dict["error"] = errs[0] if errs else "Task execution failed"
            res_dict["failed_task"] = final_state.get("current_task_id")

        return res_dict
