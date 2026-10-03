# 03 - Architecture

## 1. Architectural Philosophy: Decoupled Reasoning and Control
BizCrew AI splits responsibilities strictly between a **probabilistic reasoning layer** and a **deterministic control layer**:

```text
┌─────────────────────────────────────────────────────────────────┐
│                    PROBABILISTIC REASONING LAYER                │
│                           (GLM-5.3-Flash)                       │
│                                                                 │
│  - Goal Understanding                                           │
│  - Capability Identification                                    │
│  - DAG Plan Proposal                                            │
│  - Bounded Re-Plan Proposal                                     │
└───────────────────────────────┬─────────────────────────────────┘
                                │ JSON Plan Contract
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                   DETERMINISTIC CONTROL LAYER                   │
│                        (The Orchestrator)                       │
│                                                                 │
│  - Capability Registry Matching    - Concurrency Control        │
│  - Dynamic Agent Selection         - Bounded Retries & Limits   │
│  - Permission-Filtered Tools       - Idempotency & Intents      │
│  - 28-Point Plan Validation        - State Checkpointing        │
│  - Tenant Isolation Enforcement    - Independent Verification   │
│  - Cryptographic Approval Gating   - Append-Only Audit Logging  │
└───────────────────────────────┬─────────────────────────────────┘
                                │ Controlled Tool Invocations
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                        EXECUTION LAYER                          │
│                                                                 │
│  - Real: PostgreSQL, CSV/Excel Uploads, Mailpit / Sandbox SMTP  │
│  - Simulators: WhatsApp Simulator, Meta (IG/FB) Simulator       │
└─────────────────────────────────────────────────────────────────┘
```

## 2. Core Execution Pipeline
1. **Natural-Language Goal:** Operator submits a business objective.
2. **Goal Understanding:** LLM interprets operational context and intent.
3. **Capability Identification:** LLM matches intent to valid capabilities.
4. **Dynamic Agent Selection:** Orchestrator maps required capabilities to registered agents via registry.
5. **Permission-Filtered Tool/Data Selection:** Orchestrator restricts agent tool/data access based on tenant permissions and action class.
6. **DAG Workflow Planning:** LLM generates a minimal DAG plan respecting the strict plan contract.
7. **Workflow Validation:** Deterministic code validates the DAG against 28 deterministic validation rules (V001–V028).
8. **Controlled Execution:** Orchestrator executes tasks topologically, evaluating dependencies and references.
9. **Failure Recovery / Re-planning:** Bounded retries and a maximum of 1 re-plan on failure.
10. **Independent Outcome Verification:** Independent code reads ground truth to verify actual execution outcomes.
11. **Final Report:** User receives a structured status report and immutable audit record.

## 3. High-Level Subsystems
- **API & Presentation Layer:** [WAITING FOR APPROVED SPECIFICATION]
- **Orchestration Engine:** Manages DAG lifecycle, state machine, and checkpoints.
- **Agent Registry & Executors:** Stateless workers bound to capability schemas.
- **Security & Approval Gate:** Enforces tenant isolation and HMAC/hash approval validation.
- **Persistence & Audit Service:** Manages PostgreSQL tenant tables, workflow memory, and audit events.
