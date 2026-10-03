# 22 - PostgreSQL Data Architecture Specification

## 1. Executive Summary & Architecture Overview

BizCrew AI relies on a strictly decoupled architecture:
- **Reasoning Layer (GLM-5.3-Flash):** Interprets natural-language business goals, identifies candidate capabilities, proposes DAG plans, and suggests bounded re-plans.
- **Deterministic Control Layer (The Orchestrator):** Validates DAGs, enforces tenant isolation, manages concurrency and transactions, binds cryptographic approvals, executes tools, records checkpoints, conducts independent outcome verification, and writes append-only audit events.

**Approved Database Decision:** **PostgreSQL** is the authoritative primary relational database for BizCrew AI. It replaces previous draft references to MySQL.

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        GLM-5.3-Flash Reasoning Layer                   │
│         (Proposes JSON DAG Plan: goal, tasks with depends_on)          │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ LLM Plan Contract
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                   Orchestrator Deterministic Engine                    │
│      (28-Point Validator, Approval Gate, Concurrency & Checkpointing)  │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Parameterized SQL / Transactions
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                   PostgreSQL Relational Persistence                    │
│                                                                        │
│  - Multi-Tenant Core (businesses, users, business_users)               │
│  - Static Registries (agents, capabilities, tools, versions)          │
│  - Business Memory (tenant rules, discount limits, supplier data)      │
│  - Workflow Memory (workflows, workflow_tasks, dependencies, outputs)  │
│  - Safety & Control (approvals, approval_bindings, checkpoints)        │
│  - Execution Tracking (idempotency_keys, provider_ledger)              │
│  - Audit & Verification (verification_results, audit_events, replans)  │
└────────────────────────────────────────────────────────────────────────┘
```

The persistence layer deterministically enforces:
1. **Zero Cross-Tenant Leakage:** Mandatory tenant keys (`business_id`) on all tenant-owned entities.
2. **Deterministic Safety Enforcement:** Action classes, approval tokens, and execution nonces stored authoritatively outside LLM control.
3. **Crash Resilience & Idempotency:** Two-phase intent/outcome persistence protecting side-effecting operations against arbitrary engine restarts.
4. **Independent Verifiability:** Explicit storage of independent verification sources, ledgers, and queries distinct from agent self-reporting.
5. **Research Reproducibility:** Immutable versioning capturing model, prompt, registry, and execution traces.

---

## 2. Entity-Relationship (ER) Model

```mermaid
erDiagram
    businesses ||--o{ business_users : has
    users ||--o{ business_users : belongs_to
    businesses ||--o{ business_memory : configures
    businesses ||--o{ workflows : owns
    
    workflows ||--o{ workflow_tasks : contains
    workflows ||--o{ workflow_checkpoints : checkpoints
    workflows ||--o{ approvals : requests
    workflows ||--o{ verification_results : verifies
    workflows ||--o{ audit_events : logs
    workflows ||--o{ workflow_replans : tracks_replan
    
    workflow_tasks ||--o{ workflow_task_dependencies : has_prerequisites
    workflow_tasks ||--o{ workflow_task_dependencies : prerequisite_for
    workflow_tasks ||--o{ workflow_outputs : produces
    workflow_tasks ||--o{ approval_bindings : binds
    workflow_tasks ||--o{ provider_ledger : executes_via
    workflow_tasks ||--o{ idempotency_keys : reserves
    
    approvals ||--o{ approval_bindings : specifies
    
    capability_registry ||--o{ agent_capabilities : maps_to
    agent_registry ||--o{ agent_capabilities : executes
    capability_registry ||--o{ capability_tools : requires
    tool_registry ||--o{ capability_tools : implements
    capability_registry ||--o{ workflow_tasks : instantiates
```

---

## 3. Multi-Tenant Model

### 3.1 Tenancy Core Rules
1. **Tenant Root:** The fundamental tenant identifier is `business_id` (UUIDv4).
2. **Immutability:** `business_id` is assigned at workflow creation from trusted session context and is strictly immutable.
3. **Foreign Ownership:** Every tenant-owned table carries `business_id REFERENCES businesses(business_id) ON DELETE RESTRICT`.
4. **LLM Boundary:** The LLM reasoning layer **never** receives, parses, selects, or outputs `business_id`.
5. **Zero Raw SQL:** The LLM cannot generate SQL. Application code interacts solely via strongly typed, parameterized repository templates.
6. **Portfolio Analysis Exception:** Cross-business analytics are prohibited unless explicitly routed through an authorized read-only system portfolio worker.

### 3.2 Evaluation of PostgreSQL Row-Level Security (RLS)
PostgreSQL supports Row-Level Security (RLS) via policies (`CREATE POLICY tenant_isolation ON table USING (business_id = current_setting('app.current_business_id')::uuid)`).

- **Defense-in-Depth Rationale:** RLS provides database-level enforcement against accidental omission of `WHERE business_id = ...` in repository code.
- **Connection Pooling Friction:** High-performance connection poolers (e.g. PgBouncer in transaction pooling mode) make session-level `SET app.current_business_id` tricky because settings can leak across transactions unless wrapped strictly with `SET LOCAL` within every active transaction block.
- **Background Worker & Migration Complications:** Migration runners, superuser tasks, and async cross-tenant aggregation workers must bypass RLS, requiring careful role-level exemptions.
- **Architectural Status:**
  `PROPOSED DATABASE-SECURITY DECISION (RLS) [WAITING FOR USER APPROVAL]`
  *Recommendation for MVP:* Rely primarily on strict repository-level parameterized query enforcement with unit and integration tests. Add RLS in Phase 3 after transaction pooler conventions are formalized.

---

## 4. Master Table Catalog

| Table Name | Category | Primary Key | Tenant Scoped | Retention Target | Description |
|---|---|---|---|---|---|
| `businesses` | Core / Tenancy | `business_id` | Yes (Self) | Permanent | Tenant organizations and global metadata |
| `users` | Auth / Identity | `user_id` | No (Global) | Permanent | Human operators and system administrators |
| `business_users` | Auth / Access | `(business_id, user_id)` | Yes | Permanent | Role-based tenant memberships |
| `business_memory` | Memory | `memory_id` | Yes | Permanent | Tenant operational rules, discount caps, supplier configs |
| `agent_registry` | Registry | `agent_id` | No (Global) | Permanent (Versioned) | Canonical definition of the 5 fixed agents |
| `capability_registry` | Registry | `capability_id` | No (Global) | Permanent (Versioned) | Canonical definition of the 25 fixed capabilities |
| `agent_capabilities` | Registry | `(agent_id, capability_id, registry_version)` | No | Permanent (Versioned) | Mapping of capabilities to owning agents |
| `tool_registry` | Registry | `tool_id` | No (Global) | Permanent (Versioned) | Integration connectors and execution adapters |
| `capability_tools` | Registry | `(capability_id, tool_id, registry_version)` | No | Permanent (Versioned) | Allowed tools per capability |
| `workflows` | Workflow Core | `workflow_id` | Yes | 1 Year / Indefinite | Master state machine and goal record for a workflow |
| `workflow_tasks` | Workflow Core | `task_id` | Yes | 1 Year / Indefinite | Individual DAG tasks and execution states |
| `workflow_task_dependencies` | Workflow Core | `(task_id, depends_on_task_id)` | Yes | 1 Year / Indefinite | DAG dependency edges |
| `workflow_outputs` | Workflow Memory | `output_id` | Yes | 1 Year / Indefinite | Validated task output references and payloads |
| `workflow_checkpoints` | Workflow State | `checkpoint_id` | Yes | 1 Year / Indefinite | Resumable state snapshots post-task completion |
| `approvals` | Safety / Gate | `approval_id` | Yes | Permanent (Audit) | Human approval requests, states, and decisions |
| `approval_bindings` | Safety / Gate | `binding_id` | Yes | Permanent (Audit) | Cryptographic parameter and content hashes for approvals |
| `idempotency_keys` | Reliability | `idempotency_key` | Yes | 90 Days / Reconfigurable | Unique keys preventing duplicate external operations |
| `provider_ledger` | Reliability | `ledger_id` | Yes | 1 Year / Indefinite | Outbox record of all real and simulated connector dispatches |
| `verification_results` | Verification | `verification_id` | Yes | Permanent (Audit) | Independent ground-truth outcome verification records |
| `workflow_replans` | Failure Recovery | `replan_id` | Yes | Permanent (Audit) | History and rationale for permitted single re-plan |
| `audit_events` | Compliance / Audit | `audit_id` | Yes | Permanent (Append-Only) | Immutable structured timeline of all workflow events |

---

## 5. Detailed Table Specifications

### 5.1 Tenancy & Identity Tables

#### `businesses`
- **Purpose:** Canonical record of tenant business accounts.
- **Tenant Scoped:** Root tenant entity.
- **Data Classification:** Business Operational / Non-PII.
- **Columns:**
  - `business_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique tenant ID.
  - `name` (`VARCHAR(255)`, NOT NULL): Official trading or business name.
  - `slug` (`VARCHAR(100)`, NOT NULL, UNIQUE): URL-friendly unique identifier.
  - `is_active` (`BOOLEAN`, NOT NULL, DEFAULT `TRUE`): Tenant status flag.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`): Timestamp of registration.
  - `updated_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`): Timestamp of last mutation.

#### `users`
- **Purpose:** Operator identities capable of initiating goals and signing off approvals.
- **Tenant Scoped:** Global entity mapped to tenants via `business_users`.
- **Data Classification:** PII (Email, Name).
- **Columns:**
  - `user_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique user ID.
  - `email` (`VARCHAR(255)`, NOT NULL, UNIQUE): Operator email address.
  - `full_name` (`VARCHAR(255)`, NOT NULL): Operator legal name.
  - `role` (`VARCHAR(50)`, NOT NULL, CHECK `role IN ('owner', 'manager', 'operator', 'auditor')`): System-wide default role.
  - `is_active` (`BOOLEAN`, NOT NULL, DEFAULT `TRUE`): Active state.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`): Registration timestamp.
  - `updated_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`): Mutation timestamp.

#### `business_users`
- **Purpose:** Multi-tenant association between operators and businesses.
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant link.
  - `user_id` (`UUID`, NOT NULL, FK `users(user_id) ON DELETE RESTRICT`): User link.
  - `tenant_role` (`VARCHAR(50)`, NOT NULL, CHECK `tenant_role IN ('owner', 'admin', 'operator', 'viewer')`): Role within this business.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
- **Primary Key:** `(business_id, user_id)`

---

### 5.2 Business Memory Table

#### `business_memory`
- **Purpose:** Long-term, persistent, tenant-scoped operational rules, discount caps, supplier info, and communication guidelines.
- **Tenant Scoped:** Yes (`business_id`).
- **Key Safety Rule:** Writes require human owner confirmation. May tighten global safety policies, never relax them.
- **Columns:**
  - `memory_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique entry identifier.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant owner.
  - `category` (`VARCHAR(50)`, NOT NULL, CHECK `category IN ('rule', 'discount_limit', 'supplier', 'communication', 'preference')`): Structured category.
  - `key` (`VARCHAR(100)`, NOT NULL): Lookup key (e.g. `max_discount_percentage`, `preferred_sms_channel`).
  - `value_text` (`TEXT`, NULL): Simple textual rule or policy string.
  - `value_numeric` (`NUMERIC(12, 4)`, NULL): Numerical limit (e.g. `15.0000` for 15%).
  - `value_json` (`JSONB`, NULL): Structured config (e.g. supplier API endpoints, phone contacts).
  - `confirmed_by_user_id` (`UUID`, NOT NULL, FK `users(user_id) ON DELETE RESTRICT`): Explicit human confirmation.
  - `version` (`INTEGER`, NOT NULL, DEFAULT `1`): Incremental rule version.
  - `is_active` (`BOOLEAN`, NOT NULL, DEFAULT `TRUE`): Active rule toggle.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
  - `updated_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
- **Unique Constraint:** `(business_id, category, key, version)`

---

### 5.3 Static Registries (Code-Controlled Reference Data)

#### `agent_registry`
- **Purpose:** Defines the 5 fixed MVP agents.
- **Tenant Scoped:** No (Global platform reference).
- **Columns:**
  - `agent_id` (`VARCHAR(50)`, PK): Canonical slug (`customer_agent`, `finance_agent`, `inventory_agent`, `marketing_agent`, `communication_agent`, `orchestrator`).
  - `name` (`VARCHAR(100)`, NOT NULL): Human-readable name.
  - `description` (`TEXT`, NOT NULL): Functional domain definition.
  - `is_active` (`BOOLEAN`, NOT NULL, DEFAULT `TRUE`): Operational availability.
  - `registry_version` (`VARCHAR(20)`, NOT NULL, DEFAULT `'1.0.0'`): Version tracking.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)

#### `capability_registry`
- **Purpose:** Defines the 25 fixed canonical business capabilities and their immutable action classes.
- **Tenant Scoped:** No (Global platform reference).
- **Columns:**
  - `capability_id` (`VARCHAR(50)`, PK): Canonical name (1 of 25 approved capabilities).
  - `action_class` (`VARCHAR(20)`, NOT NULL, CHECK `action_class IN ('read', 'draft', 'send', 'money', 'modify')`): Authoritative action class.
  - `description` (`TEXT`, NOT NULL): Functional scope description.
  - `requires_approval` (`BOOLEAN`, NOT NULL): Derived deterministically (`action_class IN ('send', 'money', 'modify')`).
  - `input_schema` (`JSONB`, NOT NULL): Formal JSON Schema defining required/allowed input keys.
  - `output_schema` (`JSONB`, NOT NULL): Formal JSON Schema defining validated output structure.
  - `data_scopes` (`TEXT[]`, NOT NULL): Scopes touched (e.g. `['customers:read', 'campaigns:write']`).
  - `verification_rule` (`VARCHAR(100)`, NOT NULL): Identifier of independent verification algorithm.
  - `registry_version` (`VARCHAR(20)`, NOT NULL, DEFAULT `'1.0.0'`)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)

#### `agent_capabilities`
- **Purpose:** Authoritative mapping of which agent owns which capability.
- **Columns:**
  - `agent_id` (`VARCHAR(50)`, NOT NULL, FK `agent_registry(agent_id)`): Owning agent.
  - `capability_id` (`VARCHAR(50)`, NOT NULL, FK `capability_registry(capability_id)`): Capability.
  - `registry_version` (`VARCHAR(20)`, NOT NULL): Version binding.
- **Primary Key:** `(agent_id, capability_id, registry_version)`

#### `tool_registry`
- **Purpose:** Authoritative catalog of approved real and simulated tool adapters.
- **Columns:**
  - `tool_id` (`VARCHAR(50)`, PK): Connector slug (`postgres_repo`, `cost_calculator`, `moving_average`, `llm_generate`, `template_renderer`, `report_builder`, `ui_prompt`, `supplier_api`, `supplier_simulator`, `smtp_mailpit`, `whatsapp_simulator`, `meta_simulator`, `csv_parser`).
  - `name` (`VARCHAR(100)`, NOT NULL): Tool name.
  - `connector_type` (`VARCHAR(30)`, NOT NULL, CHECK `connector_type IN ('database', 'calculation', 'synthesis', 'ui', 'email', 'messaging', 'social', 'supply_chain', 'file')`)
  - `is_simulated` (`BOOLEAN`, NOT NULL, DEFAULT `FALSE`): Real vs Simulator flag.
  - `supports_failure_injection` (`BOOLEAN`, NOT NULL, DEFAULT `FALSE`): Resilience test flag.
  - `is_active` (`BOOLEAN`, NOT NULL, DEFAULT `TRUE`)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)

#### `capability_tools`
- **Purpose:** Permitted tool adapters per capability.
- **Columns:**
  - `capability_id` (`VARCHAR(50)`, NOT NULL, FK `capability_registry(capability_id)`): Capability.
  - `tool_id` (`VARCHAR(50)`, NOT NULL, FK `tool_registry(tool_id)`): Allowed tool.
  - `is_default` (`BOOLEAN`, NOT NULL, DEFAULT `TRUE`): Primary adapter toggle.
  - `registry_version` (`VARCHAR(20)`, NOT NULL)
- **Primary Key:** `(capability_id, tool_id, registry_version)`

---

### 5.4 Workflow Memory & Execution Tables

#### `workflows`
- **Purpose:** Master state machine for an end-to-end user goal execution.
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `workflow_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique workflow identifier.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Immutable tenant owner.
  - `created_by_user_id` (`UUID`, NOT NULL, FK `users(user_id) ON DELETE RESTRICT`): Operator who submitted the goal.
  - `natural_language_goal` (`TEXT`, NOT NULL): Original, unmodified prompt string.
  - `structured_goal` (`JSONB`, NULL): Normalized intent representation produced during planning.
  - `status` (`VARCHAR(30)`, NOT NULL, CHECK `status IN ('CREATED', 'PLANNING', 'VALIDATING', 'READY', 'RUNNING', 'WAITING_APPROVAL', 'VERIFYING', 'COMPLETED', 'FAILED', 'PARTIAL', 'BLOCKED', 'NEEDS_CLARIFICATION', 'CANCELLED')`): Fixed workflow state machine.
  - `validation_attempts` (`INTEGER`, NOT NULL, DEFAULT `0`, CHECK `validation_attempts <= 2`): LLM correction cycle counter.
  - `replan_count` (`INTEGER`, NOT NULL, DEFAULT `0`, CHECK `replan_count <= 1`): Strictly bounded re-planning counter.
  - `registry_version` (`VARCHAR(20)`, NOT NULL): Bound capability registry version.
  - `model_version` (`VARCHAR(50)`, NOT NULL, DEFAULT `'glm-5.3-flash'`): Bound LLM reasoning model.
  - `prompt_version` (`VARCHAR(20)`, NOT NULL): Version of orchestration prompt template.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
  - `updated_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
  - `completed_at` (`TIMESTAMPTZ`, NULL): Final termination timestamp.

#### `workflow_tasks`
- **Purpose:** Granular task nodes within the workflow DAG.
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `task_id` (`VARCHAR(50)`, NOT NULL): Task identifier unique within the workflow (e.g. `t1`, `t2`).
  - `workflow_id` (`UUID`, NOT NULL, FK `workflows(workflow_id) ON DELETE RESTRICT`): Parent workflow.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant scope.
  - `capability_id` (`VARCHAR(50)`, NOT NULL, FK `capability_registry(capability_id)`): Bound capability.
  - `agent_id` (`VARCHAR(50)`, NOT NULL, FK `agent_registry(agent_id)`): Deterministically resolved agent.
  - `action_class` (`VARCHAR(20)`, NOT NULL, CHECK `action_class IN ('read', 'draft', 'send', 'money', 'modify')`): Injected authoritative action class.
  - `status` (`VARCHAR(30)`, NOT NULL, CHECK `status IN ('PENDING', 'READY', 'RUNNING', 'WAITING_APPROVAL', 'RETRYING', 'COMPLETED', 'FAILED', 'BLOCKED', 'SKIPPED', 'CANCELLED')`): Fixed task state machine.
  - `input_parameters` (`JSONB`, NOT NULL): Validated input arguments (with references resolved).
  - `retry_count` (`INTEGER`, NOT NULL, DEFAULT `0`): Task-level retry counter.
  - `max_retries` (`INTEGER`, NOT NULL, DEFAULT `3`): Maximum permitted retries.
  - `error_message` (`TEXT`, NULL): Last encountered error string.
  - `approved_ref` (`VARCHAR(100)`, NULL): Injected approval reference nonce if action class requires approval.
  - `started_at` (`TIMESTAMPTZ`, NULL): Execution start timestamp.
  - `completed_at` (`TIMESTAMPTZ`, NULL): Execution finish timestamp.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
  - `updated_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
- **Primary Key:** `(workflow_id, task_id)`

#### `workflow_task_dependencies`
- **Purpose:** Directed edges in the DAG graph.
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `workflow_id` (`UUID`, NOT NULL, FK `workflows(workflow_id) ON DELETE RESTRICT`): Parent workflow.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant context.
  - `task_id` (`VARCHAR(50)`, NOT NULL): Downstream dependent task.
  - `depends_on_task_id` (`VARCHAR(50)`, NOT NULL): Upstream prerequisite task.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
- **Primary Key:** `(workflow_id, task_id, depends_on_task_id)`
- **Check Constraint:** `task_id <> depends_on_task_id` (Prevents self-dependencies).
- **Foreign Key:** `(workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id)`
- **Foreign Key:** `(workflow_id, depends_on_task_id) REFERENCES workflow_tasks(workflow_id, task_id)`

#### `workflow_outputs`
- **Purpose:** Stores validated outputs of completed tasks to satisfy downstream references (`$t1.customer_list`).
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `output_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique output entry.
  - `workflow_id` (`UUID`, NOT NULL): Parent workflow.
  - `task_id` (`VARCHAR(50)`, NOT NULL): Source task.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant isolation.
  - `field_name` (`VARCHAR(100)`, NOT NULL): Output field key (e.g. `customer_list`, `discount_code`).
  - `output_data` (`JSONB`, NOT NULL): Validated payload conforming to output schema.
  - `item_count` (`INTEGER`, NULL): Cardinality for array outputs (used for idempotency checks).
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
- **Foreign Key:** `(workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id)`
- **Unique Constraint:** `(workflow_id, task_id, field_name)`

#### `workflow_checkpoints`
- **Purpose:** Immutable state snapshots saved after every task completion to enable crash resumption.
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `checkpoint_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique checkpoint identifier.
  - `workflow_id` (`UUID`, NOT NULL, FK `workflows(workflow_id) ON DELETE RESTRICT`): Parent workflow.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant isolation.
  - `step_number` (`INTEGER`, NOT NULL): Monotonically increasing checkpoint sequence number.
  - `last_completed_task_id` (`VARCHAR(50)`, NOT NULL): Triggering task.
  - `snapshot_state` (`JSONB`, NOT NULL): Complete serializable snapshot of remaining DAG nodes and memory state.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
- **Unique Constraint:** `(workflow_id, step_number)`

---

### 5.5 Safety, Approvals & Idempotency Tables

#### `approvals`
- **Purpose:** Authoritative human approval gate records.
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `approval_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique approval request ID.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant isolation.
  - `workflow_id` (`UUID`, NOT NULL, FK `workflows(workflow_id) ON DELETE RESTRICT`): Active workflow.
  - `task_id` (`VARCHAR(50)`, NOT NULL): Target task requiring approval.
  - `status` (`VARCHAR(20)`, NOT NULL, CHECK `status IN ('WAITING_APPROVAL', 'APPROVED', 'DENIED', 'EXPIRED')`): Approval state.
  - `decided_by_user_id` (`UUID`, NULL, FK `users(user_id) ON DELETE RESTRICT`): Human operator who approved or denied.
  - `decision_reason` (`TEXT`, NULL): Optional operator feedback.
  - `expires_at` (`TIMESTAMPTZ`, NOT NULL): Timestamp after which token expires.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
  - `decided_at` (`TIMESTAMPTZ`, NULL)
- **Foreign Key:** `(workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id)`

#### `approval_bindings`
- **Purpose:** Cryptographic binding of parameters to ensure operator approves *exact* content, audience, and channel.
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `binding_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique binding record.
  - `approval_id` (`UUID`, NOT NULL, UNIQUE, FK `approvals(approval_id) ON DELETE RESTRICT`): Parent approval request.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant context.
  - `workflow_id` (`UUID`, NOT NULL): Workflow link.
  - `task_id` (`VARCHAR(50)`, NOT NULL): Task link.
  - `capability_id` (`VARCHAR(50)`, NOT NULL, FK `capability_registry(capability_id)`): Bound capability.
  - `channel` (`VARCHAR(50)`, NOT NULL): Channel identifier (e.g. `smtp`, `whatsapp`, `meta`).
  - `content_hash` (`CHAR(64)`, NOT NULL): SHA-256 hash of payload/message body.
  - `recipient_list_hash` (`CHAR(64)`, NULL): SHA-256 hash of targeted recipient IDs.
  - `single_use_nonce` (`VARCHAR(64)`, NOT NULL, UNIQUE): Single-use cryptographic nonce consumed upon execution.
  - `is_consumed` (`BOOLEAN`, NOT NULL, DEFAULT `FALSE`): Consumption tracking flag.
  - `consumed_at` (`TIMESTAMPTZ`, NULL)
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
- **Foreign Key:** `(workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id)`

#### `idempotency_keys`
- **Purpose:** Stable idempotency keys for duplicate-side-effect prevention and execution reconciliation.
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `idempotency_key` (`VARCHAR(255)`, PK): Stable deterministic key (`workflow_id:task_id:recipient_id` for batch sends).
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant context.
  - `workflow_id` (`UUID`, NOT NULL, FK `workflows(workflow_id) ON DELETE RESTRICT`): Workflow context.
  - `task_id` (`VARCHAR(50)`, NOT NULL): Task context.
  - `recipient_id` (`VARCHAR(100)`, NULL): Distinct recipient identifier where applicable.
  - `operation_type` (`VARCHAR(50)`, NOT NULL): Type of side effect.
  - `status` (`VARCHAR(20)`, NOT NULL, CHECK `status IN ('INTENT_RECORDED', 'EXECUTED', 'FAILED')`): 2-phase execution status.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
  - `executed_at` (`TIMESTAMPTZ`, NULL)
- **Foreign Key:** `(workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id)`

---

### 5.6 External Tracking, Verification & Recovery Tables

#### `provider_ledger`
- **Purpose:** Outbox ledger for all real and simulated connector invocations (Mailpit, WhatsApp, Meta).
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `ledger_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique ledger entry.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant isolation.
  - `workflow_id` (`UUID`, NOT NULL, FK `workflows(workflow_id) ON DELETE RESTRICT`): Workflow context.
  - `task_id` (`VARCHAR(50)`, NOT NULL): Task context.
  - `tool_id` (`VARCHAR(50)`, NOT NULL, FK `tool_registry(tool_id)`): Target tool adapter.
  - `idempotency_key` (`VARCHAR(255)`, NOT NULL, FK `idempotency_keys(idempotency_key)`): Stable idempotency key.
  - `recipient_identifier` (`VARCHAR(150)`, NULL): Target email, phone, or account ID.
  - `dispatch_status` (`VARCHAR(20)`, NOT NULL, CHECK `dispatch_status IN ('PENDING', 'ACCEPTED', 'DELIVERED', 'FAILED', 'UNKNOWN', 'UNVERIFIED')`): Canonical delivery state.
  - `external_reference_id` (`VARCHAR(255)`, NULL): Message ID or transaction ID returned by provider/simulator.
  - `response_payload` (`JSONB`, NULL): Raw connector response payload.
  - `error_details` (`TEXT`, NULL): Failure details if rejected by provider.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
  - `updated_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)
- **Foreign Key:** `(workflow_id, task_id) REFERENCES workflow_tasks(workflow_id, task_id)`

#### `verification_results`
- **Purpose:** Independent deterministic outcome verification records.
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `verification_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique verification entry.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant context.
  - `workflow_id` (`UUID`, NOT NULL, FK `workflows(workflow_id) ON DELETE RESTRICT`): Workflow context.
  - `task_id` (`VARCHAR(50)`, NULL): Task verified (or NULL if workflow-level verification).
  - `verification_rule` (`VARCHAR(100)`, NOT NULL): Verification algorithm identifier.
  - `source_type` (`VARCHAR(50)`, NOT NULL, CHECK `source_type IN ('database_reread', 'simulator_ledger', 'supplier_ledger', 'provider_status_feed', 'sql_reaggregation', 'business_rule_validation', 'deterministic_calculation', 'schema_validation', 'ui_response_received')`): Ground-truth source.
  - `status` (`VARCHAR(30)`, NOT NULL, CHECK `status IN ('VERIFIED_SUCCESS', 'VERIFIED_PARTIAL', 'VERIFIED_FAILURE', 'PENDING_UNVERIFIED')`): Canonical verification status.
  - `expected_count` (`INTEGER`, NULL): Expected records or messages.
  - `verified_count` (`INTEGER`, NULL): Confirmed records or messages.
  - `discrepancy_details` (`JSONB`, NULL): Trace of discrepancies found.
  - `verified_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)

#### `workflow_replans`
- **Purpose:** Tracks the single permitted re-plan attempt per workflow.
- **Tenant Scoped:** Yes (`business_id`).
- **Columns:**
  - `replan_id` (`UUID`, PK, DEFAULT `gen_random_uuid()`): Unique re-plan event ID.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant context.
  - `workflow_id` (`UUID`, NOT NULL, UNIQUE, FK `workflows(workflow_id) ON DELETE RESTRICT`): Strictly 1 per workflow.
  - `triggering_task_id` (`VARCHAR(50)`, NOT NULL): Failed task that triggered re-planning.
  - `triggering_error` (`TEXT`, NOT NULL): Detailed error message passed to LLM.
  - `preserved_task_ids` (`TEXT[]`, NOT NULL): List of completed tasks preserved without re-execution.
  - `new_task_ids` (`TEXT[]`, NOT NULL): New tasks proposed by the re-plan.
  - `replan_rationale` (`TEXT`, NOT NULL): LLM-generated justification for new plan.
  - `created_at` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`)

---

### 5.7 Audit Logging Table

#### `audit_events`
- **Purpose:** Append-only immutable ledger of all orchestrator actions, security decisions, and state mutations.
- **Tenant Scoped:** Yes (`business_id`).
- **Security Rule:** Append-only. PII automatically masked.
- **Columns:**
  - `audit_id` (`BIGSERIAL`, PK): Monotonically increasing sequenced ID.
  - `business_id` (`UUID`, NOT NULL, FK `businesses(business_id) ON DELETE RESTRICT`): Tenant context.
  - `workflow_id` (`UUID`, NULL, FK `workflows(workflow_id) ON DELETE RESTRICT`): Associated workflow.
  - `step` (`INTEGER`, NOT NULL): Sequence step index within workflow lifecycle.
  - `event_type` (`VARCHAR(50)`, NOT NULL): Canonical event slug (e.g. `WORKFLOW_CREATED`, `PLAN_VALIDATED`, `APPROVAL_REQUESTED`, `APPROVAL_GRANTED`, `INTENT_RECORDED`, `TOOL_DISPATCHED`, `TASK_COMPLETED`, `REPLAN_INITIATED`, `VERIFICATION_COMPLETED`).
  - `actor` (`VARCHAR(100)`, NOT NULL): Identity (`user:<uuid>`, `system:orchestrator`, `model:glm-5.3-flash`).
  - `payload_json` (`JSONB`, NOT NULL): Detailed structured event payload (with PII masked).
  - `prompt_hash` (`CHAR(64)`, NULL): SHA-256 hash of LLM prompt if event involves reasoning.
  - `response_hash` (`CHAR(64)`, NULL): SHA-256 hash of LLM completion.
  - `registry_version` (`VARCHAR(20)`, NOT NULL): Active registry version.
  - `model_version` (`VARCHAR(50)`, NULL): Active model version.
  - `timestamp` (`TIMESTAMPTZ`, NOT NULL, DEFAULT `NOW()`): Immutably stamped time.

---

## 6. Relationships & Foreign Key Integrity

1. **Cascades Prohibited:** All tenant foreign keys utilize `ON DELETE RESTRICT` to prevent accidental cascading deletion of historical audit logs, workflows, or financial records.
2. **Compound Keys for Tasks:** Workflow tasks and dependencies utilize compound foreign keys `(workflow_id, task_id)` ensuring tasks cannot reference tasks belonging to different workflows.
3. **Registry Version Binding:** Workflows record their initial `registry_version`, and task capabilities are verified against `capability_registry` to preserve historical reproducibility.

---

## 7. PostgreSQL Data Type Decisions

- **`UUID` vs `BIGINT`:**
  - Primary business entities (`business_id`, `workflow_id`, `output_id`, `approval_id`) use native `UUIDv4`. This prevents enumeration attacks and allows client-side ID pre-generation for idempotency.
  - `audit_events` uses `BIGSERIAL` to ensure physical monotonic ordering of audit entries.
- **`TIMESTAMPTZ`:**
  - All temporal fields strictly use `TIMESTAMP WITH TIME ZONE` stored in UTC to eliminate timezone ambiguity.
- **`JSONB` vs Strongly Typed Columns:**
  - Core business invariants (states, action classes, error counts, retry limits, nonces, hashes) use strongly typed scalar columns.
  - `JSONB` is reserved exclusively for validated dynamic structures (e.g. task inputs conforming to capability schemas, task output payloads, checkpoint snapshots, audit payloads).
- **`CHAR(64)` for Hashes:**
  - Cryptographic content hashes, recipient hashes, and prompt/response hashes use fixed-width `CHAR(64)` storing hexadecimal SHA-256 digests.

---

## 8. Indexing Strategy

| Index Name | Target Table | Columns | Query Pattern / Purpose |
|---|---|---|---|
| `idx_business_users_user` | `business_users` | `(user_id)` | Fast lookup of all businesses an operator belongs to. |
| `idx_workflows_tenant_status` | `workflows` | `(business_id, status, created_at DESC)` | Dashboard filtering of active workflows per tenant. |
| `idx_workflow_tasks_lookup` | `workflow_tasks` | `(workflow_id, status)` | Orchestrator ready-task polling and DAG advancement. |
| `idx_task_deps_lookup` | `workflow_task_dependencies` | `(workflow_id, depends_on_task_id)` | Fast dependency satisfaction checking upon task completion. |
| `idx_approvals_pending` | `approvals` | `(business_id, status, expires_at)` | Operator pending approval list and expiration sweeps. |
| `idx_approval_bindings_nonce` | `approval_bindings` | `(single_use_nonce)` | Instant cryptographic verification of approval tokens. |
| `idx_idempotency_lookup` | `idempotency_keys` | `(business_id, idempotency_key)` | Duplicate prevention and execution reconciliation checks prior to dispatch. |
| `idx_provider_ledger_key` | `provider_ledger` | `(idempotency_key, dispatch_status)` | Checking connector outbox state during crash recovery. |
| `idx_verification_wf` | `verification_results` | `(workflow_id, status)` | Final outcome aggregation and reporting. |
| `idx_audit_events_wf_step` | `audit_events` | `(workflow_id, step)` | Linear reconstruction of workflow audit trails. |
| `idx_audit_events_tenant_time` | `audit_events` | `(business_id, timestamp DESC)` | Tenant-level compliance export and log querying. |

---

## 9. Transaction Boundaries & External Side Effects

### 9.1 The Non-Atomic Side-Effect Rule
**Critical Rule:** A database transaction must **NEVER** span an external API call or communication dispatch. PostgreSQL transactions can rollback local rows, but cannot rollback external emails, WhatsApp messages, or financial debits.

### 9.2 Transaction Boundary Specifications

```text
Step 1: INTENT TRANSACTION (Local DB)
  BEGIN;
    - Insert idempotency key (status = 'INTENT_RECORDED')
    - Insert provider_ledger entry (status = 'PENDING')
    - Consume approval nonce (is_consumed = TRUE)
    - Update task status = 'RUNNING'
  COMMIT;

Step 2: DISPATCH (External Call - No Active DB Transaction)
    - Call WhatsApp / SMTP / Payment Tool Connector
    - Receive external response or timeout

Step 3: OUTCOME TRANSACTION (Local DB)
  BEGIN;
    - Update provider_ledger (dispatch_status = 'DELIVERED' or 'FAILED')
    - Update idempotency_key (status = 'EXECUTED')
    - Write task output to workflow_outputs
    - Update task status = 'COMPLETED'
    - Insert workflow_checkpoints record
    - Insert audit_events record
  COMMIT;
```

---

## 10. Concurrency Strategy & Per-Tenant Locking

### 10.1 Concurrency Rules
- **Concurrent Reads:** Read-only tasks (`action_class = 'read'`) may execute in parallel across different workflows or within the same workflow.
- **Per-Tenant Serialization for Side Effects:** Tasks with action classes `modify`, `send`, or `money` require mutual exclusion per tenant to prevent race conditions (e.g. double spending, duplicate outreach, conflicting inventory allocation).

### 10.2 PostgreSQL Advisory Locks vs Row Locks
- **Evaluated:** Row locks (`SELECT FOR UPDATE FROM businesses WHERE business_id = ...`).
  - *Drawback:* Keeps physical table rows locked, blocking unrelated read operations and risking long transaction lock contention.
- **Recommended & Approved:** **PostgreSQL Transaction-Scoped Advisory Locks** (`pg_try_advisory_xact_lock(hashtext(:business_id || ':side_effects'))`).
  - *Mechanism:* Computes a 64-bit integer hash from `business_id` and acquires an application-level advisory lock at transaction start.
  - *Behavior:* If another side-effecting task for the same tenant is executing, `pg_try_advisory_xact_lock` returns false, allowing the orchestrator to defer the task cleanly without database deadlocks.

---

## 11. Authoritative Reliability, Idempotency & Crash-Window Model

### 11.1 The Research & Reliability Principle
**Authoritative Research Claim:**
> *"BizCrew provides bounded, idempotency-aware and reconciliation-based recovery for external side effects. The system does not assume exactly-once semantics from arbitrary external providers. When provider state is ambiguous, the system avoids blind re-execution and records the outcome as PENDING/UNVERIFIED or UNKNOWN until it can be reconciled."*

BizCrew AI explicitly does **NOT** claim:
- Guaranteed exactly-once external execution.
- Guaranteed at-most-once external execution against arbitrary third-party providers.
- Zero duplicate execution under every external provider failure mode.
- Transactional rollback of external APIs.

### 11.2 Database Transactional State vs. External Side-Effect Execution
A strict architectural distinction is maintained between:
1. **Database ACID Transactional State:** PostgreSQL transactions provide atomicity, consistency, and isolation for local database state (task transitions, outputs, checkpoints, and audit records).
2. **External Side-Effect Execution:** External communication connectors (SMTP, WhatsApp) and supply chain APIs cannot be rolled back by PostgreSQL transaction aborts. 

To bridge this boundary, BizCrew relies on **stable idempotency keys, provider/simulator ledgers, intent records, outcome records, and reconciliation** to prevent unintended duplicate side effects.

### 11.3 Stable Idempotency Key Specification
- **Batch Messaging Dispatches:**
  $$\text{idempotency\_key} = \text{workflow\_id} + \text{":"} + \text{task\_id} + \text{":"} + \text{recipient\_id}$$
  The retry attempt number **MUST NOT** be included. If an attempt times out, the retry uses the identical key so the provider/simulator ledger recognizes the retry and prevents duplicate outreach. Retries target only failed recipients.
- **Non-Recipient Side Effects (e.g. Supplier Orders):**
  $$\text{idempotency\_key} = \text{workflow\_id} + \text{":"} + \text{task\_id} + \text{":"} + \text{reorder\_draft\_id}$$
  Uses a stable workflow/task/business/action-derived key enforced via unique constraints.

### 11.4 Crash-Window Execution Sequence
Every side-effecting task (`send`, `money`, `modify`) executes across three deterministic phases:

```text
Phase 1: DATABASE INTENT TRANSACTION
  BEGIN;
    - Validate approval token and bindings
    - Create intent record in idempotency_keys (status = 'INTENT_RECORDED')
    - Create provider_ledger record (dispatch_status = 'PENDING')
    - Consume single-use approval nonce (is_consumed = TRUE)
    - Transition task status to 'RUNNING'
  COMMIT;

Phase 2: EXTERNAL DISPATCH (Zero Open DB Transactions)
    - Call external connector / provider API (e.g. WhatsApp, Mailpit, Supplier API)
    - Receive connector response, network error, or timeout

Phase 3: DATABASE OUTCOME TRANSACTION
  BEGIN;
    - Record provider outcome in provider_ledger (dispatch_status = 'DELIVERED' or 'FAILED')
    - Update idempotency_keys (status = 'EXECUTED')
    - Persist task output to workflow_outputs
    - Save workflow state snapshot to workflow_checkpoints
    - Write structured event to audit_events
    - Transition task status to 'COMPLETED' (or 'FAILED')
  COMMIT;
```

### 11.5 Crash Recovery Scenarios & Protocol

During orchestrator crash recovery or startup resumption:

- **CASE A: Database intent committed → external action not yet executed → process crashes**
  - *State:* `idempotency_keys` shows `INTENT_RECORDED`; `provider_ledger` shows `PENDING`.
  - *Recovery:* Query provider/simulator ledger using the stable idempotency key before dispatching. If the ledger confirms the request never reached the provider, proceed with dispatch.

- **CASE B: External action succeeds → process crashes before outcome transaction commits**
  - *State:* External provider executed the action, but local database still shows `RUNNING` or `INTENT_RECORDED`.
  - *Recovery:* Query provider/simulator ledger using the stable idempotency key. If previous execution is confirmed: **DO NOT resend**. Reconcile the local database by executing Phase 3 (Outcome Transaction) to record the confirmed outcome and advance the checkpoint.

- **CASE C: External provider cannot determine whether the action occurred**
  - *State:* External provider returns timeout, connection drop, or indeterminate status during query.
  - *Result:* Mark task outcome as **`PENDING` / `UNKNOWN` / `UNVERIFIED`**.
  - *Rule:* **DO NOT blindly resend a consequential side effect.** Escalate to the operator via `request_owner_clarification` or await delivery reconciliation.

- **CASE D: Provider explicitly reports failure before execution**
  - *State:* Provider returned a definitive pre-execution rejection (e.g. rate limit, bad payload, temporary service unavailable).
  - *Recovery:* Retry is permitted according to the task-level retry budget with exponential backoff. Retries reuse the stable idempotency key.

---

## 12. Verification & Provider Ledger Model

- **Ledger Independence:** The `provider_ledger` records the actual connector dispatch receipt.
- **Verification Independence:** The `verification_results` table stores the output of an independent verification query executed after completion (e.g. querying Mailpit API for received messages, or querying PostgreSQL business tables for updated inventory balances).
- **Asynchronous Status Handling:** If a provider takes time to deliver, verification yields `PENDING_UNVERIFIED`. The orchestrator polls or waits for webhooks without marking the workflow failed.

---

## 13. Audit Trail & Sensitive Data Protection

- **Append-Only Enforcement:** Database users assigned to the orchestrator application role are granted `INSERT` and `SELECT` on `audit_events`, but explicitly denied `UPDATE` and `DELETE`.
- **PII Scrubbing Policy:** Before storing `payload_json`:
  - Phone numbers are masked (e.g. `+1 ***-***-1234`).
  - Email addresses are masked (e.g. `j***@example.com`).
  - Customer personal names are replaced with pseudonymized IDs (`cust_9821`).

---

## 14. Registry Versioning & Research Reproducibility

To support scientific evaluation and auditability, every execution trace records:
- `registry_version`: Version of the 25 capabilities and mappings.
- `model_version`: Reasoning engine identifier (`glm-5.3-flash`).
- `prompt_version`: Semantic version of system prompts used for goal parsing and re-planning.
- `prompt_hash` & `response_hash`: Exact SHA-256 digests of LLM input and raw output.

A past workflow can be completely reconstructed and verified against the exact registry snapshot active at its creation time.

---

## 15. Database Security & Role Architecture

| Database Role | Allowed Tables | Privileges | Description |
|---|---|---|---|
| `bizcrew_app` | Operational tables | `SELECT, INSERT, UPDATE, DELETE` (Deny `UPDATE/DELETE` on audit) | Runtime application connection pool. |
| `bizcrew_migrator` | All tables & schemas | `ALL PRIVILEGES` | Used strictly during deployment for migrations. |
| `bizcrew_auditor` | `audit_events`, `verification_results` | `SELECT` | Read-only compliance auditor role. |

- **Secrets:** Database credentials injected solely via environment variables (`DATABASE_URL`).
- **Network Security:** Mandatory SSL/TLS (`sslmode=verify-full` in production).

---

## 16. Retention & Archival Proposal

1. **`business_memory`, `businesses`, `users`:** Permanent retention.
2. **`audit_events`, `verification_results`, `approvals`:** Permanent retention for compliance.
3. **`workflows`, `workflow_tasks`, `workflow_outputs`:** Retained for 1 year active, then archived to cold storage.
4. **`idempotency_keys`:** Retained for 90 days, purged via scheduled maintenance task.
5. **`workflow_checkpoints`:** Retained for 30 days post workflow completion.

---

## 17. Migration & Seed Strategy

- **Tooling:** Versioned SQL migrations (e.g. Flyway, Goose, or Alembic executing pure SQL scripts).
- **Naming Convention:** `V{YYYYMMDDHHMMSS}__{description}.sql`.
- **Rollback Philosophy:** All forward migrations must be tested with backward scripts. Destructive column drops require a 2-stage deprecation cycle.
- **Reference Seed Data:** Seed migrations populate:
  - Canonical 5 agents (`agent_registry`).
  - Canonical 25 capabilities with JSON schemas and action classes (`capability_registry`).
  - Approved tools (`tool_registry`).
  - Default mappings (`agent_capabilities`, `capability_tools`).
- *Transactional customer data is never seeded.*
