# 27 - Phase 4 Execution Walkthrough: Planning + LangGraph Dynamic Workflow Integration

---

## 1. Overview of Last Execution

In the last execution, **Phase 4 of the BizCrew AI project** was implemented, tested, and locked on the `phase-4` branch. The system transforms validated multi-agent capability selections into a stateful, node-by-node **LangGraph** execution graph without altering the locked 6-agent / 25-capability architecture.

### Execution Highlights:
- **Phase 4 Test Suite:** 20 / 20 tests passed (`pytest tests/test_phase4_langgraph_workflow.py -v`)
- **Full Regression Suite:** 104 / 104 tests passed across Phases 1, 2, 3, and 4 in 14.96 seconds (`pytest tests/ -v`)
- **Git Commit:** `4fd0218` on branch `phase-4`

---

## 2. End-to-End Runtime Pipeline

```mermaid
flowchart TD
    A["Natural-Language Goal<br/><i>'Find unpaid customers & remind them'</i>"] --> B["Phase 3 Capability Selector<br/>(GLM-5.3-Flash)"]
    B --> C["Phase 3 Agent & Tool Resolution<br/>(Deterministic Registry)"]
    C --> D["LLM DAG Planning & Bounded Repair<br/>(≤ 2 Repair Attempts)"]
    D --> E["PlanValidator (Rules V001–V028)<br/>Schema, Topology & Security"]
    E --> F["DynamicWorkflowGraphBuilder<br/>(Compiles LangGraph StateGraph)"]
    
    subgraph LG ["LangGraph Dynamic Execution Runtime"]
        F --> G["Task Node 1: list_pending_payments<br/>(Finance Agent - READ)"]
        G --> CP1["Save Monotonic Checkpoint (DB)"]
        CP1 --> H["Task Node 2: prepare_message_batch<br/>(Communication Agent - DRAFT)"]
        H --> CP2["Save Monotonic Checkpoint (DB)"]
        CP2 --> I{"Action Class Check<br/>send_message_batch (SEND)"}
        
        I -->|"No Approval Token"| J["Pause: WAITING_APPROVAL<br/>Create ApprovalBinding & Nonce"]
        J --> K["Operator Reviews & Approves<br/>(ApprovalService.approve_request)"]
        K --> L["Resume Workflow with Approved Token"]
        
        L --> M["Verify Nonce & Hashes<br/>(ApprovalGate)"]
        M --> N["Task Node 3: send_message_batch<br/>(Communication Agent - SEND)"]
        N --> O["Three-Phase Idempotency<br/>(Intent → Dispatch → Outcome)"]
        O --> P["Task Node 4: check_delivery_status<br/>(Communication Agent - READ)"]
        P --> V["Independent Outcome Verification<br/>(VerificationEngine: Ledger Audit)"]
        V --> Q["Final Checkpoint & Terminal Consolidation"]
    end
    
    Q --> R["Completed Workflow Result & Audit Log"]
```

---

## 3. Step-by-Step Execution Trace

### Step 1: Goal Submission & Capability Selection
A non-technical user inputs a high-level natural language goal:
```text
"Find customers who haven't paid this month and send them reminders."
```
1. `CapabilitySelector` calls GLM-5.3-Flash at `temperature=0.0`.
2. Selected capabilities: `["list_pending_payments", "prepare_message_batch", "send_message_batch", "check_delivery_status"]`.
3. Forbidden execution metadata fields (`business_id`, `tool`, `action_class`, `approved_ref`) are rejected if injected by the LLM (`[V015]`).

### Step 2: Agent & Tool Resolution (Deterministic Authority)
The Python registry maps capabilities to canonical agents and verifies tool access against tenant permissions:
- `list_pending_payments` $\rightarrow$ `finance_agent` (`postgres_repo`, action class: `read`)
- `prepare_message_batch` $\rightarrow$ `communication_agent` (`template_renderer`, action class: `draft`)
- `send_message_batch` $\rightarrow$ `communication_agent` (`smtp_mailpit`, action class: `send` $\rightarrow$ **Requires Approval**)
- `check_delivery_status` $\rightarrow$ `communication_agent` (`postgres_repo`, action class: `read`)

### Step 3: LLM DAG Generation & Bounded Plan Repair
The planner generates the dependency DAG using the LLM contract:
```json
{
  "goal": "Find customers who haven't paid this month and send them reminders.",
  "tasks": [
    {"task_id": "t1", "capability": "list_pending_payments", "inputs": {"overdue_days": 30}, "depends_on": []},
    {"task_id": "t2", "capability": "prepare_message_batch", "inputs": {"customer_ids": "$t1.customer_ids", "channel": "email", "template_type": "payment_reminder"}, "depends_on": ["t1"]},
    {"task_id": "t3", "capability": "send_message_batch", "inputs": {"channel": "email", "messages": "$t2.messages"}, "depends_on": ["t2"]},
    {"task_id": "t4", "capability": "check_delivery_status", "inputs": {"batch_id": "$t3.batch_id"}, "depends_on": ["t3"]}
  ]
}
```
If validation errors occur, `PlanRepairService` sends feedback to the LLM for a maximum of 2 bounded repair rounds.

