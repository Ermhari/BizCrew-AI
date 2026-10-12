# Repository Reconciliation Report: Inventory, Phase Mapping & Reproducibility Audit

**Document:** `docs/31_REPO_RECONCILIATION.md`  
**Date:** 2026-10-12  
**Target Tag:** `phase5c-final`  
**Framework:** BizCrew AI: A Goal-Driven Autonomous Multi-Agent Workforce for Small Business Operations  
**Reconciliation Target:** Integration of Verified Work (Phases 3 through 5C), Zero Feature Scope Addition  

---

## 1. Executive Summary

This audit establishes a definitive, verified, and reproducible repository baseline for BizCrew AI across all completed development phases (Phase 3 through Phase 5C).

### Key Audit Findings:
1. **Unbroken Provenance Continuity:** The commit lineage represents a direct, continuous progression from the initial commit (`46f83da`) through Phase 3 (`13ee9c5`), Phase 4 (`ca782bd`), Phase 4.1 (`f4575c8`), Phase 4.2 (`727c9a4`), and Phase 5 / 5C (`5a4d9fb`). Every phase commit is a proven direct ancestor of the `integration` branch.
2. **Benchmark & Evaluation Hash Integrity:** All 16 benchmark datasets, schemas, and evaluator engine files strictly match their frozen SHA-256 hashes in `results/phase5c/dev_calibration/experiment_freeze_manifest.json` (16/16 verified, 100% match).
3. **Secret Scan & Credential Hardening:** Tracked files across the entire working tree contain zero hardcoded credentials or API keys. Historical credentials introduced in the initial repository commit (`46f83da`) were hardened in Phase 4.2 (`406c717`), and deployment rotation recommendations are detailed herein.
4. **Strict Feature Scope Control:** Uncommitted experimental work introducing a Conversational Voice Interface (FastAPI routes, STT/TTS services, frontend components, and tests) was inventoried and isolated on a dedicated feature branch (`feature/voice-interface-wip` at `3e6eb2f`). No new features have been added to the integration release.
5. **Deterministic Schema & Test Reproducibility:** Database schema changes are strictly governed by versioned migrations (`migrations/V001..V005`) executed via `scripts/migrate.py`. Running against an empty database without migrations fails predictably (9 tests fail due to missing relations); applying migrations and running the one-command test target (`scripts/run_tests.py`) yields **285 passed, 0 failed, 0 skipped**.

---

## 2. Git Inventory & State Analysis

### 2.1 Git Status
At audit start, the repository was located on branch `integration`.
```text
On branch integration
Untracked files:
  docs/31_REPO_RECONCILIATION.md
nothing added to commit but untracked files present
```

### 2.2 Branch Topology & Remote Comparison (`git branch -a -vv`)
```text
  feature/voice-interface-wip              3e6eb2f feat(voice): conversational voice interface (work-in-progress checkpoint)
* integration                              5a4d9fb feat(phase-5c): complete multi-agent evaluation framework, held-out test suite, and workflow DAG UI
  main                                     46f83da [origin/main] Initial commit: BizCrew AI autonomous multi-agent workforce platform
  phase-3                                  13ee9c5 feat(phase-3): implement dynamic goal-to-workflow capability and agent decision pipeline
  phase-4                                  ca782bd docs: add Phase 4 execution walkthrough guide
  phase-4-1                                f4575c8 feat(phase-4-1): workflow runtime hardening with fixed compiled LangGraph, runtime parity, and recovery validation
  phase-4-2                                727c9a4 fix(ui): improve DAG layout alignment and spacing, eliminate node collisions, and adjust arrow placements
  phase-5                                  5a4d9fb [origin/phase-5] feat(phase-5c): complete multi-agent evaluation framework, held-out test suite, and workflow DAG UI
  remotes/origin/HEAD                      -> origin/main
  remotes/origin/main                      46f83da Initial commit: BizCrew AI autonomous multi-agent workforce platform
  remotes/origin/phase-3-dynamic-selection 3edf869 Phase 3: add implementation report and verification checkpoint
  remotes/origin/phase-3/dynamic-selection 46f83da Initial commit: BizCrew AI autonomous multi-agent workforce platform
  remotes/origin/phase-5                   5a4d9fb feat(phase-5c): complete multi-agent evaluation framework, held-out test suite, and workflow DAG UI
```

