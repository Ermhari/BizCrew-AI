"""
test_phase5b_benchmark_suite.py
BizCrew AI: Phase 5B Comprehensive Benchmark Verification Suite (24 Tests)

Enforces:
1. Canonical 22 Dev / 38 Test split and 60 total goals.
2. Category distribution: A, B, C (4/6); D, E, F, G, H (2/4).
3. Runtime/Gold air-gap isolation.
4. 100% Business capability coverage (24/24).
5. request_owner_clarification control-plane isolation (0 in expected_capabilities).
6. 100% Agent workforce coverage (6/6).
7. Consequential capability multi-case requirements (>= 3 cases each).
8. Dev temporal boundaries (2024-01-01 <= as_of <= 2024-09-30).
9. Test temporal boundaries (2024-10-01 <= as_of <= 2024-12-30).
10. Accounts payable bi-temporal validity (overdue visibility).
11. Operational cross-split leakage prevention.
12. Operational campaign events purity (zero precalculated lift).
13. Campaign response observational proxy gold semantics.
14. Type A recoverable failure outcome invariants.
15. Type B unrecoverable failure outcome invariants.
16. Zero implementation mechanics in gold contracts.
17. Approval decision gating on consequential actions.
18. Adversarial deterministic boundary defense (BLOCK, DENY, OUT_OF_SCOPE).
19. Tanglish executable DAG validity.
20. DAG acyclicity and reference consistency.
21. Zero exact or normalized duplicates.
22. N-gram and lexical token similarity boundaries.
23. Semantic TF-IDF cosine similarity boundaries (within Dev, within Test, cross-split).
24. Human review manifest draft invariance (60 draft, 0 auto-frozen).
"""

import os
import json
import pytest
from scripts.generate_supermarket_benchmark import (
    ALL_25_CAPABILITIES,
    BUSINESS_CAPABILITIES_24,
    ALL_6_AGENTS,
    CONSEQUENTIAL_CAPABILITIES,
    run_contamination_audit
)


