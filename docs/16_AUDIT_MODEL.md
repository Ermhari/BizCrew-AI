# 16 - Audit Model

## 1. Immutability & Compliance Principles
- **Append-Only:** Audit records are strictly append-only; update and delete operations are disallowed.
- **Traceability:** Every user prompt, LLM response, orchestrator state transition, approval sign-off, tool execution, and verification check must be logged.
- **Privacy & PII Masking:** Personally Identifiable Information (phone numbers, email addresses, personal customer names) must be automatically redacted or masked before being committed to audit logs.

## 2. Mandatory Event Schema
Every audit record must include at minimum:
```json
{
  "audit_id": "aud_01H...",
  "business_id": "biz_12345",
  "workflow_id": "wf_67890",
  "step": 3,
  "event_type": "TASK_APPROVAL_GRANTED",
  "actor": "user_operator_id | system_orchestrator | glm_5_3_flash",
  "payload_json": {},
  "timestamp": "2026-10-01T18:15:30.123Z"
}
```

## 3. Extended Metadata Recorded
In addition to minimum fields, the audit trail captures:
- **Reasoning Provenance:** Model version (`glm-5.3-flash`), prompt version, prompt SHA-256 hash, raw LLM completion SHA-256 hash.
- **Registry Version:** Hash/version of the 25-capability taxonomy and agent mappings.
- **Security & Approvals:** Nonces, approval token hashes, user IDs of approvers, audience/recipient list hashes.
- **Execution & Recovery:** Tool invocation parameters, execution latency, retry attempts, failure stack traces, re-planning events.
- **Outcome Verification:** Ground-truth queries, verification status (`VERIFIED_SUCCESS`, etc.), reconciliation reports.

## 4. Audit Storage & Retention
[WAITING FOR APPROVED SPECIFICATION]