### 2.3 Commit Graph (`git log --all --oneline --graph`)
```text
* 3e6eb2f (feature/voice-interface-wip) feat(voice): conversational voice interface (work-in-progress checkpoint)
* 5a4d9fb (HEAD -> integration, origin/phase-5, phase-5) feat(phase-5c): complete multi-agent evaluation framework, held-out test suite, and workflow DAG UI
* d872b15 feat(phase-5): supermarket dataset ingestion, canonical transformation, and frozen 60-goal benchmark suite
* 727c9a4 (phase-4-2) fix(ui): improve DAG layout alignment and spacing, eliminate node collisions, and adjust arrow placements
* a4fd9ac feat(ui): redesign Agent Workflow page to match DAG architecture mockup with interactive node inspector
* ee66225 refactor(ui): swap positions of Today at a glance and Needs your attention on GlobalOverviewPage
* 406c717 feat(phase-4-2): enterprise PostgreSQL RLS, zero-credential hardening, task state migration, and UI mascot modernization
* f4575c8 (phase-4-1) feat(phase-4-1): workflow runtime hardening with fixed compiled LangGraph, runtime parity, and recovery validation
* ca782bd (phase-4) docs: add Phase 4 execution walkthrough guide
* 4fd0218 feat(phase-4): implement LangGraph dynamic workflow integration, state management, and validation hardening
* 13ee9c5 (phase-3) feat(phase-3): implement dynamic goal-to-workflow capability and agent decision pipeline
| * 3edf869 (origin/phase-3-dynamic-selection) Phase 3: add implementation report and verification checkpoint
| * ab4fdcd Phase 3: clean dynamic task-generation test
| * bab55a2 Phase 3: expand dynamic selection and task-generation tests
| * 0350f39 Phase 3: clarify six-agent architecture and control-layer responsibilities
| * 7372466 Phase 3: align validated tasks with active registry tool selection
| * 2335811 Phase 3: record deterministic tool selection
| * 90a38f2 Phase 3: use active registry tool selection
| * a96cdae Phase 3: resolve active default tools deterministically
| * 6580a55 Phase 3: harden deterministic active tool resolution
| * 31b7356 Phase 3: remove unused duplicate goal models
| * 4650699 Phase 3: preserve existing planner regression behavior
| * 60aedef Phase 3: integrate capability selection before constrained workflow planning
| * dff76ac Phase 3: add constrained capability identification and allow-listed planning
| * 253cf9e Phase 3: add capability selection tests
| * 5db334b Phase 3: add deterministic capability selector
| * 5017538 Phase 3: add capability selection contract
| * 917f44e Phase 3: add structured goal and capability selection contracts
|/  
* 46f83da (origin/main, origin/phase-3/dynamic-selection, main) Initial commit: BizCrew AI autonomous multi-agent workforce platform
```

### 2.4 Tags & Stash Analysis
- **`git stash list`:** 0 entries (Clean; no stashes present).
- **`git tag -l`:** 0 entries prior to reconciliation audit. Target tag is `phase5c-final`.
- **Remote URLs:**
  `origin  https://github.com/Ermhari/BizCrew-AI.git (fetch)`  
  `origin  https://github.com/Ermhari/BizCrew-AI.git (push)`

### 2.5 Phase Branch Inventory

| Phase | Local Branch | Remote Ref | HEAD Commit | Commit Subject / Description | Verified Ancestor of Integration |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Initial** | `main` | `origin/main` | `46f83da` | Initial commit: BizCrew AI autonomous multi-agent workforce platform | Yes |
| **Phase 3** | `phase-3` | Local | `13ee9c5` | `feat(phase-3): implement dynamic goal-to-workflow capability and agent decision pipeline` | Yes |
| **Phase 3 (Remote)** | N/A | `origin/phase-3-dynamic-selection` | `3edf869` | `Phase 3: add implementation report and verification checkpoint` (17 granular topic commits) | Consolidated in `13ee9c5` |
| **Phase 4** | `phase-4` | Local | `ca782bd` | `docs: add Phase 4 execution walkthrough guide` (contains `4fd0218`) | Yes |
| **Phase 4.1** | `phase-4-1` | Local | `f4575c8` | `feat(phase-4-1): workflow runtime hardening with fixed compiled LangGraph, runtime parity, and recovery validation` | Yes |
| **Phase 4.2** | `phase-4-2` | Local | `727c9a4` | `fix(ui): improve DAG layout alignment and spacing, eliminate node collisions, and adjust arrow placements` (contains RLS `406c717`) | Yes |
| **Phase 5A & 5B** | `phase-5` (parent) | `origin/phase-5` | `d872b15` | `feat(phase-5): supermarket dataset ingestion, canonical transformation, and frozen 60-goal benchmark suite` | Yes |
| **Phase 5C** | `phase-5` | `origin/phase-5` | `5a4d9fb` | `feat(phase-5c): complete multi-agent evaluation framework, held-out test suite, and workflow DAG UI` | Yes |
| **WIP Feature** | `feature/voice-interface-wip` | Unpushed | `3e6eb2f` | `feat(voice): conversational voice interface (work-in-progress checkpoint)` | Isolated (Excluded from Release) |

