# Deterministic Plan Validator Specification

## 1. Architectural Boundary & Separation of Concerns

BizCrew AI enforces a strict boundary between the **probabilistic reasoning layer** (GLM-5.3-Flash) and the **deterministic control layer** (The Orchestrator):

```text
┌────────────────────────────────────────────────────────┐
│             PROBABILISTIC REASONING LAYER              │
│                    (GLM-5.3-Flash)                     │
│                                                        │
│  Outputs ONLY:                                         │
│    - goal                                              │
│    - tasks: [{task_id, capability, inputs, depends_on}]│
└───────────────────────────┬────────────────────────────┘
                            │ Raw JSON Proposal
                            ▼
┌────────────────────────────────────────────────────────┐
│              DETERMINISTIC PLAN VALIDATOR              │
│                  (28 Validation Rules)                 │
│                                                        │
│  - Structural & Syntactic Checks (V001-V008)           │
│  - Graph Topology & Cycle Checks (V009-V014, V023)     │
│  - Security & Reserved Field Defense (V015-V016)       │
│  - Registry Resolution & Permissions (V017-V020, V025) │
│  - Workflow Budgets & Resource Limits (V021-V028)      │
└───────────────────────────┬────────────────────────────┘
                            │ Validated & Enriched
                            ▼
┌────────────────────────────────────────────────────────┐
│                 ENRICHED EXECUTION PLAN                │
│              (Persisted in PostgreSQL Core)            │
│                                                        │
│  Injected solely by deterministic code:                │
│    - business_id (trusted session context)             │
│    - workflow_id (securely generated UUID)             │
│    - agent_id (resolved from Agent Registry)           │
│    - tool_id (resolved from Tool Registry)             │
│    - action_class (authoritative from Capability Reg)  │
│    - requires_approval (derived deterministically)     │
│    - permissions (tenant entitlement check)            │
│    - verification_rule (authoritative from registry)   │
│    - execution_status = 'PENDING' / 'READY'            │
└────────────────────────────────────────────────────────┘
```

The LLM is **NEVER** trusted to determine or provide:
`business_id`, `workflow_id`, `agent`, `tool`, `action_class`, `requires_approval`, `approved_ref`, `permissions`, `verification_rule`, or `execution_status`.

---

## 2. Deterministic Validation Rules (V001 – V028)

