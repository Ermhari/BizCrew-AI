# 02 - System Requirements

## 1. Functional Requirements (FR)
- **FR-01: Natural Language Goal Ingestion:** The system must accept natural-language business goals from authenticated users.
- **FR-02: Structured Plan Generation:** The reasoning layer (GLM-5.3-Flash) must propose a validated DAG workflow adhering strictly to the LLM Plan Contract.
- **FR-03: Plan Validation:** The orchestrator must validate the plan against 28 deterministic validation rules (V001–V028) before any execution begins.
- **FR-04: Approval Gating:** Actions classified as `send`, `money`, or `modify` must block until explicit cryptographic/token-bound human approval is granted.
- **FR-05: Controlled Execution:** The orchestrator must execute tasks respecting topological ordering and output references.
- **FR-06: Bounded Failure Recovery:** Automatic retries for transient faults (max 3), schema feedback retries (max 2), and workflow re-plans (max 1).
- **FR-07: Independent Verification:** The system must verify workflow execution against primary databases or simulator ledgers before declaring completion.
- **FR-08: Append-Only Auditing:** Every workflow step, state change, and external effect must be logged immutably.

## 2. Non-Functional Requirements (NFR)
- **NFR-01: Multi-Tenant Isolation:** Zero data leakage across tenants. Queries must be strictly scoped by `business_id` from trusted session context.
- **NFR-02: Deterministic Safety:** The LLM reasoning layer must never bypass permissions, self-approve actions, or directly invoke side-effecting tools.
- **NFR-03: Idempotency & Reconciliation:** Repeated batch dispatches and retries must use stable idempotency keys (`workflow_id + task_id + recipient_id`) and provider ledger reconciliation to prevent unintended duplicate side effects.
- **NFR-04: Performance & Latency:** Plan validation and approval token generation must execute deterministically in sub-second time.
- **NFR-05: PII Protection:** Sensitive personal information (phone numbers, emails) must be masked in audit trails and shielded from unnecessary external LLM exposure.

## 3. Technology & Environment Constraints
- **Reasoning Model:** GLM-5.3-Flash.
- **Backend / Runtime:** [WAITING FOR APPROVED SPECIFICATION]
- **Primary Database:** PostgreSQL (using parameterized queries/repositories, no LLM-generated raw SQL).
- **Messaging / Mail:** Sandbox SMTP / Mailpit.
- **Simulators:** WhatsApp Simulator, Meta (IG/FB) Simulator with controlled failure injection.

## 4. Hardware and Deployment Constraints
[WAITING FOR APPROVED SPECIFICATION]
