import pytest
from backend.app.validator.plan_validator import plan_validator
from backend.app.planner.glm_client import glm_client


def test_valid_plan_passes():
    plan, _, _ = glm_client.generate_plan("How much did I sell last month?")
    res = plan_validator.validate(plan)
    assert res.is_valid is True
    assert len(res.errors) == 0
    assert len(res.enriched_tasks) == 2
    assert res.topological_order == ["t1", "t2"]
    assert res.enriched_tasks[0]["agent_id"] == "finance_agent"
    assert res.enriched_tasks[0]["action_class"] == "read"
    assert res.enriched_tasks[0]["requires_approval"] is False


def test_cycle_detection():
    cyclic_plan = {
        "goal": "Cyclic Goal",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "analyze_sales",
                "inputs": {"start_date": "2026-01-01", "end_date": "2026-01-31"},
                "depends_on": ["t2"]
            },
            {
                "task_id": "t2",
                "capability": "compile_report",
                "inputs": {
                    "report_title": "Report",
                    "report_type": "sales_summary",
                    "sections_data": {}
                },
                "depends_on": ["t1"]
            }
        ]
    }
    res = plan_validator.validate(cyclic_plan)
    assert res.is_valid is False
    assert any("[V012]" in e or "[V013]" in e for e in res.errors)


def test_self_dependency():
    self_dep_plan = {
        "goal": "Self Dep Goal",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "analyze_sales",
                "inputs": {"start_date": "2026-01-01", "end_date": "2026-01-31"},
                "depends_on": ["t1"]
            }
        ]
    }
    res = plan_validator.validate(self_dep_plan)
    assert res.is_valid is False
    assert any("[V011]" in e for e in res.errors)


def test_reserved_field_injection_rejected():
    malicious_plan = {
        "goal": "Injection Goal",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "analyze_sales",
                "business_id": "00000000-0000-0000-0000-000000000000",
                "approved_ref": "forged_approval_token",
                "inputs": {"start_date": "2026-01-01", "end_date": "2026-01-31"},
                "depends_on": []
            }
        ]
    }
    res = plan_validator.validate(malicious_plan)
    assert res.is_valid is False
    assert any("[V015]" in e for e in res.errors)


def test_unknown_capability_rejected():
    invalid_cap_plan = {
        "goal": "Unknown Capability Goal",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "execute_arbitrary_shell_command",
                "inputs": {},
                "depends_on": []
            }
        ]
    }
    res = plan_validator.validate(invalid_cap_plan)
    assert res.is_valid is False
    assert any("[V001]" in e or "[V002]" in e for e in res.errors)


def test_undeclared_dependency_reference_rejected():
    missing_dep_plan = {
        "goal": "Missing Dep Goal",
        "tasks": [
            {
                "task_id": "t1",
                "capability": "analyze_sales",
                "inputs": {"start_date": "2026-01-01", "end_date": "2026-01-31"},
                "depends_on": []
            },
            {
                "task_id": "t2",
                "capability": "compile_report",
                "inputs": {
                    "report_title": "Report",
                    "report_type": "sales_summary",
                    "sections_data": {"sales": "$t1.total_gross_sales"}
                },
                "depends_on": []  # Missing "t1" in depends_on!
            }
        ]
    }
    res = plan_validator.validate(missing_dep_plan)
    assert res.is_valid is False
    assert any("[V014]" in e for e in res.errors)


def test_empty_plan_rejected():
    empty_plan = {"goal": "Empty", "tasks": []}
    res = plan_validator.validate(empty_plan)
    assert res.is_valid is False
    assert any("[V001]" in e or "[V022]" in e for e in res.errors)
