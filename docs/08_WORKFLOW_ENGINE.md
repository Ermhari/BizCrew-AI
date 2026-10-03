# 08 - Workflow Engine

## 1. Engine Responsibilities
The deterministic Workflow Engine orchestrates the execution of validated DAG plans:
- Computes topological sort and concurrency waves.
- Resolves upstream references (e.g. `$t1.customer_ids`) against validated task outputs.
- Enforces approval gates by pausing execution when encountering unapproved `send`, `money`, or `modify` tasks.
- Manages state transitions, retries, checkpointing, and execution resumption.
- Enforces tenant isolation and advisory locks on side-effecting operations.

---

## 2. Canonical State Machines (Non-Negotiable)

### 2.1 Workflow State Machine
The workflow execution graph transitions through these 13 canonical states:

```text
CREATED ──► PLANNING ──► VALIDATING ──► READY ──► RUNNING ──► VERIFYING ──► COMPLETED
                             │                      │              │
                             ▼                      ▼              ▼
                     NEEDS_CLARIFICATION    WAITING_APPROVAL    PARTIAL / FAILED
                             │                      │
                             ▼                      ▼
                          CANCELLED          BLOCKED / FAILED
```

- `CREATED`: Workflow session initialized with trusted tenant context (`business_id`).
- `PLANNING`: GLM-5.3-Flash generating DAG proposal adhering to plan contract.
- `VALIDATING`: 28-point deterministic validator evaluating syntax, graph topology, permissions, and budgets.
- `READY`: Plan validated and topologically sorted; ready for execution.
- `RUNNING`: Tasks executing concurrently according to dependency waves.
- `WAITING_APPROVAL`: Paused waiting for operator decision on consequential actions.
- `VERIFYING`: All tasks completed; independent outcome verification in progress.
- `COMPLETED`: All tasks completed and verified with `VERIFIED_SUCCESS`.
- `FAILED`: Terminal failure after exhausting retry limits (max 3) and re-plan budget (max 1).
- `PARTIAL`: Workflow completed with partial verification or graceful degradation.
- `BLOCKED`: Workflow execution halted due to denied approval or unavailable prerequisite resource.
- `NEEDS_CLARIFICATION`: Validation failed after 2 correction cycles; owner clarification required.
- `CANCELLED`: Operator manually terminated the workflow.

*(Note: There is strictly NO redundant workflow-level `RETRYING` state; retry budgets are managed at the task level).*

### 2.2 Task State Machine
Individual tasks within the DAG transition through these 10 canonical states:

```text
PENDING ──► READY ──► [WAITING_APPROVAL] ──► RUNNING ──► COMPLETED
  │           │              │                 │            ▲
  │           │              ▼                 ▼            │
  ▼           ▼           BLOCKED      RETRYING (max 3) ────┘
SKIPPED    CANCELLED                           │
                                               ▼
                                             FAILED
```

- `PENDING`: Waiting for upstream task dependencies to complete.
- `READY`: All upstream dependencies completed and output references resolved.
- `WAITING_APPROVAL`: Action class (`send`, `money`, `modify`) requires operator sign-off.
- `RUNNING`: Intent recorded; connector or tool adapter actively executing.
- `RETRYING`: Transient error (HTTP 429/503) or schema error encountered; bounded retry active.
- `COMPLETED`: Outcome record committed; output validated against capability schema.
- `FAILED`: Task failed after exhausting retry budget.
- `BLOCKED`: Task blocked because human operator denied approval or upstream task failed without recovery.
- `SKIPPED`: Downstream task bypassed due to branching or partial execution path.
- `CANCELLED`: Task aborted due to workflow-level cancellation.

### 2.3 Approval State Machine
Human operator approvals are governed by these 4 canonical states:
- `WAITING_APPROVAL`: Token generated and bound; awaiting operator decision.
- `APPROVED`: Operator confirmed with valid single-use nonce.
- `DENIED`: Operator rejected the action; task transitions to `BLOCKED`.
- `EXPIRED`: Approval token exceeded its cryptographic TTL without decision.

---

## 3. Side-Effect Safety & Intent Recording
For any side-effecting operation (`send`, `money`, `modify`):
1. **Intent Record (Phase 1):** Commit internal DB transaction inserting `idempotency_keys` with status `INTENT_RECORDED` and approval nonce.
2. **Execute (Phase 2):** Dispatch external tool/connector call outside of database transaction boundaries.
3. **Outcome Record (Phase 3):** Commit internal DB transaction updating `idempotency_keys` (`EXECUTED`), inserting `provider_ledger`, and saving task checkpoint.

This pattern eliminates the crash window between execution and workflow checkpointing.

---

## 4. Checkpointing & Resumption
- Checkpoints are saved to `workflow_checkpoints` immediately upon each task completion.
- Upon engine crash or server restart, the workflow resumes from the latest valid checkpoint.
- Before resending communications or retrying external calls, the engine checks provider/simulator ledgers to prevent unintended duplicate side effects.
