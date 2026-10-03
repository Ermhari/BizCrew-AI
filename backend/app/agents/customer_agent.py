from backend.app.agents.base_agent import BaseAgent

class CustomerAgent(BaseAgent):
    def __init__(self, tool_runner=None):
        super().__init__(agent_id="customer_agent", name="Customer Agent", tool_runner=tool_runner)
