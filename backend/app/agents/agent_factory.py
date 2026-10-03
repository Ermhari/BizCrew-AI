from typing import Dict
from backend.app.agents.base_agent import BaseAgent
from backend.app.agents.finance_agent import FinanceAgent
from backend.app.agents.customer_agent import CustomerAgent
from backend.app.agents.inventory_agent import InventoryAgent
from backend.app.agents.marketing_agent import MarketingAgent
from backend.app.agents.communication_agent import CommunicationAgent
from backend.app.agents.orchestrator_agent import OrchestratorAgent

_AGENTS: Dict[str, BaseAgent] = {}

def get_agent(agent_id: str) -> BaseAgent:
    global _AGENTS
    if not _AGENTS:
        _AGENTS = {
            "orchestrator": OrchestratorAgent(),
            "finance_agent": FinanceAgent(),
            "customer_agent": CustomerAgent(),
            "inventory_agent": InventoryAgent(),
            "marketing_agent": MarketingAgent(),
            "communication_agent": CommunicationAgent(),
        }
    if agent_id not in _AGENTS:
        raise ValueError(f"Unknown agent_id: '{agent_id}'")
    return _AGENTS[agent_id]
