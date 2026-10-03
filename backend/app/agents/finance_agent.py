from backend.app.agents.base_agent import BaseAgent

class FinanceAgent(BaseAgent):
    def __init__(self, tool_runner=None):
        super().__init__(agent_id="finance_agent", name="Finance Agent", tool_runner=tool_runner)
