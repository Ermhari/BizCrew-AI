# Schemas Directory

This directory houses the formal, machine-readable JSON Schemas and data models for BizCrew AI:

- `capabilities/`: JSON schemas for each of the 25 fixed capabilities (mapped to `capability_registry.input_schema` and `capability_registry.output_schema`).
- `plans/`: JSON schemas for the minimal LLM plan contract and validated orchestrator task definitions (persisted in `workflows.structured_goal` and `workflow_tasks.input_parameters`).
- `approvals/`: JSON schemas for approval payloads, tokens, and cryptographic signatures (persisted in `approvals` and `approval_bindings`).
- `audit/`: JSON schemas for append-only audit events (persisted in `audit_events.payload_json`).
- `memory/`: JSON schemas for Business Memory rules (`business_memory.value_json`) and Workflow Memory checkpoints (`workflow_checkpoints.snapshot_state`).

## Relational Persistence Mapping
JSON schemas defined here serve as the validation authority before payloads are committed into the PostgreSQL database. Specifically:
1. LLM plan outputs must validate against `plans/llm_plan_contract.schema.json` before rows are created in `workflow_tasks`.
2. Task parameters must validate against `capabilities/{capability_id}.json` before insertion into `workflow_tasks.input_parameters`.
3. Task completion outputs must validate against output schemas before committing to `workflow_outputs.output_data`.
4. Checkpoints must validate before insertion into `workflow_checkpoints.snapshot_state`.

## Status
- `capabilities/`: **COMPLETE** — All 25 canonical capability JSON schemas are formalized.
- `plans/`: **COMPLETE** — LLM plan contract schema (`llm_plan_contract.schema.json`) and 28 deterministic validator rules (`plan_validator.md`) formalized.
- `approvals/`: **COMPLETE** — Cryptographic approval binding schema (`approval_binding.schema.json`) formalized.
- `audit/`, `memory/`: Formal JSON schema specifications to be added in subsequent phases.