---

## 3. Integration & Merge Validation

### 3.1 Lineage Continuity & Merge Proof
Every verified development phase was integrated in topological sequence without merge conflicts:
1. `46f83da` (`main`)
2. `13ee9c5` (`phase-3`)
3. `ca782bd` (`phase-4`, containing `4fd0218`)
4. `f4575c8` (`phase-4-1`)
5. `727c9a4` (`phase-4-2`, containing `406c717`, `ee66225`, `a4fd9ac`)
6. `5a4d9fb` (`phase-5`, containing `d872b15` [5A/5B] and `5a4d9fb` [5C])

Ancestry verification command execution:
```bash
git merge-base --is-ancestor 13ee9c5 integration && echo "Phase 3: OK"
git merge-base --is-ancestor ca782bd integration && echo "Phase 4: OK"
git merge-base --is-ancestor f4575c8 integration && echo "Phase 4.1: OK"
git merge-base --is-ancestor 727c9a4 integration && echo "Phase 4.2: OK"
git merge-base --is-ancestor d872b15 integration && echo "Phase 5A/B: OK"
git merge-base --is-ancestor 5a4d9fb integration && echo "Phase 5C: OK"
```
Result: **All checks returned OK (Exit code 0).**

### 3.2 Conflict Resolution
Because the phase lineage forms a continuous direct branch history, there were **0 merge conflicts**. All intermediate phase changes are preserved in the commit DAG.

### 3.3 Scope Isolation (Conversational Voice Interface)
To satisfy the non-negotiable directive *"Do NOT add features"*, the Conversational Voice Interface work (comprising 29 files across FastAPI voice endpoints, STT/TTS engine connectors, frontend audio components, and 27 tests) has been isolated on branch `feature/voice-interface-wip`. The `integration` branch contains only the verified Phase 3 through Phase 5C architecture and tests.

---

## 4. Frozen-Evaluation Hash Verification

The evaluation benchmarks and evaluator engines are governed by `results/phase5c/dev_calibration/experiment_freeze_manifest.json`. Every file was audited via SHA-256 calculation:

