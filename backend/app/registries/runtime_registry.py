"""Runtime registry extension for BizCrew AI Phase 1.

Registers Voice Agent as the 7th platform agent in the live runtime without
modifying the frozen research evaluation registry (backend/app/registries/registry_engine.py).
All 25 canonical business capabilities and existing worker agent ownership remain identical.
"""
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from backend.app.registries.registry_engine import (
    RegistryEngine,
    AgentDefinition,
    CapabilityDefinition,
    ToolDefinition,
    get_registry_engine as get_frozen_registry_engine
)
from backend.app.core.logging import get_logger

logger = get_logger("RuntimeRegistry")

VOICE_AGENT_DEFINITION = AgentDefinition(
    agent_id="voice_agent",
    name="Voice Agent",
    description="Conversational voice agent managing speech interaction, Chennai Thanglish/Tamil understanding, application Q&A, and delegating goals to the deterministic orchestrator.",
    layer="conversation_agent",
    capabilities=[],  # Zero business capabilities; delegates strictly via the Orchestrator
    registry_version="1.0.0"
)


class RuntimeRegistryEngine(RegistryEngine):
    """Runtime extended platform registry engine exposing the 7th Voice Agent.
    
    In the live application, exposes 7 registered agents:
      1. orchestrator (Control plane)
      2. customer_agent (Worker)
      3. finance_agent (Worker)
      4. inventory_agent (Worker)
      5. marketing_agent (Worker)
      6. communication_agent (Worker)
      7. voice_agent (Conversation layer)
    
    Preserves all 25 capabilities, action classes, and tool mappings byte-for-byte.
    """

    def __init__(self, db: Optional[Session] = None):
        super().__init__(db=db)
        self.register_voice_agent()

    def register_voice_agent(self) -> None:
        """Registers the 7th Voice Agent into the runtime agent map."""
        self._agents["voice_agent"] = VOICE_AGENT_DEFINITION
        logger.debug("Registered Voice Agent as Agent 7 in runtime registry.")

    def list_agents(self) -> List[str]:
        """Returns all 7 registered agents in the live runtime."""
        return sorted(list(self._agents.keys()))

    def get_agent(self, agent_id: str) -> Optional[AgentDefinition]:
        """Resolves agent definition by ID."""
        return self._agents.get(agent_id)


_runtime_registry_instance: Optional[RuntimeRegistryEngine] = None


def get_runtime_registry() -> RuntimeRegistryEngine:
    """Singleton accessor for the 7-agent live runtime registry."""
    global _runtime_registry_instance
    if _runtime_registry_instance is None:
        _runtime_registry_instance = RuntimeRegistryEngine()
    return _runtime_registry_instance


runtime_registry = get_runtime_registry()
