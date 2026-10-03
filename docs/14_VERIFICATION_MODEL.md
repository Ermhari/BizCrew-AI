# 14 - Verification Model

## 1. Zero Trust in Agent Self-Reporting
Agents are non-authoritative when assessing their own success. An agent returning `{ "success": true }` is never treated as proof of outcome.
All side-effecting operations and workflow deliverables must be validated through **independent deterministic verification**.

---

## 2. Independent Verification Sources
Verification must be performed by deterministic code inspecting external ground truth:
1. **Primary Database Reread:** Querying the PostgreSQL database using independent repository queries to confirm row creation, status mutation, or ledger balance changes.
2. **Simulator / Provider Ledgers:** Querying Mailpit, WhatsApp simulator, or Meta simulator outboxes to confirm message delivery tokens, recipient receipts, and timestamps.
3. **Supplier Portals / Simulator Ledgers:** Querying supplier B2B simulator/REST endpoints to confirm purchase order receipt and payables commitment (`supplier_ledger`).
4. **Provider Status Feeds:** Fetching independent delivery reports or payment gateway receipts.
5. **Deterministic Calculation & SQL Re-aggregation:** Independent calculation engines and SQL aggregate queries re-verifying computed metrics against raw tables.
6. **Business Rule & Schema Validation:** Independent validation against Business Memory policies and JSON Schema contracts.

---

## 3. Canonical Verification Statuses
Every completed workflow and task concludes with one of the following canonical statuses:

| Status | Definition |
|---|---|
| `VERIFIED_SUCCESS` | Independent verification confirmed all expected business state mutations and dispatches. |
| `VERIFIED_PARTIAL` | Independent verification confirmed partial completion (e.g. 80 of 100 emails verified sent in provider ledger). |
| `VERIFIED_FAILURE` | Independent verification found no trace of expected state changes despite agent self-reporting completion. |
| `PENDING_UNVERIFIED` | Asynchronous provider callbacks or delivery confirmations are pending within an acceptable verification window, or external provider state remains unconfirmed. |

---

## 4. Asynchronous Side-Effect Reconciliation
Delivery and external side effects may legitimately remain in `PENDING`, `UNKNOWN`, or `UNVERIFIED` when external provider state cannot immediately be confirmed. The system avoids blind re-execution and relies on provider ledger polling and reconciliation.