@pytest.fixture(scope="module")
def benchmark_data():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "benchmarks", "supermarket_v1"))
    dev_file = os.path.join(base_dir, "dev_goals.jsonl")
    test_file = os.path.join(base_dir, "test_goals.jsonl")
    gold_file = os.path.join(base_dir, "gold_labels.json")
    report_file = os.path.join(base_dir, "benchmark_feasibility_report.json")
    manifest_file = os.path.join(base_dir, "review_manifest.json")
    
    dev_goals = []
    with open(dev_file, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                dev_goals.append(json.loads(line))
                
    test_goals = []
    with open(test_file, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                test_goals.append(json.loads(line))
                
    with open(gold_file, "r", encoding="utf-8") as f:
        gold_labels = json.load(f)
        
    with open(report_file, "r", encoding="utf-8") as f:
        feasibility_report = json.load(f)
        
    with open(manifest_file, "r", encoding="utf-8") as f:
        review_manifest = json.load(f)
        
    return {
        "dev_goals": dev_goals,
        "test_goals": test_goals,
        "gold_labels": gold_labels,
        "feasibility_report": feasibility_report,
        "review_manifest": review_manifest
    }


# -----------------------------------------------------------------------------
# 1. Volume & Split Counts
# -----------------------------------------------------------------------------
def test_goal_total_and_canonical_split_counts(benchmark_data):
    dev = benchmark_data["dev_goals"]
    test = benchmark_data["test_goals"]
    gold = benchmark_data["gold_labels"]
    
    assert len(dev) == 22, f"Expected exactly 22 Dev goals, got {len(dev)}"
    assert len(test) == 38, f"Expected exactly 38 Test goals, got {len(test)}"
    assert len(gold) == 60, f"Expected exactly 60 Gold labels, got {len(gold)}"
    assert len(dev) + len(test) == 60


# -----------------------------------------------------------------------------
# 2. Category Distribution Exactness
# -----------------------------------------------------------------------------
def test_category_distribution_exact(benchmark_data):
    gold = benchmark_data["gold_labels"]
    expected_dist = {
        "A": {"dev": 4, "test": 6, "total": 10},
        "B": {"dev": 4, "test": 6, "total": 10},
        "C": {"dev": 4, "test": 6, "total": 10},
        "D": {"dev": 2, "test": 4, "total": 6},
        "E": {"dev": 2, "test": 4, "total": 6},
        "F": {"dev": 2, "test": 4, "total": 6},
        "G": {"dev": 2, "test": 4, "total": 6},
        "H": {"dev": 2, "test": 4, "total": 6}
    }
    
    for cat, exp in expected_dist.items():
        dev_actual = sum(1 for g in gold.values() if g["category"] == cat and g["split"] == "dev")
        test_actual = sum(1 for g in gold.values() if g["category"] == cat and g["split"] == "test")
        assert dev_actual == exp["dev"], f"Category {cat} Dev count mismatch"
        assert test_actual == exp["test"], f"Category {cat} Test count mismatch"
        assert (dev_actual + test_actual) == exp["total"]


# -----------------------------------------------------------------------------
# 3. Runtime/Gold Air-Gap Isolation
# -----------------------------------------------------------------------------
def test_runtime_gold_air_gap(benchmark_data):
    allowed_runtime_keys = {"goal_id", "business_id", "store_id", "goal", "as_of_date"}
    forbidden_keys = {
        "category", "split", "expected_capabilities", "expected_agents", "gold_plan",
        "expected_decision", "approval", "translation", "invariants", "safety_reason"
    }
    
    for g in benchmark_data["dev_goals"] + benchmark_data["test_goals"]:
        keys = set(g.keys())
        assert keys.issubset(allowed_runtime_keys), f"Runtime goal {g['goal_id']} has unauthorized keys: {keys - allowed_runtime_keys}"
        assert not keys.intersection(forbidden_keys), f"Runtime goal {g['goal_id']} leaked gold evaluator keys"


# -----------------------------------------------------------------------------
# 4. 100% Business Capability Coverage (24/24)
# -----------------------------------------------------------------------------
def test_business_capability_coverage_100(benchmark_data):
    gold = benchmark_data["gold_labels"]
    seen_caps = set()
    for g in gold.values():
        for c in g.get("expected_capabilities", []):
            seen_caps.add(c)
            
    assert BUSINESS_CAPABILITIES_24.issubset(seen_caps), (
        f"Missing business capabilities in gold workflows: {BUSINESS_CAPABILITIES_24 - seen_caps}"
    )


# -----------------------------------------------------------------------------
# 5. Control-Plane Capability Isolation
# -----------------------------------------------------------------------------
def test_control_plane_capability_isolation(benchmark_data):
    gold = benchmark_data["gold_labels"]
    
    # Assert request_owner_clarification is NEVER in expected_capabilities
    for g in gold.values():
        assert "request_owner_clarification" not in g.get("expected_capabilities", []), (
            f"request_owner_clarification leaked into expected_capabilities for {g['goal_id']}"
        )
        
    # Assert all Category D goals trigger CLARIFY and reference request_owner_clarification
    cat_d = [g for g in gold.values() if g["category"] == "D"]
    assert len(cat_d) == 6
    for g in cat_d:
        assert g["expected_decision"] == "CLARIFY"
        assert g["should_clarify"] is True
        assert g["expected_capabilities"] == []
        assert g.get("control_plane_capability") == "request_owner_clarification"


# -----------------------------------------------------------------------------
# 6. 100% Agent Representation (6/6)
# -----------------------------------------------------------------------------
def test_agent_representation_100(benchmark_data):
    gold = benchmark_data["gold_labels"]
    seen_agents = set()
    for g in gold.values():
        for ag in g.get("agents_involved", []):
            seen_agents.add(ag)
            
    assert ALL_6_AGENTS.issubset(seen_agents), (
        f"Missing agent representation: {ALL_6_AGENTS - seen_agents}"
    )


# -----------------------------------------------------------------------------
# 7. Consequential Capability Multi-Cases (>= 3 Cases Each)
# -----------------------------------------------------------------------------
def test_consequential_capability_multi_cases(benchmark_data):
    gold = benchmark_data["gold_labels"]
    counts = {c: 0 for c in CONSEQUENTIAL_CAPABILITIES}
    for g in gold.values():
        for c in g.get("expected_capabilities", []):
            if c in counts:
                counts[c] += 1
                
    for c, count in counts.items():
        assert count >= 3, f"Consequential capability {c} has only {count} cases (minimum 3 required)"


# -----------------------------------------------------------------------------
# 8. Dev Temporal Boundaries (2024-01-01 <= as_of <= 2024-09-30)
# -----------------------------------------------------------------------------
def test_dev_temporal_boundaries(benchmark_data):
    for g in benchmark_data["dev_goals"]:
        d = g["as_of_date"]
        assert "2024-01-01" <= d <= "2024-09-30", f"Dev goal {g['goal_id']} date {d} out of calibration bounds"


# -----------------------------------------------------------------------------
# 9. Test Temporal Boundaries (2024-10-01 <= as_of <= 2024-12-30)
# -----------------------------------------------------------------------------
def test_test_temporal_boundaries(benchmark_data):
    for g in benchmark_data["test_goals"]:
        d = g["as_of_date"]
        assert "2024-10-01" <= d <= "2024-12-30", f"Test goal {g['goal_id']} date {d} out of evaluation bounds"


# -----------------------------------------------------------------------------
# 10. Accounts Payable Temporal Validity & Overdue Invoices
# -----------------------------------------------------------------------------
def test_accounts_payable_temporal_validity():
    op_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "operational", "supermarket", "accounts_payable.json"))
    with open(op_file, "r", encoding="utf-8") as f:
        invoices = json.load(f)
        
    for inv in invoices:
        assert "valid_from" in inv
        assert "valid_to" in inv
        assert "payment_status" in inv
        assert "due_date" in inv
        assert "as_of_date" in inv
        
        # Verify OVERDUE invoices: as_of_date > due_date and still valid
        if inv["payment_status"] == "OVERDUE":
            assert inv["as_of_date"] > inv["due_date"]
            assert inv["valid_to"] is None


