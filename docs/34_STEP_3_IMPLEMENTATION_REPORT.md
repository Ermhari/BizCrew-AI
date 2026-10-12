# 34 - Step 3 Implementation Report: Security & Architecture Review Baseline

**Document:** `docs/34_STEP_3_IMPLEMENTATION_REPORT.md`  
**Date:** 2026-10-12  
**Framework:** BizCrew AI: A Goal-Driven Autonomous Multi-Agent Workforce for Small Business Operations  
**Task Directive:** Step 3: Security & Architecture Review (Audit & Implementation Planning Only)  
**Active Branch:** `step-3` (branched from verified `integration` at `17004e1`)  
**Commit Baseline:** `07b62d6` (preserves tag `phase5c-final`)  

---

## 1. Executive Summary

Step 3 of the BizCrew AI engineering roadmap has been completed and verified. The primary objective was to perform an exhaustive security and architectural review of the repository without modifying application code, schema migrations, or dependencies.

The audit verified the runtime engine that generated the Phase 5C evaluation results, established the role of the fixed compiled LangGraph runtime as the default API target, mapped the request-to-execution pipeline, evaluated tenant isolation and authentication boundaries, classified all 25 canonical capabilities by action class, reviewed crash-window protection and provider ledger reconciliation, audited production configuration hygiene, recorded an exact 285-test baseline, and formulated a prioritized 5-phase security implementation plan.

---

## 2. Review Invariants & Branch Hygiene

| Invariant / Rule | Verification Evidence | Status |
| :--- | :--- | :---: |
| **Branch Isolation** | Dedicated `step-3` branch created directly from `integration`. | **Enforced** |
| **Scope Control** | Experimental `feature/voice-interface-wip` remains isolated and unmerged. | **Preserved** |
| **Tag Preservation** | Release tag `phase5c-final` remains strictly untouched at commit `17004e1`. | **Verified** |
| **Benchmark Integrity** | All 16 evaluation benchmark files and schemas match their frozen hashes. | **100% Match** |
| **Code Freeze Policy** | Zero application code, migrations, or dependencies modified during Step 3. | **Zero Code Edits** |

---

## 3. Summary of Audit Findings Across the Six Target Areas

### 3.1 Runtime Architecture
* **Evaluation Runtime:** Phase 5C evaluation results (`results/phase5c/`) were produced by `BizCrewEvaluationPipeline` (`backend/app/evaluation/ablations.py`) running in an air-gapped simulation sandbox with mock connectors, evaluating goal formulation, DAG structure, and recovery across 684 benchmark runs with zero external side effects.
* **Intended Default API Runtime:** `backend/app/orchestration/fixed_langgraph.py` implements a fixed, compiled 12-node `StateGraph` with persistent PostgreSQL checkpointing (`PostgresSaver`). Graph structure is static and immutable; validated task DAGs operate strictly as workflow data.
* **Legacy Runtime Role:** `backend/app/orchestration/workflow_engine.py` (`LegacyRuntime`) serves as an operational baseline, fallback engine, and parity reference.

### 3.2 Authentication & Tenant Isolation
* **Client-Controlled Headers (SEC-01 - Critical):** `get_tenant_context` in `backend/app/api/deps.py` reads `X-Business-ID` and `X-User-ID` directly from client HTTP request headers without token validation or membership checks. Any client can access, modify, or approve actions for any tenant.
* **Connection Pool Role (SEC-03 - High):** Default `engine` in `backend/app/db/session.py` connects as superuser `postgres`. Migration `V005` row-level security (RLS) policies apply `TO bizcrew_app`. Because default sessions connect as superuser, PostgreSQL bypasses RLS policies at the connection level.

