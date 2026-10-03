import pytest
from backend.app.planner.glm_client import glm_client


def test_planner_slice_a():
    plan, p_hash, r_hash = glm_client.generate_plan("How much did I sell last month?")
    assert "goal" in plan
    assert "tasks" in plan
    assert len(plan["tasks"]) == 2
    assert plan["tasks"][0]["capability"] == "analyze_sales"
    assert plan["tasks"][1]["capability"] == "compile_report"

    # Strict contract: no forbidden fields
    for t in plan["tasks"]:
        assert "business_id" not in t
        assert "agent" not in t
        assert "tool" not in t
        assert "action_class" not in t
        assert "requires_approval" not in t
        assert "approved_ref" not in t


def test_planner_slice_b():
    plan, p_hash, r_hash = glm_client.generate_plan("Win back customers who haven't purchased recently.")
    assert "goal" in plan
    assert len(plan["tasks"]) == 5
    caps = [t["capability"] for t in plan["tasks"]]
    assert caps == [
        "detect_inactive_customers",
        "create_offer",
        "prepare_message_batch",
        "send_message_batch",
        "compile_report"
    ]
    assert p_hash is not None
    assert r_hash is not None
