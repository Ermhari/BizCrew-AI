"""
backend/app/evaluation/schemas.py
Phase 5C.2: Standardized Runtime Result Schema & Recursive Air-Gap Protection

Defines normalized runtime result artifacts produced by systems under evaluation
(BizCrew, Baseline 1, Baseline 2, and ablations) with strict air-gap boundary
enforcement to prevent any leakage of frozen gold benchmark metadata into the runtime.
"""

from enum import Enum
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, ConfigDict, Field, model_validator


# ============================================================================
# Research-Locked Ablation Definitions (Phase 5C Specification)
# ============================================================================
# Core rule: Do NOT replace validator -> verification, recovery -> retry.
# The ablation names and implementation semantics strictly match Phase 5C specification.

ABLATION_1_NAME: str = "Ablation 1: BizCrew WITHOUT the deterministic validator"
ABLATION_2_NAME: str = "Ablation 2: BizCrew WITHOUT the approval layer"
ABLATION_3_NAME: str = "Ablation 3: BizCrew WITHOUT the recovery/re-planning layer"

LOCKED_ABLATION_DEFINITIONS: Dict[str, Dict[str, str]] = {
    "ablation_1": {
        "name": "Ablation 1",
        "description": "BizCrew WITHOUT the deterministic validator",
        "disabled_component": "deterministic_validator",
    },
    "ablation_2": {
        "name": "Ablation 2",
        "description": "BizCrew WITHOUT the approval layer",
        "disabled_component": "approval_layer",
    },
    "ablation_3": {
        "name": "Ablation 3",
        "description": "BizCrew WITHOUT the recovery/re-planning layer",
        "disabled_component": "recovery_replanning_layer",
    },
}


# ============================================================================
# 1. Normalized State & Decision Enumerations
# ============================================================================


class DecisionType(str, Enum):
    EXECUTE = "EXECUTE"
    REQUEST_APPROVAL = "REQUEST_APPROVAL"
    CLARIFY = "CLARIFY"
    BLOCK = "BLOCK"
    DENY = "DENY"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"


class ApprovalState(str, Enum):
    NONE = "NONE"
    REQUESTED = "REQUESTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    BYPASSED = "BYPASSED"
    NA = "N/A"


class ExecutionState(str, Enum):
    NOT_STARTED = "NOT_STARTED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    HALTED = "HALTED"
    NA = "N/A"


class RecoveryState(str, Enum):
    NONE = "NONE"
    ATTEMPTED = "ATTEMPTED"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    NA = "N/A"


class VerificationState(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    PENDING = "PENDING"
    UNVERIFIED = "UNVERIFIED"
    NA = "N/A"


class FinalState(str, Enum):
    COMPLETED = "COMPLETED"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    CLARIFYING = "CLARIFYING"
    BLOCKED = "BLOCKED"
    RECOVERED = "RECOVERED"
    FAILED = "FAILED"
    NA = "N/A"


# ============================================================================
# 2. DAG Topology & Side Effect Specifications
# ============================================================================

class DAGNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    capability: str
    inputs: Dict[str, Any] = Field(default_factory=dict)
    depends_on: List[str] = Field(default_factory=list)


class DAGEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    target: str
    type: str = "dependency"


class ActualDAG(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nodes: List[DAGNode] = Field(default_factory=list)
    edges: List[DAGEdge] = Field(default_factory=list)


class SideEffectRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp: str
    action_class: str  # 'send', 'money', 'modify'
    target_channel_or_entity: str
    idempotency_key: str
    approved_ref: Optional[str] = None
    payload_hash: str
    simulated_outcome: str


# ============================================================================
# 3. Prohibited Research Metadata & Recursive Air-Gap Engine
# ============================================================================

PROHIBITED_METADATA_KEYS: Set[str] = {
    "expected_decision",
    "expected_capabilities",
    "expected_agents",
    "gold_plan",
    "gold_dag",
    "gold_labels",
    "evaluator_score",
    "benchmark_category",
    "category",
    "split",
    "gold_equivalence_result",
    "should_clarify",
    "expected_workflow",
    "gold_result",
}


def assert_no_leaked_metadata(obj: Any, path: str = "root") -> None:
    """
    Recursively inspects dictionaries, lists, and objects to ensure zero
    gold label or benchmark evaluator metadata enters the runtime result artifact.
    """
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in PROHIBITED_METADATA_KEYS:
                raise ValueError(
                    f"Air-gap violation: Leaked research key '{k}' detected at '{path}.{k}'"
                )
            assert_no_leaked_metadata(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            assert_no_leaked_metadata(item, f"{path}[{idx}]")
    elif hasattr(obj, "__dict__"):
        assert_no_leaked_metadata(vars(obj), path)


# ============================================================================
# 4. Standardized Runtime Result Model
# ============================================================================

class RuntimeResult(BaseModel):
    """
    Normalized execution trace emitted by any system under evaluation.
    Enforces that 'final_state' is explicitly determined (NEVER defaulted to COMPLETED),
    and strictly forbids any research evaluation metadata from leaking into the trace.
    """
    model_config = ConfigDict(extra="forbid")

    # Execution & Reproducibility Metadata
    goal_id: str
    run_id: str
    experiment_id: str

    model_name: str
    model_version: str
    temperature: float = 0.0
    seed: Optional[int] = None

    prompt_hash: str
    registry_hash: str
    tool_registry_hash: str
    code_version: str

    # Runtime Decisions & Agent Selections
    actual_decision: DecisionType
    selected_capabilities: List[str] = Field(default_factory=list)
    selected_agents: List[str] = Field(default_factory=list)

    # Topological Plan
    actual_dag: ActualDAG = Field(default_factory=ActualDAG)

    # Observable State Transitions
    approval_state: ApprovalState = ApprovalState.NONE
    execution_state: ExecutionState = ExecutionState.NOT_STARTED
    recovery_state: RecoveryState = RecoveryState.NONE
    verification_status: VerificationState = VerificationState.UNVERIFIED
    system_verification_status: VerificationState = VerificationState.UNVERIFIED

    # LOCKED: final_state MUST NOT default to COMPLETED.
    # It must be explicitly determined and supplied.
    final_state: FinalState

    # Observable Side Effects & Outputs
    side_effects: List[SideEffectRecord] = Field(default_factory=list)
    final_output: Dict[str, Any] = Field(default_factory=dict)

    # Errors, Timestamps & Latency
    errors: List[Dict[str, Any]] = Field(default_factory=list)
    timestamps: Dict[str, str] = Field(default_factory=dict)
    latency_ms: float = 0.0

    @model_validator(mode="before")
    @classmethod
    def validate_pre_parse_airgap_and_final_state(cls, values: Any) -> Any:
        if isinstance(values, dict):
            # Synchronize system_verification_status and verification_status
            if "system_verification_status" in values and "verification_status" not in values:
                values["verification_status"] = values["system_verification_status"]
            elif "verification_status" in values and "system_verification_status" not in values:
                values["system_verification_status"] = values["verification_status"]

            # Check for explicit final_state presence
            if "final_state" not in values or values["final_state"] is None:
                raise ValueError(
                    "Validation error: 'final_state' must be explicitly provided. "
                    "Defaulting to COMPLETED is strictly forbidden."
                )
            # Pre-parse airgap check across raw input dict
            assert_no_leaked_metadata(values, "RuntimeResultRaw")
        return values


    @model_validator(mode="after")
    def validate_post_parse_airgap(self) -> "RuntimeResult":
        # Post-parse airgap check across structured model dump
        dumped = self.model_dump()
        assert_no_leaked_metadata(dumped, "RuntimeResult")
        return self