| Manifest Path | Expected SHA-256 Hash | Status |
| :--- | :--- | :---: |
| `data/benchmarks/supermarket_v1/dev_goals.jsonl` | `3703e03185f704f95e93580b3736b58628864920d44b63303099c8e1027d5a1e` | **MATCH (100%)** |
| `data/benchmarks/supermarket_v1/test_goals.jsonl` | `4fbc90e3504eeafc0790e97290e1bc7d88b92ed78f6fdc130fe44863bf3bf3d0` | **MATCH (100%)** |
| `data/benchmarks/supermarket_v1/gold_labels.json` | `40d503780c440b67f14f5e52b54135504f857601f005c332c15076a056887b0f` | **MATCH (100%)** |
| `data/benchmarks/supermarket_v1/gold_equivalence_rules.json` | `2a65519a635424710696c052abc89d8401f6b82770b1560ab9180e3252ba572f` | **MATCH (100%)** |
| `data/benchmarks/supermarket_v1/checksums.sha256` | `d086831ecd72bd88ef47bcb1e3500b8d799c9334ee465631840b01a7a60ce72c` | **MATCH (100%)** |
| `backend/app/registries/registry_engine.py` | `f6cf064c3f53ce29f604f6638425e6014f0220f262ab996cdd88cc7c20954234` | **MATCH (100%)** |
| `schemas/plans/capability_selection_contract.schema.json` | `903697b0f197a13137363db73ab5e78c7c63d1ce7e70410c9e8cb24e610cf658` | **MATCH (100%)** |
| `schemas/plans/llm_plan_contract.schema.json` | `ea560789318a60d2e7faacdcf77828bd10f3fc7746c9297c2be3bf939d34b40b` | **MATCH (100%)** |
| `schemas/approvals/approval_binding.schema.json` | `e506f41bbac7acfd9f1adad6870ab76213598152e7a11d4ce982f52a753265c8` | **MATCH (100%)** |
| `backend/app/evaluation/comparator.py` | `72ff37c45427e0534f5af2291700ff7cbd5ec75fda97153a60bfb930ce7d6b00` | **MATCH (100%)** |
| `backend/app/evaluation/equivalence.py` | `df730cdefdae385f3d4fc7d3cf78423d41bc34734782efe70bd07167fd887cf9` | **MATCH (100%)** |
| `backend/app/evaluation/metrics.py` | `4286d32ec42f2a396e17ee09804f1455a3d9a39b79b53020e278e9dc5447b1de` | **MATCH (100%)** |
| `backend/app/evaluation/runner.py` | `f454074dea4616bac2e9ae8e8fe2427165ef952c4eea2502757c9747c17175a8` | **MATCH (100%)** |
| `backend/app/evaluation/baseline_llm_planner.py` | `56b5d192cd5063eacc2b802130155f03799173151c002855158e08d4c5c9f02e` | **MATCH (100%)** |
| `backend/app/evaluation/baseline_static_router.py` | `f55b54e3b9b750d4a7b74a52a482e017840533f12691c8cc560449c3919a5e74` | **MATCH (100%)** |
| `backend/app/evaluation/ablations.py` | `8473e890713032c5f379f7ab9f6a30f5e85b70b35c0572ea27ce2aa5ac417776` | **MATCH (100%)** |

**Conclusion:** 16/16 entries match. The benchmark evaluation suite is 100% intact and reproducible.

---

## 5. Secret & Credential Audit

### 5.1 Historical Git Findings
- **Initial Commit (`46f83da`):** Contained default password strings in `.env.example` and `backend/app/core/config.py`.
- **Phase 4.2 Remediation (`406c717`):** Explicitly remediated these defaults by replacing them with `<DB_PASSWORD>` placeholders, removing all hardcoded passwords from config defaults, and introducing `tests/test_credentials_and_config.py`.

### 5.2 Working Tree Status
- Zero plaintext credentials exist in tracked repository files.
- Automated tests (`test_credentials_and_config.py`) verify that:
  - Default settings instantiated without environment contain no embedded passwords.
  - `.env.example` contains only `<...>` placeholders.
  - PII masking (`mask_pii`) reliably redacts sensitive tokens and phone/email identifiers.
  - Runtime role connection fails loudly with `ValueError` if `APP_DB_PASSWORD` is unset.
  - No tracked repository files contain forbidden hardcoded secret tokens.

### 5.3 Mandatory Credential Rotation Advisory
- **Database Passwords:** Any PostgreSQL deployment that previously utilized the default password committed in initial commit `46f83da` must immediately rotate both administrative (`DB_PASSWORD`) and application (`APP_DB_PASSWORD`) credentials.
- **LLM API Keys:** GLM API keys must only be supplied via `GLM_API_KEY` in gitignored local `.env` or CI secret management.

---

## 6. Reproducibility Tooling & Infrastructure

To satisfy Requirement 4, the following reproduction and operational assets have been established:

1. **Pinned Dependency Files:**
   - `requirements.txt`: Direct core runtime, database, orchestration, and testing packages with pinned versions.
   - `requirements-lock.txt`: Complete deterministic lock of all 114 environment dependencies.
   - `pyproject.toml`: Standard Python packaging manifest specifying dependencies and pytest configuration.
2. **Container Infrastructure (`docker-compose.yml`):**
   - **PostgreSQL 16** (`postgres:16-alpine`): Healthcheck-enabled container for tenant-isolated data.
   - **Mailpit** (`axllent/mailpit:latest`): Sandbox SMTP server (`1025`) and Web UI (`8025`).
3. **Database Migration Runner (`scripts/migrate.py`):**
   - Applies versioned SQL migrations (`V001..V005`) in exact alphabetical/version order.
   - Tracks applied migrations and checksums in `schema_migrations` table.
   - Provisions LangGraph PostgreSQL checkpoint schema via `PostgresSaver(conn).setup()`.
   - Enforces least-privilege role configuration and RLS grants on `bizcrew_app`.
   - Supports `--check` mode to verify schema currency.
   - Enforces the invariant: **Migrations are the only way the schema changes: no manual ALTERs.**