### 3.3 Action & Approval Security
* **Taxonomy Classification:** Audited all 25 canonical capabilities:
  * `read` (17 capabilities): Automatic execution; no approval needed.
  * `draft` (4 capabilities): Automatic execution; drafts created without side effects.
  * `send` (2 capabilities): **Approval required** (`publish_social_post`, `send_message_batch`).
  * `money` (1 capability): **Approval required** (`place_supplier_order`).
  * `modify` (1 capability): **Approval required** (`update_customer_segment`).
* **Unauthenticated Approvals (SEC-02 - Critical):** While the approval gate enforces cryptographic SHA-256 bindings, single-use nonces, and 60-minute expiry, `POST /approvals/{id}/approve` accepts unauthenticated requests with zero role verification. Anyone who discovers an approval UUID can authorize consequential operations.

### 3.4 Execution Reliability & Crash-Window Safety
* **3-Phase Crash-Window Invariant:**
  1. *Intent Record (DB transaction):* Commits `INTENT_RECORDED` to `idempotency_keys`.
  2. *External Dispatch (0 open DB transactions):* Connector tool executes outside database transactions.
  3. *Outcome Record & Checkpoint (DB transaction):* Writes `DELIVERED`/`FAILED` to `provider_ledger`, records task outputs, and updates checkpoint.
* **Reconciliation via Provider Ledger:** Before dispatch, `ReconciliationService.check_prior_execution` checks `provider_ledger` by idempotency key (`workflow_id + task_id + recipient_id`). If previously delivered, avoids duplicate side effects; if ambiguous, marks `PENDING_UNVERIFIED` and halts blind re-execution.
* **Recovery Bounds:** Max 3 retries with exponential backoff; max 1 re-plan per workflow. Completed tasks are never re-executed.

### 3.5 Production Configuration
* **Wildcard CORS (SEC-04 - High):** `allow_origins=["*"]` with `allow_credentials=True` allows cross-origin requests from arbitrary web origins.
* **Default Secret Key (SEC-05 - Medium):** `APP_SECRET_KEY` defaults to a known placeholder string without validation failing in production.
* **Demo Auto-Seeding (SEC-06 - Medium):** Application lifespan auto-seeds demo business `00000000-0000-0000-0000-000000000001` on every startup.

---

## 4. Security Gaps Ranked by Severity

| Severity | ID | Vulnerability / Gap | Technical Impact | Required Remediation |
| :---: | :---: | :--- | :--- | :--- |
| **CRITICAL** | **SEC-01** | Client-Controlled Tenant Identity | `get_tenant_context` accepts client headers with zero authentication. | Mandatory server-side authentication (Bearer JWT / session) verifying `business_users` membership. |
| **CRITICAL** | **SEC-02** | Unauthenticated Approval Endpoints | `POST /approvals/{id}/approve` allows any caller to approve consequential actions. | Enforce authentication on approval endpoints; verify `owner` role; record approver identity. |
| **HIGH** | **SEC-03** | Superuser Database Connection Pool | `SessionLocal` connects as `postgres` superuser, bypassing `V005` RLS policies. | Bind `SessionLocal` to `get_runtime_engine()` (`bizcrew_app` role with `NOBYPASSRLS`). |
| **HIGH** | **SEC-04** | Permissive Wildcard CORS | `allow_origins=["*"]` allows cross-origin requests from arbitrary websites. | Restrict CORS to explicit configurable allowlist (`CORS_ORIGINS`). |
| **MEDIUM** | **SEC-05** | Insecure Default Secret Key | `APP_SECRET_KEY` defaults to placeholder without production validation. | Enforce startup check rejecting default keys in `APP_ENV=production`. |
| **MEDIUM** | **SEC-06** | Unconditional Demo Data Auto-Seeding | Demo business is automatically seeded on startup in all environments. | Restrict demo data seeding strictly to development with an explicit opt-in flag. |
| **MEDIUM** | **SEC-07** | Missing Security Headers & Rate Limits | No HSTS, CSP, X-Frame-Options, or request rate limiting. | Add security headers middleware and rate limiting on workflow submission and approval routes. |
| **LOW** | **SEC-08** | Ambient Shell Leakage in Tests | Shell variables can leak into config default tests if unisolated. | Handled via `monkeypatch.delenv`, documented as architectural constraint. |

