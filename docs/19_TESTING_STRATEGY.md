# 19 - Testing Strategy

## 1. Testing Mandate
Per engineering operating rules: **Every implementation must include tests.** No component will be merged or deployed without comprehensive test coverage.

## 2. Test Hierarchy

### Unit Testing
- **Plan Validation Suite:** Test all 28 validator rules (V001–V028) individually against malformed inputs (cycles, missing inputs, unknown capabilities, self-dependencies, forbidden fields).
- **Approval Gate Tests:** Test token generation, nonce single-use, hash verification, tampering detection (content mutation, audience changes), and expiry.
- **Reference Resolver Tests:** Validate grammar parsing (`$t1.customer_list`), missing reference detection, and topological sorting order.
- **Idempotency & Hashing Tests:** Test stable idempotency key generation (`workflow_id + task_id + recipient_id`).

### Integration Testing
- **Multi-Tenant Isolation Tests:** Assert that tenant A cannot read, query, or mutate tenant B records under any circumstances.
- **Repository Tests:** Parameterized PostgreSQL query tests verifying strict `business_id` scoping.
- **Simulator & Failure Injection Tests:** Test WhatsApp and Meta simulator adapters under simulated 429 rate limits, network timeouts, and provider errors to verify retry behavior.
- **Sandbox SMTP Tests:** Verify email dispatch to Mailpit and subsequent independent outbox verification.

### End-to-End (E2E) & Recovery Testing
- **Full Workflow Execution:** Goal submission → DAG validation → approval pause → approval grant → task completion → independent verification.
- **Crash & Resume Testing:** Kill the engine process immediately after intent recording; restart engine and assert that state resumes seamlessly without duplicate dispatches.
- **Re-Planning Verification:** Inject a task failure; verify that at most 1 re-plan is requested from the LLM, completed tasks are not re-executed, and new consequential actions trigger new approvals.

## 3. Test Runner & Framework Specifications
[WAITING FOR APPROVED SPECIFICATION]
