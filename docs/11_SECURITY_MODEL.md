# 11 - Security Model

## 1. Core Security Principles
- **Least Privilege:** Agents and workflows only have access to capabilities and data scopes explicitly authorized for the authenticated tenant.
- **Tenant Isolation:** `business_id` is derived strictly from trusted session context (e.g. verified JWT / session claims) and never from LLM output or client query parameters.
- **Zero Arbitrary Execution:** No arbitrary code execution, no dynamic eval, and zero LLM-generated raw SQL.
- **Prompt Injection Defense:** External inputs, customer replies, and web/file content are treated as untrusted strings.

## 2. Multi-Tenant Data Isolation
- All database queries must be executed via parameterized repository methods enforcing `WHERE business_id = :trusted_business_id`.
- Foreign key references across tenants are strictly forbidden.
- Cross-tenant access attempts immediately trigger security audit alerts and terminate the active workflow.

## 3. Threat Model & Mitigations
| Threat Vector | Mitigation Strategy |
|---|---|
| **Prompt Injection** | LLM outputs structured JSON only; raw customer input is passed as isolated parameter data, never system prompts. |
| **Privilege Escalation** | LLM plan contract excludes security fields (`action_class`, `approved_ref`, `business_id`). |
| **Unauthorized Side Effects** | Deterministic orchestrator blocks execution of `send`, `money`, and `modify` actions until cryptographic approval is verified. |
| **Data Leakage in LLM Prompts** | Prompts use tokenized schema structures and statistical aggregates; raw PII is stripped prior to LLM calls. |
| **SQL Injection** | ORM/parameterized queries with strict input schema validation; zero raw SQL generation allowed. |

## 4. Cryptographic Primitives & Key Management
[WAITING FOR APPROVED SPECIFICATION]
*(Details on token signing algorithms, secret rotation, and key management service integration will be specified here).*