### Step 4: Deterministic Plan Validation
`PlanValidator` executes rules **V001–V028**:
- Verifies task ID format (`t1`, `t2`, ...) and uniqueness (`[V004]`).
- Verifies dependencies are topologically sound without cycles (`[V008]`, `[V009]`).
- Verifies capability allow-list compliance against Phase 3 selection (`[V027]`).
- Validates input/output reference compatibility (`$t1.customer_ids` maps to declared outputs).
- Injects authoritative metadata: `agent_id`, `action_class`, `requires_approval`.

### Step 5: Dynamic LangGraph Workflow Construction
`DynamicWorkflowGraphBuilder.build_graph()` constructs a `StateGraph(WorkflowState)`:
1. Adds dynamic nodes for each task: `builder.add_node("t1", make_task_node("t1", ...))`.
2. Adds explicit dependency edges: `builder.add_edge("t1", "t2")`.
3. Adds final consolidation edge to `finalize_workflow`.
4. Compiles with `MemorySaver` checkpointer and `max_concurrency: 1` to guarantee single-thread, transaction-safe database operations.

### Step 6: Node-by-Node Execution & State Evolution
The graph transitions node-by-node:
1. **Node `t1` (`list_pending_payments`):**
   - Resolves parameters, queries `postgres_repo`.
   - Returns 2 overdue customer records.
   - Outputs written to `WorkflowState.task_outputs["t1"]`.
   - Monotonic checkpoint #1 saved to PostgreSQL `workflow_checkpoints`.
2. **Node `t2` (`prepare_message_batch`):**
   - Dynamically resolves `$t1.customer_ids` from workflow memory.
   - Renders customized reminder message templates.
   - Outputs written to `task_outputs["t2"]`.
   - Monotonic checkpoint #2 saved.
3. **Node `t3` (`send_message_batch`):**
   - Action class is `send` $\rightarrow$ **Approval Gate Interruption**.
   - No `approved_token` in state.
   - Node records `ApprovalRequest` and `ApprovalBinding` (binding content hash and recipient hash).
   - Node sets task status to `WAITING_APPROVAL` and workflow status to `WAITING_APPROVAL`.
   - Execution halts cleanly.

### Step 7: Operator Approval & Resume
1. Operator inspects audience and message bodies in the database.
2. Operator calls:
   ```python
   ApprovalService.approve_request(approval_id, tenant, db, "Verified reminders")
   ```
3. Orchestrator calls:
   ```python
   orchestrator.resume_workflow(workflow_id, approved_tokens={"t3": str(approval_id)}, tenant, db)
   ```
4. `ApprovalGate.verify_and_consume_approval()` verifies:
   - Tenant isolation check (cross-tenant rejected).
   - Status is `APPROVED` and not expired.
   - Content hash and recipient hash match exactly what was approved.
   - Single-use nonce is consumed (replay attacks rejected).

### Step 8: Crash-Window Protection & Outcome Verification
1. **Crash Window Protection:**
   - **Phase 1 (Intent):** Idempotency key `workflow_id:t3:recipient_id` recorded in `idempotency_keys` with `INTENT_RECORDED`.
   - **Phase 2 (Dispatch):** Dispatch via `smtp_mailpit` with zero open database transactions.
   - **Phase 3 (Outcome):** Outcome recorded in `provider_ledger` (`DELIVERED`).
2. **Node `t4` (`check_delivery_status`):**
   - Queries delivery confirmations.
3. **Independent Verification (`VerificationEngine`):**
   - Audits `provider_ledger` and PostgreSQL records.
   - Validates that delivered count matches expectations.
   - Status: `VERIFIED_SUCCESS`.

### Step 9: Final Workflow State
The consolidated workflow completes:
```json
{
  "workflow_id": "c1f38e3a-7a54-47b2-841f-13a8537a892b",
  "status": "COMPLETED",
  "task_states": {
    "t1": "COMPLETED",
    "t2": "COMPLETED",
    "t3": "COMPLETED",
    "t4": "COMPLETED"
  },
  "verification_results": {
    "t1": {"status": "VERIFIED_SUCCESS"},
    "t2": {"status": "VERIFIED_SUCCESS"},
    "t3": {"status": "VERIFIED_SUCCESS"},
    "t4": {"status": "VERIFIED_SUCCESS"}
  },
  "latency_ms": 25.4
}
```

