# 23 - Database Architecture Decisions

This document formally records all database-specific architectural decisions for BizCrew AI, classified according to their governance status:
- **FIXED:** Non-negotiable architectural mandates approved for implementation.
- **PROVISIONAL:** Engineering recommendations developed for Phase 2, subject to review during implementation.
- **WAITING FOR APPROVAL:** Specific architectural forks or security choices requiring explicit user authorization before execution.

---

## 1. Fixed Decisions (Approved & Binding)

### D-01: Primary Relational Database Engine
- **Status:** `FIXED` (Approved in Phase 2 Prompt)
- **Decision:** **PostgreSQL** is the authoritative primary relational database for BizCrew AI, replacing prior draft references to MySQL.
- **Rationale:** Native JSONB support, transactional advisory locks, robust array types (`TEXT[]`), and mature multi-tenant capabilities.

### D-02: Fundamental Multi-Tenant Identifier (`business_id`)
- **Status:** `FIXED`
- **Decision:** Every tenant-owned table must include `business_id` (UUIDv4) as a mandatory foreign key with `ON DELETE RESTRICT`. Cross-tenant queries are blocked. The LLM reasoning layer is strictly prohibited from receiving or generating `business_id`.
- **Rationale:** Ensures strict tenant isolation and eliminates cross-tenant data leakage risks.

### D-03: Two-Phase Side-Effect Intent/Outcome Transactions
- **Status:** `FIXED`
- **Decision:** Side-effecting operations (`send`, `money`, `modify`) must never execute inside an open database transaction. They must follow: (1) Local Intent Transaction -> (2) External Connector Dispatch -> (3) Local Outcome Transaction.
- **Rationale:** External side effects (e.g. dispatched emails, WhatsApp messages, payments) cannot be rolled back by database aborts. The two-phase pattern eliminates the crash window.

### D-04: Stable Batch Idempotency Key & Execution Reconciliation
- **Status:** `FIXED`
- **Decision:** For batch sends and operations, stable idempotency keys are used for duplicate-side-effect prevention and execution reconciliation:
  $$\text{idempotency\_key} = \text{workflow\_id} + \text{":"} + \text{task\_id} + \text{":"} + \text{recipient\_id}$$
  Attempt numbers are strictly excluded from the key. Retries must target only failed recipient keys. For non-recipient side effects (e.g. supplier orders), stable action-derived keys are used.
- **Rationale:** BizCrew provides bounded, idempotency-aware and reconciliation-based recovery for external side effects. The system does not assume exactly-once semantics from arbitrary external providers. When provider state is ambiguous, the system avoids blind re-execution and records the outcome as PENDING/UNVERIFIED or UNKNOWN until it can be reconciled.

### D-05: Storage of Authoritative Action Classes & Approval Binding
- **Status:** `FIXED`
- **Decision:** Action classes (`read`, `draft`, `send`, `money`, `modify`) and approval flags are maintained authoritatively in `capability_registry` and injected by code. The LLM cannot specify or alter action classes. Approvals cryptographically bind `content_hash`, `recipient_list_hash`, `channel`, and `single_use_nonce`.
- **Rationale:** Prevents probabilistic reasoning bypass of safety controls.

### D-06: Append-Only Immutable Audit Trail
- **Status:** `FIXED`
- **Decision:** `audit_events` is strictly append-only. Application database roles are denied `UPDATE` and `DELETE` privileges. All PII (phones, emails, names) must be masked prior to persistence.
- **Rationale:** Deterministically enforces regulatory compliance, auditability, and tamper-resistance.

### D-07: Dual-Layer Memory Separation in Relational Schema
- **Status:** `FIXED`
- **Decision:** Persistent tenant rules are stored in `business_memory` (requiring human confirmation to update, and capable only of tightening safety policies). Ephemeral execution states are stored in `workflows`, `workflow_tasks`, `workflow_outputs`, and `workflow_checkpoints`.
- **Rationale:** Preserves statelessness of execution agents while maintaining long-term tenant constraints.

---

## 2. Provisional Decisions (Engineering Recommendations)

### D-08: Per-Tenant Concurrency Control via Transaction-Scoped Advisory Locks
- **Status:** `PROVISIONAL`
- **Decision:** Utilize PostgreSQL transaction-scoped advisory locks (`pg_try_advisory_xact_lock(hashtext(:business_id || ':side_effects'))`) to serialize side-effecting operations per business without physical row-lock contention.
- **Rationale:** Prevents race conditions during concurrent workflows belonging to the same tenant while avoiding database-level table lockouts.

### D-09: Versioned Plain-SQL Migrations
- **Status:** `PROVISIONAL`
- **Decision:** Manage schema migrations using versioned raw SQL scripts (`V{timestamp}__{description}.sql`) managed by a lightweight runner rather than heavy ORM auto-generation.
- **Rationale:** Complete control over DDL, index creation, constraints, and deterministic reproducibility across environments.

### D-10: Standard Data Retention Schedule
- **Status:** `PROVISIONAL`
- **Decision:** Retain `audit_events`, `approvals`, `verification_results`, and `business_memory` permanently; active workflows and task outputs for 1 year before cold archive; `idempotency_keys` for 90 days; and `workflow_checkpoints` for 30 days post-completion.
- **Rationale:** Balances long-term compliance with table performance.

---

## 3. Decisions Waiting for Approval

### D-11: PostgreSQL Row-Level Security (RLS) Adoption
- **Status:** `FIXED (DEFERRED FROM MVP)` (Approved in Phase 2 Review)
- **Decision:** PostgreSQL RLS is deferred from the MVP. Tenant isolation will rely strictly on immutable `business_id`, repository-layer enforcement, parameterized query templates, and automated cross-tenant security test suites.

### D-12: Updating Earlier Documentation References from MySQL to PostgreSQL
- **Status:** `FIXED (COMPLETED)` (Approved in Phase 2 Review)
- **Decision:** All prior documentation references and `.env.example` configurations have been aligned to PostgreSQL as the authoritative relational database engine.

---

## 3. Decisions Waiting for Approval
*(No pending database decisions awaiting approval at this time).*
