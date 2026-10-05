# 26 - Phase 3 Implementation Report: Dynamic Goal-to-Workflow Decision Pipeline

## 1. Executive Summary

Phase 3 of the BizCrew AI multi-agent workforce platform has been implemented and hardened. Phase 3 establishes the authoritative decision pipeline that transforms natural-language business goals from non-technical users into dynamically selected, permission-verified, and validated multi-agent workflows without requiring manual selection of capabilities, agents, tools, or tasks.

All 25 initial canonical capabilities and the 6 predefined agents remain strictly fixed. Reasoning responsibilities (GLM-5.3-Flash) and deterministic control responsibilities (Python Orchestrator) are strictly separated.

---

## 2. Decision Pipeline Architecture

```text
User Natural-Language Business Goal
                ↓
    Goal Understanding & Capability Selection
    (GLM-5.3-Flash reasoning via CapabilitySelector)
                ↓ [Needs Clarification? → Halts safely with NEEDS_CLARIFICATION]
                ↓ [Schema/Forbidden Field Error? → Rejects with FAILED]
    Dynamic Agent Selection
    (Deterministic Registry resolution: Capability → Predefined Agent)
                ↓
    Dynamic Tool Selection & Permission Enforcement
    (Deterministic check of active tools & tenant data scopes)
                ↓ [Lacks Permission? → Blocks safely with BLOCKED]
                ↓ [No Active Tool? → Fails safely with FAILED]
    Dynamic Task DAG Generation (Plan Constraint)
    (GLM DAG Planner constrained strictly to selected capabilities allow-list)
                ↓
    Plan Validation (PlanValidator)
    (28 deterministic structural, topological, cycle-freedom, and V027 allow-list checks)
                ↓
    Execution Runtime (WorkflowEngine)
    (Idempotency, Checkpointing, Approval Gates, Independent Verification, Audit Logging)
```

---

## 3. Core Components Implemented & Hardened

### A. Capability Selection Contract & Schema
- **Path:** `schemas/plans/capability_selection_contract.schema.json`
- **Specification:** Minimal, untrusted JSON structure enforcing:
  - `goal`: String (1-1000 characters)
  - `capabilities`: Array of strings strictly matching the 25 canonical taxonomy
  - `uniqueItems: true`: Eliminates duplicate capabilities
  - `needs_clarification`: Boolean
  - `clarification_question`: Nullable string
  - `additionalProperties: false`: Immediately rejects execution metadata, agent/tool identifiers, tenant context, or security flags (`V015`).

### B. Capability Selection Service
- **Path:** `backend/app/planner/capability_selector.py`
- **Class:** `CapabilitySelector`
- **Behavior:**
  - Formulates system instructions with the 25 canonical capabilities.
  - Calls GLM-5.3-Flash at temperature 0.0 with JSON response format.
  - Computes SHA-256 prompt hash and response hash for tamper-evident audit logging.
  - Validates untrusted payload against Draft-07 schema and forbidden fields.
  - Returns `CapabilitySelectionResult` with clear separation between successful selection and clarification requests.

### C. Deterministic Dynamic Agent Selection
- **Path:** `backend/app/registries/registry_engine.py`
- **Method:** `RegistryEngine.resolve_agents_for_capabilities(capability_ids: List[str]) -> List[str]`
- **Properties:**
  - Lookups map strictly through `_capability_to_agent`.
  - Verifies that all owning agents belong to the 6 predefined agents.
  - Preserves deterministic order of appearance without duplicate activations.
  - Zero LLM control over agent assignment.

### D. Dynamic Tool Resolution & Active Status Filtering
- **Path:** `backend/app/registries/registry_engine.py`
- **Methods:**
  - `is_tool_active(tool_id: str) -> bool`
  - `set_tool_active(tool_id: str, is_active: bool)`
  - `resolve_active_tools_for_capability(capability_id: str) -> List[str]`
  - `resolve_tools_for_capabilities(capability_ids: List[str]) -> Dict[str, str]`
- **Behavior:** Ensures tools are registered and active. If an outage occurs or no active tool exists, raises `NoActiveToolError` and fails safely without executing unauthorized actions.

