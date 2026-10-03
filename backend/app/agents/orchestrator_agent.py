from backend.app.agents.base_agent import BaseAgent

class OrchestratorAgent(BaseAgent):
    def __init__(self, tool_runner=None):
        super().__init__(agent_id="orchestrator", name="Orchestrator Control Agent", tool_runner=tool_runner)
