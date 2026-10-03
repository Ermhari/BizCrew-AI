from backend.app.agents.base_agent import BaseAgent

class CommunicationAgent(BaseAgent):
    def __init__(self, tool_runner=None):
        super().__init__(agent_id="communication_agent", name="Communication Agent", tool_runner=tool_runner)