### E. Tenant Permission Gate
- **Path:** `backend/app/core/tenant.py` & `backend/app/orchestration/orchestrator.py`
- **Methods:** `TenantContext.get_permissions()`, `TenantContext.has_permission(scope)`, `TenantContext.check_data_scopes(scopes)`
- **Rule:** Before task planning or tool execution, the Orchestrator checks tenant permissions against capability data scopes. If unauthorized, the workflow is safely halted with status `BLOCKED` and audit event `PERMISSION_DENIED`.

### F. Plan Constraint Enforcement (V027)
- **Path:** `backend/app/validator/plan_validator.py`
- **Rule V027:** Validates that every task in the generated DAG plan strictly belongs to the selected capability allow-list. Any attempt by the LLM planner to inject unauthorized capabilities is rejected deterministically.

### G. Research Evaluation Metrics Calculator
- **Path:** `backend/app/orchestration/metrics.py`
- **Class:** `Phase3MetricsCalculator`
- **Metrics Tracked:**
  1. **Agent-selection Precision:** $|Selected \cap GroundTruth| / |Selected|$
  2. **Agent-selection Recall:** $|Selected \cap GroundTruth| / |GroundTruth|$
  3. **Agent-selection F1:** $2 \cdot \frac{Precision \cdot Recall}{Precision + Recall}$
  4. **Unnecessary Agent Activation Rate:** $|Selected \setminus GroundTruth| / |UnneededAgents|$
  5. **Clarification Rate:** $ClarificationCount / TotalGoals$

---

## 4. Verification & Testing Matrix

All 84 tests across the entire BizCrew AI repository passed (100% pass rate):

| Requirement | Test Description | Status |
|---|---|---|
| **A. Single-Agent Goal** | "How much did I sell last month?" → `analyze_sales` → Finance Agent | **PASS** |
| **B. Multi-Agent Goal** | Unpaid bills reminder → 4 capabilities → Finance + Communication Agents → Approval Gate → Verified Dispatch | **PASS** |
| **C. Inventory Goal** | "Find low-stock products." → `detect_low_stock` → Inventory Agent | **PASS** |
| **D. Marketing Goal** | Offer & ad copy generation → `create_offer`, `generate_ad_copy` → Marketing Agent only | **PASS** |
| **E. Unnecessary Agent Prevention** | Finance-only goal activates 0 unwanted worker agents (Unnecessary rate: 0.0) | **PASS** |
| **F. Unknown Capability** | Unregistered capability rejected by schema and RegistryEngine | **PASS** |
| **G. Malicious Output Injection** | Injected reserved fields (`agent`, `tool`, `business_id`, etc.) rejected | **PASS** |
| **H. Capability Mismatch** | Planner injecting unselected capability caught by V027 rule and rejected | **PASS** |
| **I. Permission Failure** | Tenant lacking required data scope blocked safely with `PERMISSION_DENIED` event | **PASS** |
| **J. Active Tool Failure** | Capability with deactivated tool fails safely with `TOOL_UNAVAILABLE` event | **PASS** |
| **K. Tenant Isolation Attack** | Injected foreign `business_id` rejected; cross-tenant leakage prevented | **PASS** |
| **L. Duplicate Capability** | Duplicate capabilities rejected by schema uniqueness constraint | **PASS** |
| **Clarification Handling** | Ambiguous/unsupported goal triggers `NEEDS_CLARIFICATION` safely | **PASS** |
| **Audit Completeness** | Tamper-evident prompt hashes, response hashes, and event types recorded | **PASS** |
| **Evaluation Metrics** | Precision, Recall, F1, Unnecessary Activation, and Clarification Rate verified | **PASS** |
| **Regressions (Phase 1 & 2)** | Slices A & B, DB tenancy, approval nonces, recovery, and verification | **PASS** |

---

## 5. Non-Negotiable Rules Adherence Verification

- **25 Capabilities:** Maintained without addition, removal, renaming, or modification.
- **6 Agents:** Orchestrator, Finance, Inventory, Customer, Marketing, Communication intact.
- **Zero LLM bypass:** LLM output is strictly untrusted. Agent selection, tool selection, permissions, tenant isolation, and approval binding remain in deterministic Python code.
- **Git Hygiene:** Developed cleanly on branch `phase-3`. No secrets, keys, or credentials committed.
