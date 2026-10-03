from backend.app.agents.base_agent import BaseAgent

class InventoryAgent(BaseAgent):
    def __init__(self, tool_runner=None):
        super().__init__(agent_id="inventory_agent", name="Inventory Agent", tool_runner=tool_runner)
