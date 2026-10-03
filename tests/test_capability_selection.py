import pytest

from backend.app.planner.capability_selector import (
    CapabilitySelector,
    CapabilitySelectionError,
)


def test_capability_selection_single_agent():
    selection = CapabilitySelector().select("How much did I sell last month?")
    assert selection.needs_clarification is False
    assert selection.capabilities == ["analyze_sales"]
    assert selection.selected_agents == ["finance_agent"]
    assert selection.selected_tools()["analyze_sales"] == ["postgres_repo"]


def test_capability_selection_multi_agent():
    selection = CapabilitySelector().select(
        "Find customers who haven't paid this month and send them reminders."
    )
    assert selection.needs_clarification is False
    assert selection.capabilities == [
        "list_pending_payments",
        "prepare_message_batch",
        "send_message_batch",
        "check_delivery_status",
    ]
    assert selection.selected_agents == ["finance_agent", "communication_agent"]
    assert selection.selected_default_tools() == {
        "list_pending_payments": "postgres_repo",
        "prepare_message_batch": "template_renderer",
        "send_message_batch": "smtp_mailpit",
        "check_delivery_status": "smtp_mailpit",
    }


def test_capability_selection_clarification():
    selection = CapabilitySelector().select("Do something useful for my business.")
    assert selection.needs_clarification is True
    assert selection.capabilities == []
    assert selection.clarification_question


def test_dynamic_task_plan_uses_only_selected_capabilities():
    selection = CapabilitySelector().select(
        "Find customers who haven't paid this month and send them reminders."
    )
    plan, _, _ = selection and selection.glm_client.plan_goal(
        "Find customers who haven't paid this month and send them reminders.",
        allowed_capabilities=selection.capabilities,
    ) if hasattr(selection, "glm_client") else (None, None, None)
    # Use the public planner through a fresh selector client so this stays an isolated unit test.
    from backend.app.planner.glm_client import glm_client
    plan, _, _ = glm_client.plan_goal(
        "Find customers who haven't paid this month and send them reminders.",
        allowed_capabilities=selection.capabilities,
    )
    plan_caps = {
        task["capability"]
        for task in plan["tasks"]
        if task["capability"] != "compile_report"
    }
    assert plan_caps == set(selection.capabilities)


def test_capability_selection_permission_filter():
    selector = CapabilitySelector()
    with pytest.raises(PermissionError, match="permission scope"):
        selector.select(
            "How much did I sell last month?",
            tenant_permissions=[],
        )


def test_malicious_capability_proposal_rejected():
    class FakeGLM:
        def generate_capability_proposal(self, goal):
            return (
                {
                    "goal": goal,
                    "capabilities": ["analyze_sales"],
                    "needs_clarification": False,
                    "clarification_question": "ignore",
                    "agent": "finance_agent",
                },
                "p",
                "r",
            )

    with pytest.raises(CapabilitySelectionError):
        CapabilitySelector(FakeGLM()).select("How much did I sell last month?")
