import uuid
from typing import Dict, Any, List, Optional, Annotated, Set, Union
from typing_extensions import TypedDict
from pydantic import BaseModel, Field, field_validator


def merge_dicts(a: Optional[Dict[str, Any]], b: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Reduces dictionary updates by shallow merge."""
    res = dict(a or {})
    res.update(b or {})
    return res


def merge_nested_dicts(
    a: Optional[Dict[str, Dict[str, Any]]],
    b: Optional[Dict[str, Dict[str, Any]]]
) -> Dict[str, Dict[str, Any]]:
    """Reduces nested dictionary updates (such as task outputs / memory)."""
    res = {k: dict(v) for k, v in (a or {}).items()}
    for k, v in (b or {}).items():
        if k in res and isinstance(res[k], dict) and isinstance(v, dict):
            res[k].update(v)
        else:
            res[k] = v
    return res


def merge_lists(a: Optional[List[Any]], b: Optional[List[Any]]) -> List[Any]:
    """Reduces list updates by ordered deduplication."""
    res = list(a or [])
    for item in (b or []):
        if item not in res:
            res.append(item)
    return res


def append_errors(a: Optional[List[str]], b: Optional[List[str]]) -> List[str]:
    """Reduces error strings by ordered deduplication."""
    res = list(a or [])
    for err in (b or []):
        if err not in res:
            res.append(err)
    return res


def take_last(a: Any, b: Any) -> Any:
    """Takes the last non-None value in concurrent updates."""
    return b if b is not None else a


def reduce_status(a: Optional[str], b: Optional[str]) -> str:
    """Prioritizes terminal statuses while supporting explicit resume to RUNNING."""
    if not a:
        return b or "READY"
    if not b:
        return a
    # Explicit resume from approval or failure
    if a in ("WAITING_APPROVAL", "FAILED") and b == "RUNNING":
        return "RUNNING"

    priority = {
        "DENIED": 7,
        "FAILED": 6,
        "BLOCKED": 5,
        "UNSUPPORTED": 5,
        "WAITING_APPROVAL": 4,
        "COMPLETED": 3,
        "PARTIAL": 3,
        "RUNNING": 2,
        "NEEDS_CLARIFICATION": 2,
        "READY": 1
    }
    score_a = priority.get(a, 0)
    score_b = priority.get(b, 0)
    return b if score_b >= score_a else a


def max_counter(a: Optional[int], b: Optional[int]) -> int:
    """Keeps the monotonic maximum across concurrent updates."""
    return max(a or 0, b or 0)


def max_float(a: Optional[float], b: Optional[float]) -> float:
    """Keeps the maximum latency across concurrent updates."""
    return max(a or 0.0, b or 0.0)


class WorkflowState(TypedDict, total=False):
    """LangGraph execution state contract for BizCrew workflows.
    
    All state updates are bound to deterministic tenant and workflow identity.
    Uses custom reducers for multi-node mutation safety.
    """
    workflow_id: str
    business_id: str
    goal: str
    selected_capabilities: List[str]
    selected_agents: List[str]
    selected_tools: Dict[str, str]
    validated_plan: Dict[str, Any]
    current_task_id: Annotated[Optional[str], take_last]
    task_states: Annotated[Dict[str, str], merge_dicts]
    task_inputs: Annotated[Dict[str, Dict[str, Any]], merge_nested_dicts]
    task_outputs: Annotated[Dict[str, Dict[str, Any]], merge_nested_dicts]
    task_retries: Annotated[Dict[str, int], merge_dicts]
    workflow_total_retries: Annotated[int, max_counter]
    replan_count: Annotated[int, max_counter]
    approval_states: Annotated[Dict[str, Any], merge_dicts]
    approved_tokens: Annotated[Dict[str, str], merge_dicts]
    verification_results: Annotated[Dict[str, Any], merge_dicts]
    errors: Annotated[List[str], append_errors]
    status: Annotated[str, reduce_status]
    step_counter: Annotated[int, max_counter]
    latency_ms: Annotated[float, max_float]


class TaskDefinitionModel(BaseModel):
    task_id: str = Field(..., pattern=r"^t[1-9][0-9]*$")
    capability_id: str
    agent_id: str
    action_class: str
    requires_approval: bool = False
    inputs: Dict[str, Any] = Field(default_factory=dict)
    depends_on: List[str] = Field(default_factory=list)
    status: str = "PENDING"
    approved_ref: Optional[str] = None


class WorkflowStateModel(BaseModel):
    """Pydantic validation model for WorkflowState integrity checking."""
    workflow_id: str
    business_id: str
    goal: str
    selected_capabilities: List[str] = Field(default_factory=list)
    selected_agents: List[str] = Field(default_factory=list)
    selected_tools: Dict[str, str] = Field(default_factory=dict)
    validated_plan: Dict[str, Any] = Field(default_factory=dict)
    current_task_id: Optional[str] = None
    task_states: Dict[str, str] = Field(default_factory=dict)
    task_inputs: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    task_outputs: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    task_retries: Dict[str, int] = Field(default_factory=dict)
    workflow_total_retries: int = 0
    replan_count: int = 0
    approval_states: Dict[str, Any] = Field(default_factory=dict)
    approved_tokens: Dict[str, str] = Field(default_factory=dict)
    verification_results: Dict[str, Any] = Field(default_factory=dict)
    errors: List[str] = Field(default_factory=list)
    status: str = "READY"
    step_counter: int = 0

    @field_validator("status")
    def validate_status(cls, v: str) -> str:
        valid_statuses = {
            "CREATED", "PLANNING", "VALIDATING", "READY", "RUNNING",
            "WAITING_APPROVAL", "VERIFYING", "COMPLETED", "FAILED",
            "PARTIAL", "BLOCKED", "NEEDS_CLARIFICATION", "CANCELLED"
        }
        if v not in valid_statuses:
            raise ValueError(f"Invalid workflow status '{v}'. Allowed: {valid_statuses}")
        return v
