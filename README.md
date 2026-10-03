# BizCrew AI

**BizCrew AI: A Goal-Driven Autonomous Multi-Agent Workforce for Small Business Operations**

BizCrew AI is a multi-agent orchestration framework engineered to reliably transform high-level, natural-language business goals from non-technical small business operators into validated, permission-aware, and dependency-aware executable workflows.

---

## Core Research Problem & Contribution

- **Problem:** How can a multi-agent AI system reliably transform high-level business goals from non-technical users into dynamically selected, coordinated, executable, recoverable, and verifiable workflows?
- **Contribution:** A reliable goal-driven dynamic multi-agent orchestration framework that transforms high-level natural-language business goals into validated, permission-aware and dependency-aware workflows, with deterministic approval enforcement, bounded failure recovery, and outcome verification.

---

## System Architecture Overview

BizCrew AI decouples **probabilistic reasoning** from **deterministic control**:

1. **Reasoning Layer (GLM-5.3-Flash):** Interprets user intent, identifies required capabilities, proposes directed acyclic graph (DAG) plans, and suggests bounded re-plans when authorized.
2. **Deterministic Control Layer (The Orchestrator):** Manages capability-to-agent mapping, tool selection, plan validation, tenant isolation, human-in-the-loop approvals, concurrency, checkpointing, idempotency, failure recovery limits, independent verification, and append-only auditing.

```text
Natural-Language Goal
       │
       ▼
Goal Understanding (LLM)
       │
       ▼
Capability Identification (LLM)
       │
       ▼
Dynamic Agent Selection (Code / Registry)
       │
       ▼
Permission-Filtered Tool/Data Selection (Code)
       │
       ▼
DAG Workflow Planning (LLM)
       │
       ▼
Workflow Validation (Code: Schema, Cycles, Ref Check, Permissions)
       │
       ▼
Controlled Execution & Checkpointing (Code Orchestrator)
       │
       ▼
Failure Recovery / Bounded Re-planning (Code + LLM)
       │
       ▼
Independent Outcome Verification (Code: Reread DB / Ledger)
       │
       ▼
Final Report & Audit Record
```

---

## Key Modules & Directories

- `docs/`: Comprehensive engineering specifications, architecture decisions, registries, models, and evaluation plans.
- `schemas/`: Machine-readable schemas (capabilities, plans, tasks, validation rules, memory models).
- `architecture/`: Architecture diagrams, data flow representations, and design blueprints.
- `AGENTS.md`: Mandatory operational and behavioral guidelines for human engineers and AI coding assistants.

---

## Operating Guidelines & Status

This repository is currently in the **Specification and Foundation Phase**. Application code, agent implementations, and database schemas are introduced strictly according to approved specifications.

For detailed rules and constraints, refer to [AGENTS.md](file:///c:/BizCrew%20AI/AGENTS.md) and [docs/](file:///c:/BizCrew%20AI/docs/).
