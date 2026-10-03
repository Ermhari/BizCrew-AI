# BizCrew AI — Phase 3 Implementation Report

## Status

Implementation completed on branch `phase-3-dynamic-selection`.

Phase 3 scope is locked to:
1. Select required capabilities from the initial 25-capability BizCrew skill set.
2. Resolve the participating agents dynamically from the capability registry.
3. Create the workflow tasks dynamically from the selected capabilities and goal.
4. Resolve registered tools deterministically; n8n remains an external integration/connector layer, not the reasoning engine.

## Implemented

- Added a strict capability-selection JSON contract.
- Added a capability-selection service that validates untrusted LLM output.
- Added deterministic capability-to-agent resolution.
- Added deterministic active/default tool resolution.
- Added capability-constrained DAG planning so the planner cannot introduce unrelated business capabilities.
- Integrated capability selection into the Orchestrator before execution planning.
- Persisted selected capabilities and selected agents in workflow structured state.
- Recorded capability/agent/tool selection in the audit trail.
- Preserved the existing workflow executor for dynamic task creation, dependencies, approvals, recovery, idempotency and verification.
- Removed an unused duplicate goal model introduced during Phase 3 work.
- Updated AGENTS.md to distinguish the Orchestrator Agent from the deterministic orchestration control layer and to document the six-agent architecture.

## Expected behavior

Example:

User goal:
`Find customers who haven't paid this month and send them reminders.`

Capability selection:
- `list_pending_payments`
- `prepare_message_batch`
- `send_message_batch`
- `check_delivery_status`

Agent selection:
- Finance Agent
- Communication Agent

The detailed tasks are then generated for the selected capabilities and passed through the existing deterministic plan validator before execution.

## Tests added

- single-agent capability selection
- multi-agent capability selection
- dynamic plan uses only the selected capabilities
- deterministic default tool selection
- clarification path
- permission-filter rejection hook
- malicious capability proposal rejection

## Runtime verification

The repository source is accessible and the Phase 3 implementation has been reviewed against the existing code paths. A full `pytest` execution could not be run from this environment because the repository's Python dependency manifest/runtime database environment is not exposed here.

Therefore this report does **not** claim a passing full-suite runtime result.

## Definition-of-done checkpoint

Implementation: COMPLETE
New automated tests: ADDED
Failure/security coverage: ADDED
Runtime evidence: PENDING
Final Phase 3 lock: PENDING runtime test execution
