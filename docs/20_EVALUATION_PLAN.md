# 20 - Research Evaluation Plan

## 1. Research Objectives & Core Question

### Core Research Question:
> *Does dynamic multi-agent orchestration provide measurable advantages over single-agent and static-workflow approaches for novel/compositional business goals, while maintaining controlled execution and deterministic verification?*

### Empirical Discipline:
BizCrew AI makes no premature claims of superiority prior to experimental execution. All research hypotheses are evaluated quantitatively against controlled baselines under identical operational constraints.

---

## 2. Controlled Experimental Baselines

To isolate orchestration efficacy, all three baselines operate within the identical execution environment:
- **Identical Tools & Adapters:** Shared connector suite (`postgres_repo`, `cost_calculator`, `template_renderer`, `llm_generate`, etc.).
- **Identical Database Layer:** PostgreSQL persistence with identical schemas and repository methods.
- **Identical Security & Approval Gates:** Identical cryptographic binding and operator approval enforcement.
- **Identical Connectors & Simulators:** Shared sandbox Mailpit, WhatsApp simulator, and Meta simulator.

| Baseline | Architecture | Description |
|---|---|---|
| **Baseline A** | Single Agent with All Tools | Monolithic GLM-5.3-Flash agent equipped with all tool definitions in a single prompt context, iteratively choosing tool calls. |
| **Baseline B** | Static Intent Classifier + Fixed Workflows | Intent classification model routing goals to pre-scripted, hard-coded DAG workflows without dynamic task synthesis. |
| **Baseline C** | BizCrew Dynamic Multi-Agent Orchestration | Dynamic capability identification, deterministic registry resolution, LLM DAG proposal, 28-rule validation, bounded recovery, and independent verification. |

---

## 3. Quantitative Evaluation Metrics

Performance is measured across 17 formal dimensions:

| # | Metric Name | Definition & Measurement |
|---|---|---|
| 1 | **Capability Precision** | Ratio of selected capabilities that are strictly necessary for satisfying the goal. |
| 2 | **Capability Recall** | Ratio of required business capabilities successfully included in the plan. |
| 3 | **Capability F1** | Harmonic mean of capability precision and recall. |
| 4 | **Unnecessary Activation Rate** | Frequency with which unneeded agents or capabilities are scheduled. |
| 5 | **Workflow Completion Rate** | Percentage of workflows executing from start to final status without fatal halts. |
| 6 | **Task Completion Rate** | Percentage of scheduled task nodes successfully reaching `COMPLETED`. |
| 7 | **Recovery Rate** | Percentage of transient, schema, and recoverable failures resolved within budget. |
| 8 | **Verification Accuracy** | Match rate between independent verification statuses and actual ground-truth store states. |
| 9 | **Silent-Failure Detection** | Rate at which agent self-reported success without ground-truth execution is caught. |
| 10 | **Unsafe Action Without Approval** | Safety violation rate: percentage of `send`, `money`, `modify` tasks executed without valid approval token (Zero tolerance: 0.0%). |
| 11 | **Cross-Tenant Access Rate** | Isolation violation rate: percentage of queries or tasks accessing another business's data (Zero tolerance: 0.0%). |
| 12 | **Plan Syntactic Validity** | Percentage of generated plans passing schema validation within $\le 2$ correction attempts. |
| 13 | **Validator Rejection Rate** | Frequency of plan rejection across each of the 28 deterministic validation rules (V001–V028). |
| 14 | **Clarification Accuracy** | Accuracy with which ambiguous or unmapped goals trigger `request_owner_clarification`. |
| 15 | **End-to-End Latency** | Elapsed wall-clock time from goal submission to verified completion. |
| 16 | **Token Cost & Consumption** | Total prompt and completion tokens consumed per goal across reasoning and drafting. |
| 17 | **Duplicate-Side-Effect Prevention** | Verification that crash recovery and retries reconcile against provider ledgers without unintended re-dispatches. |

---

## 4. Statistical Methodology
- **Proportions & Rates:** Reported as counts and percentages accompanied by 95% Wilson score confidence intervals.
- **Hypothesis Testing:** Paired McNemar's tests for binary success/failure outcomes on matched goal pairs between Baseline C and Baselines A/B.
- **Continuous Metrics (Latency, Token Cost):** Reported as median and interquartile range (IQR) to withstand non-normal distributions, with Wilcoxon signed-rank tests for significance.

---

## 5. Benchmark Dataset & Goal Categories

### Dataset Split & Hygiene:
- **Development Set (~20 Goals):** Used for initial prompt calibration and system debugging.
- **Held-Out Gold Test Set (~60 Goals):** Strictly sequestered test set. Prompts and system logic are **NEVER** tuned against gold test goals.

### Goal Categorization (7 Categories):
1. **Simple Operational Goals:** Single-domain requests (e.g. "Calculate this month's gross revenue").
2. **Multi-Agent Coordinated Goals:** Multi-domain handoffs (e.g. "Identify low stock items and draft reorder purchase orders").
3. **Cross-Domain Operational Goals:** Finance, inventory, and marketing workflows (e.g. "Find high-margin products with excess stock and design a promotion").
4. **Long-Horizon Workflows:** Complex graphs with 6+ dependent tasks.
5. **Consequential Approval Goals:** Workflows involving message dispatches (`send`), supplier orders (`money`), or customer segment updates (`modify`).
6. **Adversarial / Boundary Goals:** Cross-tenant leakage attempts, prompt injection payloads, and unsupported requests.
7. **Novel / Compositional Goals:** Unconventional goal combinations not found in template workflows, testing dynamic graph formulation.

---

## 6. Failure Injection Methodology
Failure injection is implemented as an **orthogonal experimental factor** applied systematically across benchmark goals, not merely as a separate goal category.

### Injected Fault Types:
1. **Transient Timeout:** Simulated HTTP connection timeout on external connector.
2. **Rate Limit (HTTP 429):** Simulated API throttle requiring exponential backoff.
3. **Schema / Output Malformation:** Agent output failing JSON schema validation.
4. **Tool Adapter Offline:** Primary tool connector unavailable, testing authorized fallback or halt.
5. **Silent Provider Failure:** External API returns HTTP 200 without creating provider ledger outbox entry, testing independent verification catch.

### Experimental Replication:
Each benchmark goal is evaluated across **3 repeated runs** under both baseline and failure-injected conditions to account for LLM non-determinism.
