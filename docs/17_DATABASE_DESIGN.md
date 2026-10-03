# 17 - Database Design

## 1. Database Governance Principles
- **Engine:** **PostgreSQL** (Authoritative specification detailed in [docs/22_DATABASE_ARCHITECTURE.md](file:///c:/BizCrew%20AI/docs/22_DATABASE_ARCHITECTURE.md) and decisions in [docs/23_DATABASE_DECISIONS.md](file:///c:/BizCrew%20AI/docs/23_DATABASE_DECISIONS.md)).
- **Tenant Partitioning:** Every operational business table must include `business_id` as part of its primary or composite indexing strategy.
- **Access Control:** No arbitrary SQL generation by LLM. All access occurs through static, strongly typed, parameterized repository methods.
- **Integrity:** Enforce foreign key constraints within the tenant boundary; prevent cross-tenant relations.
- **Row-Level Security (RLS):** Deferred from MVP; tenant isolation is deterministically enforced at the repository layer and verified via adversarial cross-tenant test suites.

---

## 2. Core Entities Overview (Logical Level)
The operational database supports 21 relational tables partitioned across 8 functional modules:
1. **Tenancy & Auth:** `businesses`, `users`, `business_users`
2. **Business Memory:** `business_memory`
3. **Static Registries:** `agent_registry`, `capability_registry`, `agent_capabilities`, `tool_registry`, `capability_tools`
4. **Workflow Core & Graph:** `workflows`, `workflow_tasks`, `workflow_task_dependencies`, `workflow_outputs`, `workflow_checkpoints`
5. **Safety & Approvals:** `approvals`, `approval_bindings`
6. **Execution Tracking & Idempotency:** `idempotency_keys`, `provider_ledger`
7. **Verification & Re-planning:** `verification_results`, `workflow_replans`
8. **Append-Only Auditing:** `audit_events`

---

## 3. Physical Schema & DDL Migrations
The formal PostgreSQL schema and registry seed migrations are finalized and active:
- **Baseline Schema (21 Tables):** [migrations/V001__init_schema.sql](file:///c:/BizCrew%20AI/migrations/V001__init_schema.sql)
- **Static Registries Seed (6 Agents, 13 Tools, 25 Capabilities):** [migrations/V002__seed_registries.sql](file:///c:/BizCrew%20AI/migrations/V002__seed_registries.sql)
