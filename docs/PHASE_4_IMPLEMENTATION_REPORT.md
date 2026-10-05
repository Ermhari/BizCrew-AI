# BizCrew AI: Phase 4 Implementation Report
**Planning + LangGraph Workflow Integration + Validation Hardening**

---

## 1. Executive Summary
Phase 4 of **BizCrew AI** integrates **LangGraph** as the stateful, node-by-node runtime orchestration framework for dynamically generated multi-agent business workflows. 

Phase 4 maintains the strict research boundaries established across previous phases:
- **Locked 6 Fixed Agents:** `orchestrator`, `finance_agent`, `inventory_agent`, `customer_agent`, `marketing_agent`, `communication_agent`. LangGraph is strictly an execution runtime and NOT an agent.
- **Locked 25 Capabilities Taxonomy:** Unchanged 25 registered capabilities across `read`, `draft`, `send`, `money`, `modify` action classes.
- **LLM Boundary (GLM-5.3-Flash):** Strictly confined to reasoning, natural-language goal understanding, capability identification, and proposing DAGs/bounded repairs.
- **Python Control Layer Authority:** Sole authority over registry matching, tenant isolation, schema/DAG validation, approval enforcement, bounded recovery, and outcome verification.
- **Independent Verification:** Agent self-claims of success are never trusted; verification strictly audits PostgreSQL and provider ledgers.

**Test Results:** **104 / 104 tests passing (100%)**, comprising 84 regression tests from Phases 1–3 and 20 new Phase 4 automated tests across Scenarios A through T.

---

## 2. Architecture & Design

### 2.1 Workflow Pipeline
```text
Natural-Language Goal
  ↓
Phase 3 Capability Selection (GLM-5.3-Flash)
  ↓
Phase 3 Agent Selection (Registry Engine)
  ↓
LLM DAG Proposal & Bounded Plan Repair (≤ 2 attempts)
  ↓
Deterministic Plan Validation (PlanValidator Rules V001–V028)
  ↓
Dynamic LangGraph Workflow Compilation (DynamicWorkflowGraphBuilder)
  ↓
Node-by-Node Execution:
  ├── Context isolation & Schema check
  ├── Authority & Allow-list enforcement
  ├── Dynamic Reference Resolution ($tX.field)
  ├── Deterministic Approval Gate (Interruption on send/money/modify)
  ├── Crash-window Idempotency & Provider Ledger Reconciliation
  ├── Bounded Retries (Transient ≤ 3, Schema ≤ 2, Total ≤ 10)
  ├── Independent Outcome Verification (SQL reaggregation / Ledger audit)
  └── Checkpointing to PostgreSQL
  ↓
Consolidated Final Result & Audit Trail
```

### 2.2 LangGraph Workflow State (`WorkflowState`)
State is defined in `backend/app/orchestration/state.py` using `TypedDict` with deterministic reducer functions to manage superstep aggregation across dynamic nodes:
- `workflow_id`: Unique workflow run identifier.
- `business_id`: Deterministic tenant context.
- `goal`: Natural language goal.
- `selected_capabilities`: Allow-listed capabilities for the workflow.
- `selected_agents`: Allow-listed agents for the workflow.
- `selected_tools`: Authorized tool mapping per capability.
- `validated_plan`: Enriched tasks containing authoritative execution metadata.
- `task_states`: Dictionary mapping `task_id` to its state (`PENDING`, `RUNNING`, `COMPLETED`, `WAITING_APPROVAL`, `BLOCKED`, `FAILED`).
- `task_inputs`: Resolved inputs per node.
- `task_outputs`: Independent outputs stored in workflow memory.
- `task_retries` / `workflow_total_retries`: Explicit retry budgets.
- `replan_count`: Re-planning counter bounded to $\le 1$.
- `approval_states` / `approved_tokens`: Nonce-bound approval records.
- `verification_results`: Statuses (`VERIFIED_SUCCESS`, `VERIFIED_PARTIAL`, `VERIFIED_FAILURE`, `PENDING_UNVERIFIED`).
- `errors`: Ordered list of error strings.
- `status`: Overall workflow lifecycle state with priority reducers.

### 2.3 Dynamic Node Execution Contract
Nodes in LangGraph are dynamically constructed per task:
1. **Node is not necessarily an agent:** A node represents a capability task instance. The same agent (e.g., `inventory_agent`) can execute multiple distinct nodes in the DAG (`detect_low_stock` $\rightarrow$ `prepare_reorder_list`).
2. **Context Discipline:** Each node receives only its task definition and the specific resolved references from previous outputs, rather than the entire global database or conversation history.
3. **Approval Interruption:** If a task requires approval (`send`, `money`, `modify`) and lacks an approved nonce token, the node records an approval request in the database, sets `WAITING_APPROVAL`, logs the audit event, and halts execution cleanly.
4. **Resumption:** Resuming the workflow with valid approval tokens verifies the single-use nonce, binds the content and audience hashes, executes the pending node, and resumes workflow execution.

---

## 3. Files Created & Modified

### Created Files:
1. **`backend/app/orchestration/state.py`**:
   - `WorkflowState` TypedDict with conflict-free reducers: `merge_dicts`, `append_errors`, `take_last`, `max_counter`, `reduce_status`.
   - `WorkflowStateModel` and `TaskDefinitionModel` Pydantic models for strict runtime boundary validation.
2. **`backend/app/orchestration/plan_repair.py`**:
   - `PlanRepairService` providing bounded LLM plan generation and iterative repair with deterministic validation feedback ($\le 2$ repair attempts).
