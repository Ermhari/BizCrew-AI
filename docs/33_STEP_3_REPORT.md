# 33 - Step 3: Security & Architecture Review Report

**Document:** `docs/33_STEP_3_REPORT.md`  
**Date:** 2026-10-12  
**Framework:** BizCrew AI: A Goal-Driven Autonomous Multi-Agent Workforce for Small Business Operations  
**Branch:** `step-3` (branched from verified `integration` at `17004e1`)  
**Scope:** Architectural Audit, Threat Modeling & Security Implementation Plan (Zero Application Code Modified)  

---

## 1. Executive Summary

This report delivers a comprehensive security and architecture audit of the BizCrew AI repository following the successful reconciliation of Phases 3 through 5C (`phase5c-final`).

The audit examines runtime architecture, authentication and tenant isolation, action and approval security, execution reliability, production configuration, and test coverage. In accordance with task constraints, **no application code, migrations, or dependencies have been modified**. The repository remains 100% passing across all 285 baseline tests.

---

## 2. Current Architecture & Request Execution Flow

### 2.1 Runtime Roles & Lineage

1. **Phase 5C Benchmark Evaluation Runtime:**
   * **Source:** `scripts/run_held_out_test.py`, `scripts/run_dev_calibration.py`, and `backend/app/evaluation/ablations.py`.
   * **Engine:** `BizCrewEvaluationPipeline` inside `backend/app/evaluation/ablations.py`.
   * **Characteristics:** Operates under strict air-gap constraints against the 60-goal benchmark suite. Leverages in-memory mock connectors and simulated provider ledgers to evaluate goal formulation, DAG structure, approval triggers, and recovery fidelity with zero external network side effects.
2. **Fixed LangGraph Production Runtime (Default API Target):**
   * **Source:** `backend/app/orchestration/fixed_langgraph.py`.
   * **Engine:** Compiled LangGraph `StateGraph` backed by persistent PostgreSQL checkpointing (`PostgresSaver`).
   * **Architecture:** The StateGraph structure is **fixed and immutable** (12 deterministic nodes: `load_state`, `select_ready_task`, `check_approval`, `await_approval`, `verify_approval`, `execute_task`, `verify_task`, `save_checkpoint`, `recover_or_stop`, `replan`, `final_verify`, `finish`). The validated task DAG generated for a goal is treated strictly as **workflow data**, eliminating runtime graph recompilation.
3. **Legacy Sequential Runtime:**
   * **Source:** `backend/app/orchestration/workflow_engine.py` (`LegacyRuntime`).
   * **Role:** Preserved intact as an operational baseline, fallback engine, and parity reference.

### 2.2 End-to-End Request-to-Execution Flow

```text
Operator HTTP Request (POST /workflows)
  │
  ▼
FastAPI Route (backend/app/api/routes/workflows.py)
  │ [Reads TenantContext via get_tenant_context]
  ▼
Orchestrator Control Plane (backend/app/orchestration/orchestrator.py)
  ├── 1. Workflow Record Created in PostgreSQL (status: PLANNING)
  ├── 2. CapabilitySelector: Natural Language Goal -> Canonical Capabilities (GLM-5.3-Flash)
  │      └── Needs clarification? -> Sets NEEDS_CLARIFICATION and returns question safely.
  ├── 3. Dynamic Agent Selection: Capabilities -> Agents (Deterministic Registry Engine)
  ├── 4. Permission & Tool Gate: Verifies tenant data scopes; resolves active tools.
  │      └── Lacks scope? -> Sets BLOCKED and halts safely.
  ├── 5. Plan Generation & Bounded Repair (PlanRepairService, <= 2 attempts)
  │      └── PlanValidator: 28 structural, DAG cycle, and allow-list checks.
  ├── 6. Task & Dependency Persistence: Enriched tasks saved to PostgreSQL.
  └── 7. Runtime Invocation: LangGraphRuntime.run()
         │
         ▼
Fixed LangGraph Execution Engine (backend/app/orchestration/fixed_langgraph.py)
  ├── node_load_state: Loads authoritative workflow state from PostgreSQL
  ├── node_select_ready_task: Resolves next topologically executable task
  ├── node_check_approval: Evaluates action_class (send, money, modify)
  │      └── Consequential? -> Creates ApprovalBinding, sets WAITING_APPROVAL, calls interrupt()
  │
[WORKFLOW PAUSED AT APPROVAL GATE]
  │
Operator Approves via HTTP (POST /approvals/{id}/approve)
Operator Resumes Workflow (POST /workflows/{id}/resume with approved_tokens)
  │
  ▼
LangGraph Execution Resumes (Command(resume=tokens))
  ├── node_verify_approval: Verifies content hash, recipient hash, expiry; consumes single-use nonce
  ├── node_execute_task:
  │      ├── Resolves references ($t1.output) with strict pre-execution schema check
  │      ├── Generates stable idempotency key (workflow_id + task_id + recipient_id)
  │      ├── Checks ReconciliationService / provider_ledger for prior execution
  │      ├── Phase 1: Records Intent in idempotency_keys
  │      ├── Phase 2: Dispatches to Agent -> Connector Tool
  │      ├── Phase 3: Records Outcome in provider_ledger
  │      └── Persists structured outputs to workflow_outputs
  ├── node_verify_task: Executes independent verification rule (DB re-read, ledger check)
  ├── node_save_checkpoint: Writes state snapshot to PostgreSQL checkpoint tables
  ├── node_recover_or_stop: Manages bounded retries (<=3) or triggers node_replan (<=1)
  ├── node_final_verify: Independent outcome verification of business goal
  └── node_finish: Emits completion audit event; marks workflow COMPLETED.
```

