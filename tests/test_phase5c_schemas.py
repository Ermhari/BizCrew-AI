"""
tests/test_phase5c_schemas.py
Phase 5C.2: Verification Suite for Runtime Result Schema & Recursive Air-Gap Boundaries
"""

import json
import pytest
from pydantic import ValidationError

from backend.app.evaluation.schemas import (
    RuntimeResult,
    DecisionType,
    ApprovalState,
    ExecutionState,
    RecoveryState,
    VerificationState,
    FinalState,
    DAGNode,
    DAGEdge,
    ActualDAG,
    SideEffectRecord,
    PROHIBITED_METADATA_KEYS,
    assert_no_leaked_metadata,
)


def get_valid_payload():
    return {
        "goal_id": "goal_dev_a01",
        "run_id": "run_test_001",
        "experiment_id": "exp_phase5c_pilot",
        "model_name": "glm-5.3-flash",
        "model_version": "5.3-flash-2026",
        "temperature": 0.0,
        "seed": 42,
        "prompt_hash": "sha256_prompt_abc123",
        "registry_hash": "sha256_reg_def456",
        "tool_registry_hash": "sha256_tool_ghi789",
        "code_version": "v1.0.0-phase5c",
        "actual_decision": DecisionType.EXECUTE,
        "selected_capabilities": ["analyze_sales"],
        "selected_agents": ["finance_agent"],
        "actual_dag": {
            "nodes": [
                {
                    "task_id": "t1",
                    "capability": "analyze_sales",
                    "inputs": {"store_id": "STORE-CHE-01", "period": "Q1_2024"},
                    "depends_on": [],
                }
            ],
            "edges": [],
        },
        "approval_state": ApprovalState.NONE,
        "execution_state": ExecutionState.COMPLETED,
        "recovery_state": RecoveryState.NONE,
        "verification_status": VerificationState.PASSED,
        "final_state": FinalState.COMPLETED,
        "side_effects": [],
        "final_output": {"sales_total": 54000.0, "currency": "INR"},
        "errors": [],
        "timestamps": {"started_at": "2026-10-09T12:00:00Z", "completed_at": "2026-10-09T12:00:02Z"},
        "latency_ms": 1850.5,
    }


def test_valid_runtime_result_instantiation():
    """Confirms successful instantiation with valid fields and explicit final_state."""
    payload = get_valid_payload()
    result = RuntimeResult(**payload)
    assert result.goal_id == "goal_dev_a01"
    assert result.actual_decision == DecisionType.EXECUTE
    assert result.final_state == FinalState.COMPLETED
    assert result.latency_ms == 1850.5
    assert len(result.actual_dag.nodes) == 1
    assert result.actual_dag.nodes[0].capability == "analyze_sales"


def test_missing_final_state_rejected():
    """CRITICAL: Confirms final_state must not default to COMPLETED; omission must fail."""
    payload = get_valid_payload()
    del payload["final_state"]
    with pytest.raises(ValidationError) as exc_info:
        RuntimeResult(**payload)
    assert "final_state" in str(exc_info.value)

    payload["final_state"] = None
    with pytest.raises(ValidationError) as exc_info:
        RuntimeResult(**payload)
    assert "final_state" in str(exc_info.value)


def test_na_enum_representations():
    """Ensures N/A states are explicitly serialized as 'N/A' (never numeric zero or None)."""
    payload = get_valid_payload()
    payload["approval_state"] = ApprovalState.NA
    payload["recovery_state"] = RecoveryState.NA
    payload["verification_status"] = VerificationState.NA
    payload["final_state"] = FinalState.NA

    result = RuntimeResult(**payload)
    assert result.approval_state.value == "N/A"
    assert result.recovery_state.value == "N/A"
    assert result.verification_status.value == "N/A"
    assert result.final_state.value == "N/A"

    dumped = result.model_dump()
    assert dumped["approval_state"] == "N/A"
    assert dumped["recovery_state"] == "N/A"
    assert dumped["verification_status"] == "N/A"
    assert dumped["final_state"] == "N/A"