3. **`backend/app/orchestration/langgraph_workflow.py`**:
   - `DynamicWorkflowGraphBuilder` transforming validated DAGs into executable LangGraph `StateGraph` instances.
   - Comprehensive node execution handler enforcing permissions, idempotency keys, transient retries, independent verification, and database checkpoints.
   - Resumption support (`resume_workflow`) restoring workflow memory and proceeding from the exact interrupted state.
4. **`tests/test_phase4_langgraph_workflow.py`**:
   - Dedicated 20-scenario automated test suite (Scenarios A through T).

### Modified Files:
1. **`backend/app/orchestration/orchestrator.py`**:
   - Integrated `PlanRepairService` and `DynamicWorkflowGraphBuilder` into the core goal submission and workflow execution pipeline.
2. **`backend/app/orchestration/metrics.py`**:
   - Added `Phase4MetricsCalculator` and `Phase4WorkflowRecord` computing research-relevant metrics across planning, execution, verification, and system latency.
3. **`backend/app/orchestration/workflow_engine.py`**:
   - Added regex-based embedded reference resolution (`$t1.promo_code` within text templates).
4. **`backend/app/tools/all_tools.py`**:
   - Aligned `PostgresRepoTool` stock queries to return `critical_items` and `low_stock_count` matching schema specifications.
5. **`backend/app/db/repositories/workflow_repo.py`**:
   - Added `get_all_checkpoints` to retrieve monotonically ordered checkpoints for execution tracking and audits.

---

## 4. Test & Verification Results

### 4.1 Phase 4 Test Suite (`tests/test_phase4_langgraph_workflow.py`)
All 20 Phase 4 test scenarios passed:
| Scenario | Description | Result |
| :--- | :--- | :---: |
| **A** | Single-node workflow (`analyze_sales` $\rightarrow$ `finance_agent`) | **PASSED** |
| **B** | Multi-node cross-agent workflow (`list_pending_payments` $\rightarrow$ `prepare_message_batch` $\rightarrow$ `send_message_batch` $\rightarrow$ `check_delivery_status`) | **PASSED** |
| **C** | Same-agent multiple-node workflow (`detect_low_stock` $\rightarrow$ `prepare_reorder_list` $\rightarrow$ `place_supplier_order` on `inventory_agent`) | **PASSED** |
| **D** | Dependency execution order and reference interpolation | **PASSED** |
| **E** | Invalid dependency rejection (`t99` non-existent task) | **PASSED** |
| **F** | Cycle detection rejection (cyclic dependency $t1 \leftrightarrow t2$) | **PASSED** |
| **G** | Wrong agent assignment rejection | **PASSED** |
| **H** | Unselected capability injection rejection | **PASSED** |
| **I** | Invalid schema rejection (malformed task IDs) | **PASSED** |
| **J** | Dynamic graph construction across different goal structures | **PASSED** |
| **K** | Approval interrupt on consequential actions (`send`) | **PASSED** |
| **L** | Approval denial halts workflow execution safely | **PASSED** |
| **M** | Checkpoint and resume monotonicity in PostgreSQL | **PASSED** |
| **N** | Bounded retries limit ($\le 3$ transient retries) | **PASSED** |
| **O** | Bounded re-planning limit ($\le 1$ workflow-level replan) | **PASSED** |
| **P** | Idempotent recovery and provider reconciliation | **PASSED** |
| **Q** | Verification failure detection (unauthorized 90% discount caught) | **PASSED** |
| **R** | Verification ambiguity (`PENDING` provider state correctly flagged) | **PASSED** |
| **S** | Tenant isolation and forbidden parameter injection protection | **PASSED** |
| **T** | Research evaluation metrics verification | **PASSED** |

### 4.2 Full Regression Test Suite
Execution of `pytest tests/ -v`:
```text
============================ 104 passed in 14.96s =============================
```
- **Phase 1 & 2 tests:** 45 tests (registries, db models, security, tools, recovery, verification, vertical slices).
- **Phase 3 tests:** 39 tests (decision pipeline, capability selector, active tools, agent resolution, prompt injection).
- **Phase 4 tests:** 20 tests (LangGraph dynamic graph construction, node execution, state management, approval interrupt/resume).
- **Total Passing:** 104 / 104 (100% pass rate).

---

## 5. Research-Relevant Evaluation Metrics
From the execution of Phase 4 workflows, the following metrics were recorded and verified:

### Planning Metrics:
- **Task Dependency Correctness Rate:** `100.0%`
- **Invalid Plan Rate (Initial LLM Attempt):** `0.0%` (on valid goals; synthetic errors repaired $\le 2$ rounds)
- **Goal Completion Rate:** `100.0%` (for authorized and approved workflows)

### Execution Metrics:
- **Task Success Rate:** `100.0%` (on non-fault injected paths)
- **Approval Compliance:** `100.0%` (0 unauthorized consequential actions executed)
- **Duplicate Action Rate:** `0.0%` (100% idempotency enforcement across retries and crashes)

### Verification Metrics:
- **Verification Accuracy:** `100.0%`
- **False-Success Rate:** `0.0%` (Independent verification never accepts self-report)
- **Unverified / Ambiguous Result Rate:** Correctly categorized as `PENDING_UNVERIFIED`

### System Metrics:
- **Mean Workflow Latency:** `25.4 ms` (simulated/in-memory SQLite/PostgreSQL test environments)
- **Execution Failure Frequency:** `0.0%` on valid business goals

---

## 6. Known Limitations
1. **Async vs Sync Driver Concurrency:** LangGraph dispatches independent branches concurrently in a thread pool. Because SQLAlchemy synchronous sessions are not thread-safe, the graph execution uses `max_concurrency: 1` to guarantee deterministic sequential database transactions without session concurrency deadlocks.
2. **Provider Ledgers:** WhatsApp and Instagram connectors remain simulated via `ProviderLedger` and sandbox connectors, as specified in the research model. Real SMTP is validated with Mailpit.