---

## 3. Trust Boundaries & Threat Model

```text
                             TRUST BOUNDARIES & ATTACK SURFACES
                             
 [ UNTRUSTED CLIENT ]  ──►  HTTP Requests (POST /workflows, POST /approvals)
                             Headers: X-Business-ID, X-User-ID  [ATTACK SURFACE 1: SPOOFING]
                             
  ══════════════════════════════════════════════════════════════════════════════════════════════
  TRUST BOUNDARY 1: Web Application Layer (FastAPI)
  ══════════════════════════════════════════════════════════════════════════════════════════════
  • Missing authentication middleware / token validation
  • Wildcard CORS (allow_origins=["*"]) [ATTACK SURFACE 2: CSRF / CROSS-ORIGIN EXPLOIT]
  • Direct header-to-tenant mapping in get_tenant_context()
  
  ══════════════════════════════════════════════════════════════════════════════════════════════
  TRUST BOUNDARY 2: Deterministic Orchestrator Control Plane
  ══════════════════════════════════════════════════════════════════════════════════════════════
  • Strict 25-capability taxonomy enforcement
  • Parameterized queries / Repository-level tenant filters
  • Approval gate with SHA-256 content/audience binding and single-use nonce
  
         │ (Prompt with non-sensitive descriptors)    ▲ (Untrusted JSON Plan Proposal)
         ▼                                            │
  ┌────────────────────────────────────────────────────────────────────────────────────────┐
  │ UNTRUSTED REASONING LAYER: External LLM (GLM-5.3-Flash)                                │
  │ • Threat: Prompt injection, reserved-field injection, arbitrary tool selection         │
  │ • Mitigation: Strict JSON schema validation, PlanValidator V015-V028 checks            │
  └────────────────────────────────────────────────────────────────────────────────────────┘
  
  ══════════════════════════════════════════════════════════════════════════════════════════════
  TRUST BOUNDARY 3: Persistence Layer (PostgreSQL & Checkpointer)
  ══════════════════════════════════════════════════════════════════════════════════════════════
  • Row-Level Security (RLS) configured in V005 for role `bizcrew_app`
  • Risk: Primary engine connects as superuser `postgres`, bypassing RLS [ATTACK SURFACE 3]
```

---

## 4. Security Gaps Ranked by Severity

