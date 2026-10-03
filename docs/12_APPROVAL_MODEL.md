# 12 - Approval Model

## 1. Deterministic Approval Policy
Approvals are governed strictly by deterministic code rules mapped to action classes:

| Action Class | Policy | Execution Mechanism |
|---|---|---|
| `read` | **Automatic** | Dispatched immediately without blocking. |
| `draft` | **Automatic** | Dispatched immediately to create draft records. |
| `send` | **Approval Required** | Paused; requires human sign-off before external dispatch. |
| `money` | **Approval Required** | Paused; requires human sign-off before financial commitment. |
| `modify` | **Approval Required** | Paused; requires human sign-off before updating primary records. |
| `unknown` | **Deny by Default** | Disallowed; immediately rejected. |

> **Critical Rule:** The LLM cannot approve actions, cannot override action classes, and cannot bypass the approval gate.

## 2. Cryptographic Approval Binding
When an approval request is generated for an operator, the approval token binds the following immutable metadata:
1. `business_id` (Tenant context)
2. `workflow_id` (Active execution graph)
3. `task_id` (Target task)
4. `capability` (Requested capability)
5. `recipient_list_hash` (SHA-256 hash of audience / recipients where applicable)
6. `channel` (e.g. SMTP, WhatsApp, Meta)
7. `content_hash` (SHA-256 hash of the exact message, payload, or parameters)
8. `expiry` (Timestamp after which the token is invalid)
9. `nonce` (Single-use cryptographically random nonce to prevent replay attacks)

## 3. Invalidation Rules
An approval becomes immediately **INVALID** if:
- The content payload changes (mismatched `content_hash`).
- The target recipient list changes (mismatched `recipient_list_hash`).
- The channel or tool changes.
- The approval token has expired.
- The nonce has already been consumed.
- The workflow has been re-planned or superseded.

## 4. Execution Injection (`approved_ref`)
- The field `approved_ref` is **never** accepted from the LLM or client request.
- The Approval Gate injects `approved_ref` directly into the task execution context only after cryptographic verification of the operator's sign-off.
- The tool executor verifies the presence and validity of `approved_ref` before executing any side-effecting code.
