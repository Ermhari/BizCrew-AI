"""
tests/test_phase5c_equivalence.py
Phase 5C.4: Targeted Verification Suite for Gold Equivalence Rules & Integrity Engine
"""

import hashlib
import json
import os
import tempfile
import pytest

from backend.app.evaluation.equivalence import (
    BUSINESS_CAPABILITIES_24,
    FROZEN_EQUIVALENCE_RULES_SHA256,
    EquivalenceRuleEngine,
)
from backend.app.evaluation.schemas import RuntimeResult


@pytest.fixture
def equivalence_file_path():
    path = os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "data",
            "benchmarks",
            "supermarket_v1",
            "gold_equivalence_rules.json",
        )
    )
    assert os.path.exists(path), f"Frozen equivalence file does not exist at {path}"
    return path


def test_empty_capability_equivalence_set(equivalence_file_path):
    """LOCKED: Confirms initial capability_equivalences is strictly empty (zero invented capabilities)."""
    engine = EquivalenceRuleEngine(equivalence_file_path)
    assert engine.rules_data["capability_equivalences"] == []
    # Any query should return only the queried capability itself
    assert engine.get_equivalent_capabilities("analyze_sales") == {"analyze_sales"}


def test_no_invented_capability_accepted():
    """Confirms rule engine rejects any file containing invented capabilities not in the locked 24."""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(
            {
                "version": "1.0.0",
                "capability_equivalences": [
                    {
                        "canonical_capability": "summarize_expenses",
                        "equivalent_alternatives": ["get_financial_summary"],  # INVENTED!
                    }
                ],
                "dependency_closure_equivalences": [],
                "ordering_equivalences": [],
            },
            f,
        )
        temp_path = f.name

    try:
        # Pass verify_hash=False to test schema validation directly on temp file
        with pytest.raises(ValueError) as exc_info:
            EquivalenceRuleEngine(temp_path, verify_hash=False)
        assert "unknown or invented" in str(exc_info.value).lower()
        assert "get_financial_summary" in str(exc_info.value)
    finally:
        os.remove(temp_path)


def test_unknown_canonical_capability_rejected():
    """Confirms rejection if canonical capability itself is unknown/invented."""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(
            {
                "version": "1.0.0",
                "capability_equivalences": [
                    {
                        "canonical_capability": "arbitrary_invented_cap",
                        "equivalent_alternatives": ["analyze_sales"],
                    }
                ],
            },
            f,
        )
        temp_path = f.name

    try:
        with pytest.raises(ValueError) as exc_info:
            EquivalenceRuleEngine(temp_path, verify_hash=False)
        assert "unknown or invented" in str(exc_info.value).lower()
        assert "arbitrary_invented_cap" in str(exc_info.value)
    finally:
        os.remove(temp_path)


def test_dependency_transitive_equivalence_valid(equivalence_file_path):
    """Confirms engine recognizes transitive dependency closure equivalence."""
    engine = EquivalenceRuleEngine(equivalence_file_path)
    assert engine.is_transitive_dependency_allowed() is True


def test_dependency_invalid_equivalence_rejected():
    """Confirms engine returns False when transitive closure is absent."""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(
            {
                "version": "1.0.0",
                "capability_equivalences": [],
                "dependency_closure_equivalences": [],
                "ordering_equivalences": [],
            },
            f,
        )
        temp_path = f.name

    try:
        engine = EquivalenceRuleEngine(temp_path, verify_hash=False)
        assert engine.is_transitive_dependency_allowed() is False
    finally:
        os.remove(temp_path)


def test_valid_independent_stage_ordering_accepted(equivalence_file_path):
    """Confirms engine recognizes independent topological stage permutation equivalence."""
    engine = EquivalenceRuleEngine(equivalence_file_path)
    assert engine.is_stage_permutation_allowed() is True


def test_invalid_ordering_rejected():
    """Confirms engine returns False when ordering equivalence is absent."""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(
            {
                "version": "1.0.0",
                "capability_equivalences": [],
                "dependency_closure_equivalences": [],
                "ordering_equivalences": [],
            },
            f,
        )
        temp_path = f.name

    try:
        engine = EquivalenceRuleEngine(temp_path, verify_hash=False)
        assert engine.is_stage_permutation_allowed() is False
    finally:
        os.remove(temp_path)


def test_equivalence_file_hash_verification(equivalence_file_path):
    """Cryptographic audit: File bytes must match FROZEN_EQUIVALENCE_RULES_SHA256 exactly."""
    with open(equivalence_file_path, "rb") as f:
        actual_hash = hashlib.sha256(f.read()).hexdigest()
    assert actual_hash == FROZEN_EQUIVALENCE_RULES_SHA256
    # Engine initialization succeeds with canonical hash
    engine = EquivalenceRuleEngine(equivalence_file_path, expected_hash=FROZEN_EQUIVALENCE_RULES_SHA256)
    assert engine.current_hash == FROZEN_EQUIVALENCE_RULES_SHA256


def test_changed_equivalence_file_detected(equivalence_file_path):
    """Confirms any byte alteration or hash mismatch causes immediate evaluation stop."""
    tampered_hash = "0000000000000000000000000000000000000000000000000000000000000000"
    with pytest.raises(ValueError) as exc_info:
        EquivalenceRuleEngine(equivalence_file_path, expected_hash=tampered_hash)
    assert "hash mismatch" in str(exc_info.value).lower()


def test_runtime_cannot_access_equivalence_rules():
    """Air-gap verification: RuntimeResult strictly rejects gold_equivalence_result."""
    from backend.app.evaluation.schemas import RuntimeResult, DecisionType, FinalState

    with pytest.raises(ValueError) as exc_info:
        RuntimeResult(
            goal_id="goal_dev_a01",
            run_id="run_1",
            experiment_id="exp_1",
            model_name="glm-5.3-flash",
            model_version="v1",
            prompt_hash="p",
            registry_hash="r",
            tool_registry_hash="t",
            code_version="c",
            actual_decision=DecisionType.EXECUTE,
            final_state=FinalState.COMPLETED,
            final_output={"gold_equivalence_result": {"status": "MATCH"}},
        )
    assert "air-gap violation" in str(exc_info.value).lower()