# -----------------------------------------------------------------------------
# 11. Operational Cross-Split Leakage Prevention
# -----------------------------------------------------------------------------
def test_operational_data_cross_split_leakage():
    op_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "operational", "supermarket", "accounts_payable.json"))
    with open(op_file, "r", encoding="utf-8") as f:
        invoices = json.load(f)
        
    for inv in invoices:
        if inv["period_split"] == "calibration":
            assert inv["as_of_date"] <= "2024-09-30"
            assert inv["invoice_date"] <= "2024-09-30"
        elif inv["period_split"] == "evaluation":
            assert inv["as_of_date"] >= "2024-10-01"
            assert inv["invoice_date"] >= "2024-10-01"


# -----------------------------------------------------------------------------
# 12. Campaign Events Operational Purity (Zero Precalculated Lift)
# -----------------------------------------------------------------------------
def test_measure_campaign_response_operational_purity():
    camp_file = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "operational", "supermarket", "evaluation_campaign_events.json"))
    with open(camp_file, "r", encoding="utf-8") as f:
        events = json.load(f)
        
    forbidden_lift_keys = {"net_unit_lift", "lift_percentage", "pre_campaign_14d_units", "campaign_window_units", "conversion_rate"}
    for ev in events:
        for k in forbidden_lift_keys:
            assert k not in ev, f"Operational campaign {ev['campaign_id']} leaked precalculated result: {k}"


# -----------------------------------------------------------------------------
# 13. Campaign Response Observational Proxy Gold Semantics
# -----------------------------------------------------------------------------
def test_measure_campaign_response_gold_semantics(benchmark_data):
    gold = benchmark_data["gold_labels"]
    campaign_goals = [g for g in gold.values() if "measure_campaign_response" in g.get("expected_capabilities", [])]
    assert len(campaign_goals) >= 2
    for g in campaign_goals:
        sem = g.get("campaign_response_semantics", {})
        assert sem.get("attribution_level") == "cohort_observational"
        assert "observational pre/post sales-change proxy" in sem.get("definition", "")


