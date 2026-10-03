# 04 - Architecture Decisions (ADR)

## ADR-01: Separation of LLM Reasoning and Deterministic Control
- **Status:** APPROVED (Non-negotiable)
- **Context:** LLMs are probabilistic, prone to hallucinations, prompt injection, and unpredictable authorization bypasses.
- **Decision:** Use GLM-5.3-Flash solely as a reasoning engine (intent parsing, capability matching, DAG proposal). All authorization, tenant scoping, schema validation, approval enforcement, idempotency, and verification are implemented in deterministic code.
- **Consequences:** The LLM cannot execute tools directly, approve tasks, or query arbitrary SQL.

## ADR-02: Fixed 25-Capability Model
- **Status:** APPROVED (Non-negotiable)
- **Context:** Uncontrolled capability growth causes non-deterministic agent behavior and untestable combinatorial complexity.
- **Decision:** The capability taxonomy is fixed at 25 atomic capabilities across five action classes (`read`, `draft`, `send`, `money`, `modify`). No inventing, merging, splitting, or renaming is permitted.
- **Consequences:** Any feature requirement must be mapped into this fixed set or flagged as an unsupported capability.

## ADR-03: Strict Minimal Plan Contract
- **Status:** APPROVED (Non-negotiable)
- **Context:** Allowing the LLM to output metadata (e.g. `business_id`, `action_class`, `approved_ref`) introduces privilege escalation and impersonation vectors.
- **Decision:** The LLM plan contract contains only: `goal`, `tasks` (`task_id`, `capability`, `inputs`, `depends_on`). All security and routing metadata is injected in code.
- **Consequences:** Secure execution context is deterministically enforced by the orchestrator.

## ADR-04: Deterministic Cryptographic Approval Binding
- **Status:** APPROVED (Non-negotiable)
- **Context:** Automated agents modifying data or contacting external customers poses business risk.
- **Decision:** Action classes `send`, `money`, and `modify` strictly require human approval. Approval tokens bind `business_id`, `workflow_id`, `task_id`, `capability`, audience hash, channel, single-use nonce, expiry, and `content_hash`.
- **Consequences:** Any modification of draft content or recipients invalidates the approval token.

## ADR-05: Independent Outcome Verification
- **Status:** APPROVED (Non-negotiable)
- **Context:** Agents reporting `success: true` may hallucinate or fail silently on external APIs.
- **Decision:** The system must independently inspect the ground-truth store (e.g. database re-read, simulator ledger) to verify completion.
- **Consequences:** Trust in agent self-reporting is eliminated.

## Additional ADRs
[WAITING FOR APPROVED SPECIFICATION]