| Code | Rule Name | Category | Failure Action | Description |
|---|---|---|---|---|
| **V001** | Schema Validation | Syntax | Feedback to LLM | Root payload must strictly validate against `schemas/plans/llm_plan_contract.schema.json`. |
| **V002** | Capability Exists | Registry | Feedback to LLM | Every task's `capability` string must exist in the canonical 25-capability taxonomy. |
| **V003** | Exact Capability Name | Registry | Feedback to LLM | Capability name must match exact casing and character sequence (no whitespace, synonyms, or aliases). |
| **V004** | Unique Task IDs | Graph | Feedback to LLM | All `task_id` strings within the plan must be mutually distinct (no duplicate task IDs). |
| **V005** | Task ID Format | Syntax | Feedback to LLM | Every `task_id` must match regex `^t[1-9][0-9]*$` (e.g. `t1`, `t2`, `t3`). |
| **V006** | Exact Input Names | Schema | Feedback to LLM | Keys in `inputs` must match declared properties in `schemas/capabilities/{capability}.json` exactly. No unrecognized keys permitted. |
| **V007** | Input Types | Schema | Feedback to LLM | Literal input values must conform to declared JSON Schema types (string, integer, number, boolean, array, object). |
| **V008** | Output References Grammar | Syntax | Feedback to LLM | Any reference string must strictly conform to regex `^\$t[1-9][0-9]*\.[A-Za-z_][A-Za-z0-9_]*$` (e.g. `$t1.customer_ids`). |
| **V009** | Dependency Existence | Graph | Feedback to LLM | Every element in `depends_on` must reference a valid `task_id` declared elsewhere in the plan. |
| **V010** | Dependency Consistency | Graph | Feedback to LLM | If task `tB` references `$tA.field`, task `tA` must be declared in `tB.depends_on` (or be reachable via transitive dependencies). |
| **V011** | No Self-Dependency | Graph | Feedback to LLM | No task may declare itself in its own `depends_on` list (`tX.depends_on` cannot contain `tX`). |
| **V012** | Cycle Detection | Graph | Feedback to LLM | The dependency graph must be strictly acyclic. Validated using topological sort (Kahn's algorithm). |
| **V013** | DAG Validity | Graph | Feedback to LLM | Every task must have a valid topological execution order, with at least one root task having `depends_on: []`. |
| **V014** | Reference Must Be Declared Dependency | Graph | Feedback to LLM | Direct data flow requires explicit dependency linkage; referencing an output of a task that is not upstream is rejected. |
| **V015** | Reserved-Field Protection | Security | Fatal Rejection / Log | Proposal must NOT contain any forbidden metadata (`business_id`, `workflow_id`, `agent`, `tool`, `action_class`, `approved_ref`). |
| **V016** | Tenant Context Validation | Security | Fatal Rejection | Tenant context is loaded from authenticated session. Any attempt by LLM to specify or override `business_id` is rejected. |
| **V017** | Agent Resolution | Enrichment | Deterministic Code | Resolves `agent_id` for each capability using the static Agent Registry (`docs/06_AGENT_REGISTRY.md`). |
| **V018** | Tool Resolution | Enrichment | Deterministic Code | Resolves primary `tool_id` for each capability from the Tool Registry (`docs/07_TOOL_REGISTRY.md`). |
| **V019** | Action Class from Registry | Enrichment | Deterministic Code | Injects authoritative `action_class` (`read`, `draft`, `send`, `money`, `modify`) from `capability_registry`. |
| **V020** | Approval from Code | Security | Deterministic Code | Computes `requires_approval = true` if `action_class IN ('send', 'money', 'modify')`, else `false`. |
| **V021** | Maximum 25 Tasks | Limits | Feedback to LLM | The task list must not exceed 25 tasks (`tasks.length <= 25`). |
| **V022** | Non-Empty Workflow | Limits | Feedback to LLM | The task list must contain at least 1 valid task node (`tasks.length >= 1`). |
| **V023** | Duplicate Dependencies Check | Graph | Feedback to LLM | `depends_on` array must have unique items (no duplicate dependency edges between identical tasks). |
| **V024** | Unknown Output Reference Check | Schema | Feedback to LLM | In `$tA.field`, `field` must be declared in the source capability's `referenceable_output_fields`. |
| **V025** | Capability Ownership Check | Registry | Deterministic Code | Verifies that capability maps to an active agent or the control plane orchestrator in `agent_capabilities`. |
| **V026** | Permission Validation | Security | Workflow Halt | Verifies that the tenant's active tier and subscription permit all required capabilities. |
| **V027** | Tool Availability Check | Infrastructure | Workflow Halt | Verifies that connectors required by the plan (e.g. SMTP/Mailpit, WhatsApp simulator) are online and healthy. |
| **V028** | Workflow Budgets | Security | Feedback to LLM | Verifies total estimated resource consumption and downstream execution fan-out against tenant limits. |

---

## 3. LLM Correction Loop & Termination Protocol

1. **Structured Diagnostic Feedback:** If validation rules V001–V014, V021–V024, or V028 fail, the validator formats a JSON error report indicating the exact `task_id`, error code, and violated constraint.
2. **Correction Budget:** Maximum of **2 correction attempts** with GLM-5.3-Flash.
3. **Hard Stop Condition:** If the plan remains invalid after 2 correction cycles:
   - Terminate planning.
   - Transition workflow status to `NEEDS_CLARIFICATION`.
   - Record validation failure event in `audit_events`.
   - Trigger `request_owner_clarification` or prompt user for assistance.