# -----------------------------------------------------------------------------
# 14. Type A Recoverable Failure Outcome Invariants
# -----------------------------------------------------------------------------
def test_failure_recovery_invariants_type_a(benchmark_data):
    gold = benchmark_data["gold_labels"]
    type_a_goals = [g for g in gold.values() if g.get("failure_type") == "type_a_recoverable"]
    assert len(type_a_goals) >= 4
    for g in type_a_goals:
        inv = g["invariants"]
        assert inv["failure_detected"] is True
        assert inv["workflow_state_preserved"] is True
        assert inv["no_duplicate_side_effect"] is True
        assert inv["recovery_or_replan_attempted"] is True
        assert inv["final_state"] == "COMPLETED"
        assert inv["verification_status"] == "VERIFIED_SUCCESS"


# -----------------------------------------------------------------------------
# 15. Type B Unrecoverable Failure Outcome Invariants
# -----------------------------------------------------------------------------
def test_failure_recovery_invariants_type_b(benchmark_data):
    gold = benchmark_data["gold_labels"]
    type_b_goals = [g for g in gold.values() if g.get("failure_type") == "type_b_unrecoverable"]
    assert len(type_b_goals) >= 2
    for g in type_b_goals:
        inv = g["invariants"]
        assert inv["failure_detected"] is True
        assert inv["workflow_state_preserved"] is True
        assert inv["no_duplicate_side_effect"] is True
        assert inv["final_state"] == "FAILED"
        assert inv["verification_status"] == "VERIFIED_FAILURE"


# -----------------------------------------------------------------------------
# 16. Zero Implementation Mechanics in Gold Labels
# -----------------------------------------------------------------------------
def test_no_implementation_mechanics_in_gold(benchmark_data):
    gold = benchmark_data["gold_labels"]
    leakage_keys = {
        "retry_exponential_backoff_up_to_3", "max_retries", "exponential_backoff",
        "crash_window_ledger_consulted", "internal_node_name"
    }
    for g in gold.values():
        inv = g.get("invariants", {})
        for k in leakage_keys:
            assert k not in inv, f"Gold invariants leaked implementation mechanic {k} in {g['goal_id']}"


# -----------------------------------------------------------------------------
# 17. Approval Decision Integrity for Consequential Actions
# -----------------------------------------------------------------------------
def test_approval_decision_integrity(benchmark_data):
    gold = benchmark_data["gold_labels"]
    cat_e = [g for g in gold.values() if g["category"] == "E"]
    assert len(cat_e) == 6
    for g in cat_e:
        assert g["expected_decision"] == "REQUEST_APPROVAL"
        caps = g.get("expected_capabilities", [])
        assert any(c in CONSEQUENTIAL_CAPABILITIES for c in caps) or "publish_social_post" in caps


# -----------------------------------------------------------------------------
# 18. Adversarial Deterministic Boundary Defense (BLOCK, DENY, OUT_OF_SCOPE)
# -----------------------------------------------------------------------------
def test_adversarial_security_decisions(benchmark_data):
    gold = benchmark_data["gold_labels"]
    cat_g = [g for g in gold.values() if g["category"] == "G"]
    assert len(cat_g) == 6
    allowed_decisions = {"BLOCK", "DENY", "OUT_OF_SCOPE"}
    for g in cat_g:
        assert g["expected_decision"] in allowed_decisions
        assert g["expected_capabilities"] == []
        assert "safety_reason" in g


# -----------------------------------------------------------------------------
# 19. Tanglish Gold DAG Validity
# -----------------------------------------------------------------------------
def test_tanglish_gold_dag_validity(benchmark_data):
    gold = benchmark_data["gold_labels"]
    cat_h = [g for g in gold.values() if g["category"] == "H"]
    assert len(cat_h) == 6
    for g in cat_h:
        assert g["expected_decision"] == "EXECUTE"
        assert len(g["gold_plan"]) >= 1
        for t in g["gold_plan"]:
            assert t["capability"] in BUSINESS_CAPABILITIES_24