| Severity | ID | Vulnerability / Architectural Gap | Impact | Remediation Requirement |
| :---: | :---: | :--- | :--- | :--- |
| **CRITICAL** | **SEC-01** | **Client-Controlled Tenant Identity via HTTP Headers** | `get_tenant_context` in `backend/app/api/deps.py` reads `X-Business-ID` and `X-User-ID` directly from client request headers without authentication. Any unauthenticated caller can impersonate any tenant and access all workflows. | Implement mandatory server-side authentication (Bearer JWT / session) validating user identity and membership in `business_users`. Server-side derivation of `business_id`. |
| **CRITICAL** | **SEC-02** | **Unauthenticated Approval Endpoints (`/approvals`)** | `POST /approvals/{id}/approve` and `/deny` in `backend/app/api/routes/approvals.py` accept requests with zero caller authentication or role check. Anyone who knows an approval UUID can approve consequential financial/message actions. | Enforce authentication on approval endpoints; verify user belongs to the tenant and holds the `owner` role; record authenticated user ID in approval audit trail. |
| **HIGH** | **SEC-03** | **Default PostgreSQL Connection Pool Uses Superuser Instead of `bizcrew_app`** | Primary `engine` in `backend/app/db/session.py` connects as `postgres` superuser. Migration `V005` created RLS policies explicitly scoped `TO bizcrew_app`. Because default sessions connect as superuser, PostgreSQL bypasses RLS policies at the connection level. | Bind `SessionLocal` to `get_runtime_engine()` (`bizcrew_app` role) in production. Restrict administrative/superuser credentials strictly to migration scripts. |
| **HIGH** | **SEC-04** | **Permissive Wildcard CORS Configuration** | `backend/app/main.py` sets `allow_origins=["*"]` with `allow_credentials=True`. This allows arbitrary malicious web origins to send requests to local or hosted BizCrew instances. | Replace wildcard with explicit configurable allowlist (`CORS_ORIGINS`). |
| **MEDIUM** | **SEC-05** | **Insecure Default Secret Key (`APP_SECRET_KEY`)** | `config.py` defaults `APP_SECRET_KEY="change_this_to_a_secure_random_string"`. No startup validation rejects this default in production environments. | Enforce fail-closed startup validation in `APP_ENV=production` if `APP_SECRET_KEY` is default, short (<32 chars), or empty. |
| **MEDIUM** | **SEC-06** | **Unconditional Demo Business Auto-Seeding in Lifespan** | `backend/app/main.py` lifespan automatically seeds demo business `00000000-0000-0000-0000-000000000001` and demo user on application startup. | Restrict demo data seeding strictly to `APP_ENV=development` with an explicit opt-in flag. |
| **MEDIUM** | **SEC-07** | **Missing HTTP Security Headers & Rate Limiting** | No HSTS, X-Frame-Options, X-Content-Type-Options, CSP, or request rate limiting are configured on API routes. | Implement security headers middleware and rate limiting on workflow submission and approval endpoints. |
| **LOW** | **SEC-08** | **Potential Ambient Shell Leakage into Configuration Defaults** | In Pydantic Settings, `_env_file=None` suppresses `.env` files but reads ambient `os.environ`. If `DATABASE_URL` is exported in the shell, tests could inspect ambient credentials. | Already isolated in test suite via `monkeypatch.delenv`, but architectural documentation is required. |

---

## 5. Action & Approval Security Audit

### 5.1 Complete 25-Capability Classification Matrix

Every capability in the BizCrew AI registry has been audited and classified according to its registered `action_class`:

| Capability ID | Registered Action Class | Approval Required | Assigned Worker Agent | Registered Default Tool |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_profit` | `read` | No | `finance_agent` | `postgres_repo` |
| `analyze_sales` | `read` | No | `finance_agent` | `postgres_repo` |
| `check_delivery_status` | `read` | No | `communication_agent` | `smtp_mailpit` |
| `compile_report` | `draft` | No | `orchestrator` | `report_builder` |
| `compute_revenue_trend` | `read` | No | `finance_agent` | `postgres_repo` |
| `create_offer` | `draft` | No | `marketing_agent` | `llm_generate` |
| `detect_inactive_customers` | `read` | No | `customer_agent` | `postgres_repo` |
| `detect_low_stock` | `read` | No | `inventory_agent` | `postgres_repo` |
| `estimate_campaign_cost` | `read` | No | `finance_agent` | `cost_calculator` |
| `generate_ad_copy` | `draft` | No | `marketing_agent` | `llm_generate` |
| `get_purchase_history` | `read` | No | `customer_agent` | `postgres_repo` |
| `get_stock_level` | `read` | No | `inventory_agent` | `postgres_repo` |
| `list_pending_payments` | `read` | No | `finance_agent` | `postgres_repo` |
| `measure_campaign_response` | `read` | No | `marketing_agent` | `postgres_repo` |
| **`place_supplier_order`** | **`money`** | **YES** | `inventory_agent` | `supplier_api` |
| `predict_stockout` | `read` | No | `inventory_agent` | `postgres_repo` |
| `prepare_message_batch` | `draft` | No | `communication_agent` | `template_renderer` |
| `prepare_reorder_list` | `draft` | No | `inventory_agent` | `postgres_repo` |
| **`publish_social_post`** | **`send`** | **YES** | `communication_agent` | `meta_simulator` |
| `rank_product_movement` | `read` | No | `inventory_agent` | `postgres_repo` |
| `request_owner_clarification` | `read` | No | `orchestrator` | `ui_prompt` |
| `segment_customers` | `read` | No | `customer_agent` | `postgres_repo` |
| **`send_message_batch`** | **`send`** | **YES** | `communication_agent` | `smtp_mailpit` |
| `summarize_expenses` | `read` | No | `finance_agent` | `postgres_repo` |
| **`update_customer_segment`** | **`modify`** | **YES** | `customer_agent` | `postgres_repo` |

### 5.2 Approval Security Invariants & Validation Path
* **Cryptographic Binding:** An approval request records a SHA-256 digest of the payload (`content_hash`) and the audience (`recipient_list_hash`), channel, workflow ID, task ID, capability, and an unguessable 128-bit single-use nonce.
* **Tampering Guard:** If resolved task inputs or target audience change by a single character between operator approval and workflow resumption, `verify_and_consume_approval` detects hash mismatch and halts with `ApprovalSecurityError`.
* **Replay Protection:** Nonces are consumed atomically upon verification (`is_consumed=True`). Attempting to reuse an approval token triggers a replay error.
* **Expiry Guard:** Approval records carry an explicit `expires_at` timestamp (default 60 minutes). Expired tokens fail-closed.
* **Identified Vulnerability:** While the deterministic engine verifies bindings correctly, the HTTP endpoint that triggers approval (`/approvals/{id}/approve`) lacks user authentication and authorization checks.

---

## 6. Execution Reliability & Side-Effect Safety

### 6.1 Crash Window Protection Architecture
BizCrew enforces a deterministic 3-phase execution model for all side-effecting operations (`send`, `money`, `modify`):
1. **Phase 1: Intent Record (DB Transaction):**
   Writes an `INTENT_RECORDED` entry to `idempotency_keys` with a stable idempotency key (`workflow_id + task_id + recipient_id`).
2. **Phase 2: External Dispatch (Zero Open DB Transactions):**
   Dispatches external connector call (SMTP, Meta Simulator, Supplier API) with zero open database transactions to avoid holding connection pool resources during network I/O.
3. **Phase 3: Outcome Record & Checkpoint (DB Transaction):**
   Writes dispatch outcome to `provider_ledger`, records task output in `workflow_outputs`, and snapshots state in `workflow_checkpoints`.

### 6.2 Side-Effect Reconciliation
Before resending after an unhandled restart or crash, `ReconciliationService.check_prior_execution` inspects `provider_ledger` by idempotency key:
* If prior dispatch is confirmed `DELIVERED`, the system avoids duplicate execution and reuses prior output.
* If provider state is ambiguous or unverified, the system marks the task `PENDING_UNVERIFIED` and halts blind re-execution.

### 6.3 Recovery Budgets
* **Task Retries:** Bounded to a maximum of 3 retries with exponential backoff (`MAX_TASK_RETRIES=3`).
* **Workflow Re-plans:** Bounded to a maximum of 1 re-plan per workflow (`MAX_WORKFLOW_REPLANS=1`). Completed tasks are preserved and never re-executed.

---

## 7. Production Configuration & Hardening Findings

1. **Secrets Management:** Zero secrets are tracked in Git. All credentials are read from environment variables.
2. **Database Permissions:** Least-privilege role `bizcrew_app` is provisioned with `NOBYPASSRLS` and DML restricted to tenant-scoped tables. Shared registries are strictly read-only.
3. **Audit Logging:** Append-only event log (`audit_events`) records prompt/response hashes, actor, timestamps, and masks PII (emails, phone numbers).

---

## 8. Test Baseline & Proposed Negative Security Tests

### 8.1 Recorded Test Execution Baseline
* **Execution Command:** `python scripts/run_tests.py`
* **Commit SHA:** `17004e11c8e75d05cbc1644ba591865253ae8484` (branch `step-3`)
* **Environment:** Python 3.12.10, pytest 9.1.1, PostgreSQL 16 on win32.
* **Actual Results:** **285 passed, 0 failed, 0 skipped in 17.84s (100% pass rate)**.

### 8.2 Proposed Negative Security Test Suite (10 Tests)

| Test Identifier | Target Vulnerability | Expected Behavior Under Test |
| :--- | :--- | :--- |
| `test_auth_missing_token_rejected_in_production` | SEC-01 | Requests to `/workflows` without valid Bearer token return HTTP 401 Unauthorized in production mode. |
| `test_auth_cross_tenant_header_spoofing_prevented` | SEC-01 | User authenticated to Tenant A cannot access Tenant B by supplying `X-Business-ID: <Tenant B>`. |
| `test_auth_non_owner_cannot_approve_action` | SEC-02 | User with `viewer` or `operator` role attempting to approve a consequential action receives HTTP 403 Forbidden. |
| `test_approval_unauthenticated_approve_endpoint_rejected` | SEC-02 | Invoking `POST /approvals/{id}/approve` without authentication returns HTTP 401. |
| `test_approval_self_approval_separation_of_duties` | SEC-02 | Submitter of workflow cannot approve their own consequential task if separation of duties policy is active. |
| `test_rls_superuser_connection_denied_in_runtime` | SEC-03 | Runtime database connection pool refuses to connect with superuser role `postgres` in production. |
| `test_cors_rejects_untrusted_origin` | SEC-04 | Requests with `Origin: https://malicious-site.example` are rejected by CORS middleware. |
| `test_secret_key_default_fails_startup_in_production` | SEC-05 | Application startup fails with ValueError if `APP_SECRET_KEY` is set to default placeholder in production. |
| `test_tool_execution_denied_without_injected_approved_ref` | SEC-02 | Direct execution of consequential tools fails if `approved_ref` is missing, forged, or unverified. |
| `test_concurrent_approval_race_condition` | SEC-02 | Simultaneous concurrent requests to approve the same token result in exactly one approval and one rejection. |