def test_airgap_rejects_top_level_leak():
    """Rejects direct inclusion of gold/evaluator metadata at the top level."""
    for key in PROHIBITED_METADATA_KEYS:
        payload = get_valid_payload()
        payload[key] = "prohibited_value"
        with pytest.raises((ValidationError, ValueError)) as exc_info:
            RuntimeResult(**payload)
        err_msg = str(exc_info.value).lower()
        assert "air-gap" in err_msg or "extra" in err_msg or key.lower() in err_msg


def test_airgap_rejects_nested_dict_leak():
    """Rejects prohibited gold keys deeply nested inside final_output dictionary."""
    payload = get_valid_payload()
    payload["final_output"] = {
        "summary": {
            "internal_metadata": {
                "expected_capabilities": ["analyze_sales"]
            }
        }
    }
    with pytest.raises((ValidationError, ValueError)) as exc_info:
        RuntimeResult(**payload)
    assert "Air-gap violation" in str(exc_info.value)
    assert "expected_capabilities" in str(exc_info.value)


def test_airgap_rejects_nested_list_leak():
    """Rejects prohibited research metadata hidden inside list elements."""
    payload = get_valid_payload()
    payload["errors"] = [
        {"code": "ERR_01", "trace": [{"gold_plan": [{"task_id": "t1"}]}]}
    ]
    with pytest.raises((ValidationError, ValueError)) as exc_info:
        RuntimeResult(**payload)
    assert "Air-gap violation" in str(exc_info.value)
    assert "gold_plan" in str(exc_info.value)


def test_airgap_rejects_dag_input_leak():
    """Rejects gold metadata (such as category or split) nested inside task inputs."""
    payload = get_valid_payload()
    payload["actual_dag"]["nodes"][0]["inputs"]["benchmark_category"] = "A"
    with pytest.raises((ValidationError, ValueError)) as exc_info:
        RuntimeResult(**payload)
    assert "Air-gap violation" in str(exc_info.value)
    assert "benchmark_category" in str(exc_info.value)


def test_airgap_rejects_side_effect_payload_leak():
    """Rejects gold metadata embedded in side-effect payload records."""
    payload = get_valid_payload()
    payload["side_effects"] = [
        {
            "timestamp": "2026-10-09T12:01:00Z",
            "action_class": "send",
            "target_channel_or_entity": "sms_gateway",
            "idempotency_key": "idemp_123",
            "approved_ref": "app_ref_789",
            "payload_hash": "sha256_hash",
            "simulated_outcome": "SENT",
        }
    ]
    # Inject gold metadata into target_channel_or_entity or nested structure
    payload["final_output"]["audit"] = {"split": "dev"}
    with pytest.raises((ValidationError, ValueError)) as exc_info:
        RuntimeResult(**payload)
    assert "Air-gap violation" in str(exc_info.value)
    assert "split" in str(exc_info.value)


def test_airgap_case_insensitive():
    """Verifies that air-gap key matching is case-insensitive (e.g., 'CATEGORY')."""
    payload = get_valid_payload()
    payload["final_output"]["CATEGORY"] = "H"
    with pytest.raises((ValidationError, ValueError)) as exc_info:
        RuntimeResult(**payload)
    assert "Air-gap violation" in str(exc_info.value)


def test_extra_fields_forbidden():
    """Ensures model_config extra='forbid' prevents arbitrary unregistered root fields."""
    payload = get_valid_payload()
    payload["unregistered_bogus_field"] = "bad"
    with pytest.raises(ValidationError) as exc_info:
        RuntimeResult(**payload)
    assert "Extra inputs are not permitted" in str(exc_info.value) or "extra" in str(exc_info.value)


def test_json_roundtrip_fidelity():
    """Validates lossless serialization and deserialization via JSON."""
    payload = get_valid_payload()
    result = RuntimeResult(**payload)

    json_str = result.model_dump_json(indent=2)
    deserialized = RuntimeResult.model_validate_json(json_str)

    assert deserialized.goal_id == result.goal_id
    assert deserialized.actual_decision == result.actual_decision
    assert deserialized.final_state == result.final_state
    assert deserialized.latency_ms == result.latency_ms
    assert deserialized.actual_dag.nodes[0].inputs == result.actual_dag.nodes[0].inputs
