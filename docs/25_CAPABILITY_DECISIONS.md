# 25 - Capability & Contract Decisions

This document formally records all design decisions regarding capability contracts, input/output schemas, action classes, permissions, and tool mappings for BizCrew AI, classified according to governance status:
- **FIXED:** Binding architectural mandates approved for implementation.
- **PROVISIONAL:** Standardized engineering specifications established in Phase 3.
- **WAITING FOR APPROVAL:** Specific architectural forks or open questions requiring explicit user authorization before execution.

---

## 1. Fixed Decisions (Approved & Binding)

### C-01: Fixed 25-Capability Taxonomy
- **Status:** `FIXED`
- **Decision:** The capability taxonomy is strictly fixed at 25 atomic capabilities. No capabilities may be invented, renamed, merged, or split.
- **Rationale:** Prevents combinatorial explosion and non-deterministic agent behavior while ensuring predictable, reproducible DAG generation.

### C-02: Strict Derivation of Approval Requirement from Action Class
- **Status:** `FIXED`
- **Decision:** Approval requirements are deterministically derived from the capability's action class:
  - `read`: Automatic (`requires_approval = false`)
  - `draft`: Automatic (`requires_approval = false`)
  - `send`: Approval Required (`requires_approval = true`)
  - `money`: Approval Required (`requires_approval = true`)
  - `modify`: Approval Required (`requires_approval = true`)
- **Rationale:** Eliminates LLM discretion in security-critical actions.

### C-03: Separation of LLM Plan Contract and Deterministic Enrichment
- **Status:** `FIXED`
- **Decision:** The LLM produces only `goal` and `tasks` (`task_id`, `capability`, `inputs`, `depends_on`). The orchestrator injects `business_id`, `workflow_id`, `agent_id`, `tool`, `action_class`, `permissions`, `requires_approval`, and `verification_rule`.
- **Rationale:** Deterministically prevents privilege escalation or parameter spoofing by the probabilistic reasoning layer.

### C-04: Two-Tier Execution Model: Control Plane vs Worker Agents
- **Status:** `FIXED` (Corrected in Phase 3 Review)
- **Decision:** Capabilities map deterministically between the Control Plane (`orchestrator`) and the 5 domain worker agents:
  - **Control Plane (`orchestrator`):**
    - `request_owner_clarification` (`read`, `ui_prompt`, automatic)
    - `compile_report` (`draft`, `report_builder`, automatic)
  - **Worker Agents:**
    - `customer_agent`: `detect_inactive_customers`, `segment_customers`, `get_purchase_history`, `update_customer_segment`
    - `finance_agent`: `analyze_sales`, `compute_revenue_trend`, `summarize_expenses`, `list_pending_payments`, `estimate_campaign_cost`, `analyze_profit`
    - `inventory_agent`: `get_stock_level`, `detect_low_stock`, `predict_stockout`, `rank_product_movement`, `prepare_reorder_list`, `place_supplier_order`
    - `marketing_agent`: `create_offer`, `generate_ad_copy`, `measure_campaign_response`
    - `communication_agent`: `prepare_message_batch`, `send_message_batch`, `check_delivery_status`, `publish_social_post`
- **Rationale:** Separates cross-domain synthesis and control-plane user interaction from domain-specific agent execution.

### C-05: PII Shielding in LLM Plan Inputs
- **Status:** `FIXED`
- **Decision:** Capability outputs and inputs referencing customer entities use pseudonymized IDs (`cust_...`) rather than raw names, phone numbers, or email addresses.
- **Rationale:** Protects personal customer data from external LLM exposure and mitigates prompt injection risks.

### C-06: Authoritative Tool Mapping & Separation from Persistence
- **Status:** `FIXED` (Approved in Phase 3 Review)
- **Decision:** PostgreSQL is the persistence layer, not the execution tool for non-database capabilities. Execution tools are authoritatively mapped:
  - Repository Queries: `postgres_repo`
  - Calculations & Models: `cost_calculator`, `moving_average`
  - Content Generation & Templates: `llm_generate`, `template_renderer`, `report_builder`
  - User Interaction: `ui_prompt`
  - External Transmissions: `supplier_api`/`supplier_simulator`, `smtp_mailpit`/`whatsapp_simulator`, `meta_simulator`
- **Rationale:** Eliminates confusion between state persistence and tool execution adapters.

### C-07: External Supplier Order Execution Flow
- **Status:** `FIXED` (Approved in Phase 3 Review)
- **Decision:** `place_supplier_order` executes via `supplier_api` / `supplier_simulator`, records outbound dispatch in `provider_ledger`, and verifies via `supplier_ledger`. PostgreSQL records the resulting purchase order transaction locally after verification.
- **Rationale:** Enforces clean separation of external side effects and closes the crash window.

### C-08: Business-Rule Validation vs Structural Schema Validation
- **Status:** `FIXED` (Approved in Phase 3 Review)
- **Decision:** Schema validation (types, mandatory keys) is structurally enforced for all outputs. In addition, capabilities producing business constraints (such as `create_offer`) undergo deterministic `business_rule_validation` against `business_memory` policy (e.g. verifying discount percentage does not exceed owner cap). The LLM is never permitted to evaluate whether a business rule is satisfied.
- **Rationale:** Enforces hard business constraints deterministically.

### C-11: Idempotency-Aware Recovery and Non-Assumption of Exactly-Once Execution
- **Status:** `FIXED` (Approved in Phase 4 Review)
- **Decision:** BizCrew provides bounded, idempotency-aware and reconciliation-based recovery for external side effects. The system does not assume exactly-once semantics from arbitrary external providers. When provider state is ambiguous, the system avoids blind re-execution and records the outcome as PENDING/UNVERIFIED or UNKNOWN until it can be reconciled.
- **Rationale:** Eliminates unsafe assumptions regarding external third-party API atomicity and establishes clear crash-recovery boundaries.

---

## 2. Provisional Decisions (Engineering Standards)

### C-09: JSON Schema Draft-07 for Machine Validation
- **Status:** `PROVISIONAL`
- **Decision:** All capability input and output contracts are formalized using JSON Schema Draft-07 specification files stored in `schemas/capabilities/{capability_name}.json`.
- **Rationale:** Enables deterministic, sub-millisecond validation in Python/Node before database insertion and task execution.

### C-10: Output Reference Granularity (`$tX.field_name`)
- **Status:** `PROVISIONAL`
- **Decision:** Downstream task inputs reference upstream task outputs via exact top-level keys declared in the capability's `referenceable_output_fields` array.
- **Rationale:** Keeps the reference grammar simple, deterministic, and easily validated by the 28-rule plan validator.

---

## 3. Decisions Waiting for Approval
*(Zero pending decisions awaiting approval. All capability contracts and corrections are consistent and aligned).*