---

## 5. Test Baseline & Proposed Negative Security Tests

### 5.1 Recorded Test Execution Baseline
* **Execution Command:** `python scripts/run_tests.py`
* **Commit SHA:** `17004e11c8e75d05cbc1644ba591865253ae8484` (branch `step-3`)
* **Environment:** Python 3.12.10, pytest 9.1.1, PostgreSQL 16 on win32.
* **Exact Baseline Results:** **285 passed, 0 failed, 0 skipped in 17.84s (100% pass rate)**.

### 5.2 Proposed Negative Security Test Suite (10 Tests)
1. `test_auth_missing_token_rejected_in_production` (SEC-01)
2. `test_auth_cross_tenant_header_spoofing_prevented` (SEC-01)
3. `test_auth_non_owner_cannot_approve_action` (SEC-02)
4. `test_approval_unauthenticated_approve_endpoint_rejected` (SEC-02)
5. `test_approval_self_approval_separation_of_duties` (SEC-02)
6. `test_rls_superuser_connection_denied_in_runtime` (SEC-03)
7. `test_cors_rejects_untrusted_origin` (SEC-04)
8. `test_secret_key_default_fails_startup_in_production` (SEC-05)
9. `test_tool_execution_denied_without_injected_approved_ref` (SEC-02)
10. `test_concurrent_approval_race_condition` (SEC-02)

---

## 6. Prioritized Implementation Plan

| Phase | Priority | Focus Area | Target Implementation Files |
| :---: | :---: | :--- | :--- |
| **Phase 1** | **P0** | **Authentication & Tenant Identity Hardening** | `backend/app/api/deps.py`, `backend/app/core/tenant.py`, `backend/app/api/routes/auth.py` |
| **Phase 2** | **P0** | **Approval Gate Authorization & Audit Binding** | `backend/app/api/routes/approvals.py`, `backend/app/approval/approval_service.py` |
| **Phase 3** | **P1** | **PostgreSQL RLS Runtime Connection Pool** | `backend/app/db/session.py`, `backend/app/core/config.py` |
| **Phase 4** | **P1** | **Production Configuration & Security Headers** | `backend/app/main.py`, `backend/app/core/config.py` |
| **Phase 5** | **P2** | **Negative Security Test Suite Implementation** | `tests/test_auth_security.py` (new test suite) |

---

## 7. Unresolved Architectural Decisions Requiring Approval

1. **Authentication Token Mechanism:** Stateless JWT Bearer tokens vs. stateful session cookies backed by PostgreSQL/Redis.
2. **Demo Tenant Lifecycle:** Completely eliminate demo auto-seeding vs. guard under `SEED_DEMO_DATA=true`.
3. **Approver Role Granularity:** Restrict consequential approvals strictly to `owner` vs. introduce an explicit `approver`/`manager` role.
4. **Separation of Duties:** Enforce mandatory two-person rule vs. allow single-owner small business approvals.

---

## 8. Delivery Report

* **Active Audit Branch:** `step-3`
* **Commit SHA:** [`07b62d6`](file:///C:/BizCrew%20AI/docs/33_STEP_3_REPORT.md)
* **Primary Audit Document:** [`docs/33_STEP_3_REPORT.md`](file:///C:/BizCrew%20AI/docs/33_STEP_3_REPORT.md)
* **Formal Implementation Report:** [`docs/34_STEP_3_IMPLEMENTATION_REPORT.md`](file:///C:/BizCrew%20AI/docs/34_STEP_3_IMPLEMENTATION_REPORT.md)
* **Application Code Modified:** None (0 lines changed).
* **Baseline Tests Run:** 285 / 285 passed (100% fidelity).