---

## 4. Test Scenario Breakdown

The 20 Phase 4 test scenarios in [test_phase4_langgraph_workflow.py](file:///C:/BizCrew%20AI/tests/test_phase4_langgraph_workflow.py) systematically validate every architectural requirement:

| Scenario | Objective | Validation Method |
| :--- | :--- | :--- |
| **A: Single-Node Workflow** | Goal requiring 1 capability and 1 agent | Goal: *"Analyze sales performance last month"*. Verifies single-node DAG execution (`finance_agent`). |
| **B: Multi-Node Workflow** | Goal requiring multiple agents across waves | Goal: *"Find customers who haven't paid..."*. Verifies 4 nodes across `finance_agent` and `communication_agent` with approval pause/resume. |
| **C: Same-Agent Multiple Nodes** | Same agent executing multiple nodes in one DAG | Goal: *"Find low stock and prepare a reorder list"*. Verifies `inventory_agent` executes `detect_low_stock` $\rightarrow$ `prepare_reorder_list` $\rightarrow$ `place_supplier_order`. |
| **D: Dependency Execution** | Node B cannot execute before Node A | Goal: Promotional offer and ad copy. Verifies `t2` interpolates `$t1.promo_code` into text body. |
| **E: Invalid Dependency** | Unknown dependency rejected | Proposes plan with dependency on non-existent `t99`. PlanValidator catches error `[V009]`. |
| **F: Cycle Detection** | Cyclic dependency DAG rejected | Proposes cyclic plan ($t1 \rightarrow t2 \rightarrow t1$). PlanValidator detects cycle `[V008]`. |
| **G: Wrong Agent Assignment** | Capability assigned to incorrect agent | Verifies registry rejects assigning `analyze_sales` to `communication_agent`. |
| **H: Unselected Capability** | Planner injection rejected | Proposes plan with unselected `place_supplier_order`. Validator catches injection `[V027]`. |
| **I: Invalid Schema** | Malformed task IDs rejected | Proposes `task_invalid_id` instead of `t1`. Validator rejects schema `[V001]`/`[V005]`. |
| **J: Dynamic Graph Construction** | Different goals yield different graph topologies | Builds and inspects LangGraph instances for two distinct business goals, confirming graph topologies differ dynamically. |
| **K: Approval Interrupt** | Consequential action pauses workflow | Submits messaging goal; asserts status is `WAITING_APPROVAL`, `pending_task="t3"`, and approval request is recorded. |
| **L: Approval Denial** | Denied action halts workflow safely | Operator calls `ApprovalService.deny_request()`; resuming workflow fails safely with `FAILED` and blocks subsequent tasks. |
| **M: Checkpoint / Resume** | Checkpoints saved monotonically | Inspects PostgreSQL checkpoints after Wave 1 and Wave 2; verifies strictly increasing `step_number`. |
| **N: Retry Limit Bounded** | Transient retries capped at $\le 3$ | `RetryEngine.can_retry("transient", 3)` returns `False`. Fatal errors cannot be retried. |
| **O: Re-plan Limit Bounded** | Workflow replans capped at $\le 1$ | `Replanner.execute_replan` succeeds once and raises `ReplanLimitExceeded` on second attempt. |
| **P: Idempotent Recovery** | Prior execution prevents duplicate sends | Simulates crash after Phase 3 outcome recording; `ReconciliationService` detects prior `DELIVERED` status and halts re-dispatch. |
| **Q: Verification Failure** | Agent self-report cannot bypass verification | Injects fraudulent 90% discount (violates 50% limit). `VerificationEngine` catches and records `VERIFIED_FAILURE`. |
| **R: Verification Ambiguity** | Ambiguous provider outcome is not marked success | Sets provider ledger dispatch status to `PENDING`. `VerificationEngine` returns `PENDING_UNVERIFIED`. |
| **S: Tenant Isolation** | Cross-tenant parameter injection rejected | Injects foreign `business_id` into planner output. PlanValidator catches forbidden parameter `[V015]`. |
| **T: Research Evaluation Metrics** | Metrics computation matches execution data | Asserts 100% approval compliance, 0.0% false-success rate, and valid latency/completion rates. |

---

## 5. Verification Commands

To verify the implementation locally, execute the following commands from the workspace root:

### Run Phase 4 Dedicated Tests:
```powershell
pytest tests/test_phase4_langgraph_workflow.py -v
```
*Expected: 20 passed.*

### Run Full Test Regression Suite:
```powershell
pytest tests/ -v
```
*Expected: 104 passed in ~15 seconds.*

### Inspect Git History:
```powershell
git log -n 1 --stat
```
*Expected: Commit `4fd0218` on branch `phase-4`.*
