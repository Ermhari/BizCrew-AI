# 13 - Failure Recovery Model

## 1. Principles of Bounded Failure Recovery
BizCrew AI implements deterministic, strictly bounded failure handling to prevent runaway execution loops, excessive API spend, and cascading workflow failures.

## 2. Recovery Strategies by Failure Category

| Failure Type | Trigger Condition | Max Attempts | Strategy / Action |
|---|---|---|---|
| **Transient Network / Rate Limit** | HTTP 429, 503, connection timeouts | **3 retries** | Exponential backoff with jitter (`base_delay * 2^attempt`). |
| **Schema / Output Error** | Agent output fails output JSON schema validation | **2 retries** | Task-level retry providing specific schema validation error feedback. |
| **Tool Unavailable** | Underlying tool adapter or integration offline | **Fallback or Halt** | Switch to authorized alternative tool *only* if it shares the identical permitted action class and scopes; otherwise fail task. |
| **Plan Execution Failure** | Non-recoverable task failure requiring graph adaptation | **1 re-plan** | Re-invoke GLM-5.3-Flash with workflow failure state to generate alternative downstream sub-graph. |

## 3. Re-Planning Constraints
- **Maximum Count:** Exactly **1 re-plan** per workflow execution.
- **Completed Task Preservation:** Successfully completed tasks and verified side effects must **never** be repeated unnecessarily. Upstream completed outputs are frozen.
- **New Consequential Actions:** Any new action classified as `send`, `money`, or `modify` introduced by a re-plan strictly requires new operator approval.
- **Terminal Failure:** If a workflow fails after exhausting retries or its single permitted re-plan:
  - Transition workflow to `FAILED_UNRECOVERABLE`.
  - Record audit log with comprehensive failure trace.
  - STOP execution and alert the operator.
