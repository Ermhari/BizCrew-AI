from backend.app.agents.base_agent import BaseAgent

class MarketingAgent(BaseAgent):
    def __init__(self, tool_runner=None):
        super().__init__(agent_id="marketing_agent", name="Marketing Agent", tool_runner=tool_runner)
