# 15 - Memory Model

## 1. Dual-Layer Memory Architecture
BizCrew AI maintains strict boundaries between long-term tenant knowledge and ephemeral workflow execution state:

```text
┌────────────────────────────────────────────────────────┐
│                   BUSINESS MEMORY                      │
│            (Persistent & Tenant-Scoped)                │
│                                                        │
│  - Operational Rules        - Supplier Catalogs        │
│  - Discount Caps            - Business Preferences     │
│  - Communication Tone       - Safety Thresholds        │
│                                                        │
│  * Writes require explicit owner confirmation          │
│  * Can tighten global safety policy, NEVER relax it    │
└────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────┐
│                   WORKFLOW MEMORY                      │
│              (Ephemeral per Workflow)                  │
│                                                        │
│  - Natural Language Goal    - Outputs & References     │
│  - Structured Goal Spec     - Error Stacks & Retries   │
│  - DAG Plan & Task States   - Checkpoint Snapshots     │
│  - Approval Sign-offs       - Final Verification Log   │
│                                                        │
│  * Scoped to single workflow lifecycle                 │
│  * Cleaned up or archived post-execution               │
└────────────────────────────────────────────────────────┘
```

## 2. Business Memory (Persistent)
- **Scope:** Isolated per `business_id`.
- **Safety Rule:** Business Memory rules may impose stricter constraints than global defaults (e.g. lowering max allowed discount from 20% to 10%), but can **NEVER** relax system security policies (e.g. cannot disable approval gates or grant cross-tenant access).
- **Write Policy:** Updates to Business Memory require explicit human owner confirmation. Autonomous agents cannot silently mutate business rules.

## 3. Workflow Memory (Ephemeral)
- **Scope:** Isolated per `workflow_id`.
- **Purpose:** Stores the active DAG, intermediate task outputs (used for reference resolution such as `$t1.customer_list`), approval records, and checkpoints.
- **State Machine Integration:** Enables pausing for approvals and resuming from crashes without loss of state.

## 4. Stateless Agents
- Agents remain strictly stateless.
- Agents do not store private state between runs; all context is supplied explicitly per task invocation by the orchestrator via Workflow Memory.

## 5. Storage Schema & Serialization
[WAITING FOR APPROVED SPECIFICATION]