---

## 9. Prioritized Implementation Plan

```text
PHASE 1: Authentication & Tenant Identity Hardening (Critical)
  ├── Implement server-side authentication dependency (JWT Bearer / Session)
  ├── Remove client-controlled X-Business-ID header reliance from get_tenant_context()
  └── Query business_users table to verify active tenant membership and effective role

PHASE 2: Approval Gate Authorization & Operator Binding (Critical)
  ├── Authenticate POST /approvals/{id}/approve and /deny endpoints
  ├── Require owner / authorized role check before recording approval decision
  └── Bind authenticated approver user_id and timestamp to approval record

PHASE 3: PostgreSQL RLS Runtime Enforcement (High)
  ├── Configure application SessionLocal to bind to get_runtime_engine() (bizcrew_app role)
  └── Restrict superuser credentials strictly to migration scripts and maintenance tools

PHASE 4: Production Configuration & Security Middleware (Medium)
  ├── Replace wildcard CORS with strict configurable CORS_ORIGINS allowlist
  ├── Implement HTTP Security Headers Middleware (HSTS, X-Content-Type-Options, X-Frame-Options)
  ├── Enforce fail-closed validation on APP_SECRET_KEY at startup
  └── Scope demo business auto-seeding strictly to development environment

PHASE 5: Comprehensive Security & Negative Test Suite (Validation)
  ├── Implement the 10 proposed negative security tests
  └── Verify 100% pass rate across both existing 285 tests and new security tests
```

### Files Likely to Change in Implementation:
* `backend/app/api/deps.py`
* `backend/app/api/routes/approvals.py`
* `backend/app/api/routes/workflows.py`
* `backend/app/core/config.py`
* `backend/app/core/tenant.py`
* `backend/app/db/session.py`
* `backend/app/main.py`
* `tests/test_auth_security.py` (new test file)

---

## 10. Unresolved Architectural Decisions Requiring Human Approval

1. **Authentication Strategy:** Should BizCrew AI standardize on stateless JWT Bearer tokens (ideal for API and multi-tenant services) or session cookies backed by Redis/PostgreSQL?
2. **Demo Tenant Lifecycle:** Should the demo tenant auto-seeding in `lifespan` be completely eliminated from the codebase or preserved under an explicit `SEED_DEMO_DATA=true` development flag?
3. **Approver Role Granularity:** Should approval authority for `money` and `send` actions be restricted exclusively to the `owner` role, or should a granular `approver` role be supported in `business_users`?
4. **Strict Separation of Duties:** Should the system enforce two-person rule (initiator cannot approve), or should single-owner small businesses be allowed to approve workflows they submitted?

---

## 11. Sign-off & Audit Summary

* **Active Audit Branch:** `step-3`
* **Commit SHA:** `17004e11c8e75d05cbc1644ba591865253ae8484`
* **Application Code Modified:** None (0 lines modified)
* **Tests Executed:** 285 / 285 passed (100% fidelity)
* **Tag Preservation:** `phase5c-final` remains strictly untouched.
* **Scope Isolation:** `feature/voice-interface-wip` remains isolated and unmerged.