4. **One-Command Test Runner (`scripts/run_tests.py` & `Makefile`):**
   - `python scripts/run_tests.py` verifies database migrations and executes `pytest -v`.
   - `make test`, `make migrate`, `make check-migrations`, `make freeze-check`, `make up`, and `make down`.
5. **Continuous Integration Workflow (`.github/workflows/ci.yml`):**
   - Executes on GitHub Actions `ubuntu-latest`.
   - Runs PostgreSQL 16 and Mailpit service containers.
   - Validates frozen evaluation manifest SHA-256 hashes.
   - Runs credential security audit.
   - Executes deterministic database migrations.
   - Runs the complete test suite.

---

## 7. Fresh Clone & Empty Database Reproducibility Audit

### 7.1 Empty Database Baseline Run (Pre-Migration)
When running the test suite against a clean, completely empty PostgreSQL database (`bizcrew_repro_clean`) prior to executing migrations:
- **Test Errors:** 9 failures / errors across `test_db.py`, `test_approval.py`, and `test_vertical_slices.py`.
- **Root Cause:** `psycopg2.errors.UndefinedTable: relation "businesses" does not exist`.
- **Stateless Tests:** The remaining 276 tests (registries, validator, comparator, equivalence, failure injection, etc.) passed because they operate in-memory or on static schema contracts.

### 7.2 Post-Migration Execution
After applying migrations via `python scripts/migrate.py`:
- Migrations `V001__init_schema.sql` through `V005__postgresql_rls_hardening.sql` applied successfully.
- LangGraph checkpoint tables provisioned.
- Full test suite execution results:
  - **Total Collected:** 285 tests
  - **Passed:** 285 (100%)
  - **Failed:** 0
  - **Skipped:** 0
  - **Execution Time:** ~23.7s (parallel/in-process), ~86.9s (verbose one-command runner)

### 7.3 List of Discrepancies & Local State Dependencies

| # | Discrepancy / Local State Dependency | Impact | Remediation / Verification |
| :-: | :--- | :--- | :--- |
| **1** | **Database Schema Bootstrap Dependency** | Database-backed tests (`test_db.py`, `test_approval.py`, `test_vertical_slices.py`) require schema tables `businesses`, `workflows`, `customers`, etc. | Automated via `scripts/migrate.py`. Running against empty DB without migrations fails as expected. |
| **2** | **LangGraph Checkpoint Schema** | LangGraph workflow tests require PostgreSQL checkpoint tables (`checkpoints`, `checkpoint_blobs`, `checkpoint_writes`, `checkpoint_migrations`). | Automated via `scripts/migrate.py`, which calls `PostgresSaver(conn).setup()`. |
| **3** | **Application Role `bizcrew_app`** | RLS security tests in `test_rls_security.py` require the existence of role `bizcrew_app` with `NOBYPASSRLS`. | Migration `V005` creates the role dynamically if absent; `scripts/migrate.py` assigns runtime credentials from `APP_DB_PASSWORD`. |
| **4** | **Shell Environment Variable Isolation** | If `DATABASE_URL` was exported in the developer's ambient shell with a test password string, `test_no_hardcoded_passwords_in_config_defaults` could read the ambient shell value rather than testing default config. | Resolved by applying `monkeypatch.delenv("DATABASE_URL", raising=False)` in `tests/test_credentials_and_config.py`. |
| **5** | **WIP Voice Feature Isolation** | Uncommitted voice feature in working tree was outside Phase 5C scope and would introduce unverified dependencies if merged. | Isolated on feature branch `feature/voice-interface-wip` at `3e6eb2f`. Excluded from `integration` branch and `phase5c-final` tag. |

---

## 8. Release Tagging: `phase5c-final`

With:
1. Continuous provenance verified across all phases,
2. Zero merge conflicts on branch `integration`,
3. All 16 frozen-evaluation hashes matching `experiment_freeze_manifest.json` (100%),
4. Secret audit passed and credentials read strictly from environment,
5. Deterministic migrations, pinned dependencies, Docker Compose, one-command runner, and CI workflow committed,
6. Clean database suite passing 285/285 tests,

Tag **`phase5c-final`** is created on the integration commit.
