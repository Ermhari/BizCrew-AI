import json
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Any

from jsonschema import Draft7Validator

from backend.app.planner.glm_client import GLMClient
from backend.app.registries.registry_engine import get_registry_engine


class CapabilitySelectionError(ValueError):
    """Raised when the untrusted capability proposal cannot be accepted."""


@dataclass(frozen=True)
class CapabilitySelection:
    goal: str
    capabilities: List[str]
    needs_clarification: bool
    clarification_question: Optional[str]
    prompt_hash: str
    response_hash: str

    @property
    def selected_agents(self) -> List[str]:
        """Resolve unique agent owners deterministically, preserving first-use order."""
        registry = get_registry_engine()
        seen = set()
        agents: List[str] = []
        for capability in self.capabilities:
            agent_id = registry.resolve_agent_for_capability(capability)
            if agent_id not in seen:
                seen.add(agent_id)
                agents.append(agent_id)
        return agents

    def selected_tools(self, tenant_permissions: Optional[List[str]] = None) -> Dict[str, List[str]]:
        """Resolve active registered tools after capability-scope permission filtering."""
        registry = get_registry_engine()
        selected: Dict[str, List[str]] = {}
        for capability in self.capabilities:
            cap_def = registry.resolve_capability(capability)
            if tenant_permissions is not None and "*" not in tenant_permissions:
                missing = [scope for scope in cap_def.data_scopes if scope not in tenant_permissions]
                if missing:
                    raise PermissionError(
                        f"Tenant lacks required permission scope(s) {missing} for capability '{capability}'."
                    )
            selected[capability] = registry.resolve_active_tools_for_capability(capability)
        return selected

    def selected_default_tools(self) -> Dict[str, str]:
        """Select one authoritative tool per capability using registry order."""
        registry = get_registry_engine()
        return {
            capability: registry.select_default_tool_for_capability(capability)
            for capability in self.capabilities
        }


class CapabilitySelector:
    """Turns a natural-language goal into a constrained capability proposal.

    The LLM only proposes capabilities. Agent and tool selection remain
    deterministic registry operations outside the model.
    """

    CONTROL_CAPABILITIES = {"request_owner_clarification", "compile_report"}

    def __init__(self, glm_client: Optional[GLMClient] = None):
        self.glm_client = glm_client or GLMClient()
        schema_path = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "..", "..", "..", "schemas", "plans",
                "capability_selection_contract.schema.json",
            )
        )
        with open(schema_path, "r", encoding="utf-8") as handle:
            self.schema = json.load(handle)
        self.validator = Draft7Validator(self.schema)

    def select(
        self,
        goal: str,
        tenant_permissions: Optional[List[str]] = None,
    ) -> CapabilitySelection:
        proposal, prompt_hash, response_hash = self.glm_client.generate_capability_proposal(goal)
        self._validate_proposal(proposal, goal)

        capabilities = list(proposal["capabilities"])
        registry = get_registry_engine()

        # Deterministic registry resolution is the authority for ownership/tools.
        for capability in capabilities:
            registry.resolve_capability(capability)

        selection = CapabilitySelection(
            goal=proposal["goal"],
            capabilities=capabilities,
            needs_clarification=bool(proposal["needs_clarification"]),
            clarification_question=proposal.get("clarification_question"),
            prompt_hash=prompt_hash,
            response_hash=response_hash,
        )

        # Permission filtering is checked after registry resolution and never by the LLM.
        selection.selected_tools(tenant_permissions)
        return selection

    def _validate_proposal(self, proposal: Any, original_goal: str) -> None:
        errors = sorted(self.validator.iter_errors(proposal), key=lambda err: list(err.path))
        if errors:
            messages = "; ".join(err.message for err in errors)
            raise CapabilitySelectionError(
                f"Capability proposal failed schema validation: {messages}"
            )

        if proposal["goal"].strip() == "":
            raise CapabilitySelectionError("Capability proposal contains an empty goal.")

        capabilities = proposal["capabilities"]
        invalid_control = self.CONTROL_CAPABILITIES.intersection(capabilities)
        if invalid_control:
            raise CapabilitySelectionError(
                "Control-plane capabilities cannot be proposed as business capabilities: "
                f"{sorted(invalid_control)}"
            )

        if proposal["needs_clarification"]:
            if capabilities:
                raise CapabilitySelectionError(
                    "A clarification proposal must not contain executable business capabilities."
                )
            if not proposal.get("clarification_question"):
                raise CapabilitySelectionError(
                    "Clarification was requested without a clarification question."
                )
            return

        if not capabilities:
            raise CapabilitySelectionError(
                f"No capabilities selected for goal: {original_goal!r}"
            )

        if proposal.get("clarification_question") is not None:
            raise CapabilitySelectionError(
                "clarification_question must be null when needs_clarification is false."
            )


capability_selector = CapabilitySelector()