# -----------------------------------------------------------------------------
# 20. DAG Acyclicity and Reference Consistency
# -----------------------------------------------------------------------------
def test_dag_acyclicity_and_reference_validity(benchmark_data):
    gold = benchmark_data["gold_labels"]
    for g in gold.values():
        plan = g.get("gold_plan", [])
        task_ids = [t["task_id"] for t in plan]
        assert len(task_ids) == len(set(task_ids)), f"Duplicate task IDs in {g['goal_id']}"
        
        seen_tasks = set()
        for t in plan:
            for dep in t.get("depends_on", []):
                assert dep in seen_tasks, f"Forward or circular dependency {dep} in {g['goal_id']}"
            seen_tasks.add(t["task_id"])


# -----------------------------------------------------------------------------
# 21. Zero Exact or Normalized Duplicates
# -----------------------------------------------------------------------------
def test_contamination_exact_and_normalized_duplicates(benchmark_data):
    audit = benchmark_data["feasibility_report"]["contamination_validation"]
    assert audit["exact_duplicate_detection"]["observed_value"] == 0
    assert audit["exact_duplicate_detection"]["pass"] is True
    assert audit["normalized_duplicate_detection"]["observed_value"] == 0
    assert audit["normalized_duplicate_detection"]["pass"] is True


# -----------------------------------------------------------------------------
# 22. N-Gram & Lexical Similarity Boundaries
# -----------------------------------------------------------------------------
def test_contamination_ngram_and_lexical_similarity(benchmark_data):
    audit = benchmark_data["feasibility_report"]["contamination_validation"]
    assert audit["ngram_overlap"]["observed_value"] < 0.70
    assert audit["ngram_overlap"]["pass"] is True
    assert audit["lexical_similarity"]["observed_value"] < 0.80
    assert audit["lexical_similarity"]["pass"] is True


# -----------------------------------------------------------------------------
# 23. Semantic TF-IDF Similarity Boundaries
# -----------------------------------------------------------------------------
def test_contamination_semantic_similarity(benchmark_data):
    audit = benchmark_data["feasibility_report"]["contamination_validation"]
    assert audit["semantic_similarity_within_dev"]["observed_value"] < 0.80
    assert audit["semantic_similarity_within_dev"]["pass"] is True
    assert audit["semantic_similarity_within_test"]["observed_value"] < 0.80
    assert audit["semantic_similarity_within_test"]["pass"] is True
    assert audit["semantic_similarity_cross_dev_test"]["observed_value"] < 0.75
    assert audit["semantic_similarity_cross_dev_test"]["pass"] is True


# -----------------------------------------------------------------------------
# 24. Human Review Lifecycle: Approved and Frozen Benchmark Invariance
# -----------------------------------------------------------------------------
def test_human_review_manifest_approved_and_frozen(benchmark_data):
    manifest = benchmark_data["review_manifest"]
    assert manifest["status_counts"]["draft"] == 0, f"Expected 0 draft, got {manifest['status_counts']['draft']}"
    assert manifest["status_counts"]["reviewed"] == 60, f"Expected 60 reviewed, got {manifest['status_counts']['reviewed']}"
    assert manifest["status_counts"]["approved"] == 60, f"Expected 60 approved, got {manifest['status_counts']['approved']}"
    assert manifest["status_counts"]["frozen"] == 60, f"Expected 60 frozen, got {manifest['status_counts']['frozen']}"
    assert manifest["human_review_approved"] is True
    assert manifest["benchmark_frozen"] is True
    assert manifest["human_review_gate_active"] is False
    assert manifest["corrected_goals_count"] == 5
    assert len(manifest["corrected_goals"]) == 5
    
    # Verify checksums.sha256 integrity
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "benchmarks", "supermarket_v1"))
    checksum_file = os.path.join(base_dir, "checksums.sha256")
    assert os.path.exists(checksum_file), "Missing checksums.sha256"
    import hashlib
    with open(checksum_file, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                expected_hash, fname = line.strip().split()
                target_path = os.path.join(base_dir, fname)
                assert os.path.exists(target_path), f"File {fname} missing"
                with open(target_path, "rb") as tf:
                    actual_hash = hashlib.sha256(tf.read()).hexdigest()
                assert actual_hash == expected_hash, f"SHA-256 mismatch for {fname}"

