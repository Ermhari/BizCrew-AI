from typing import Dict, Any, Optional
from backend.app.tools.base import BaseTool, ToolExecutionError
from backend.app.tools.all_tools import (
    PostgresRepoTool, CostCalculatorTool, MovingAverageTool,
    LLMGenerateTool, TemplateRendererTool, ReportBuilderTool,
    UIPromptTool, SupplierSimulatorTool, SMTPMailpitTool,
    WhatsAppSimulatorTool, MetaSimulatorTool, CSVParserTool
)
from backend.app.core.tenant import TenantContext
from backend.app.core.logging import get_logger

logger = get_logger("ToolRunner")


class ToolRunner:
    """Central registry and dispatcher for all tool adapters."""

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {
            "postgres_repo": PostgresRepoTool(),
            "cost_calculator": CostCalculatorTool(),
            "moving_average": MovingAverageTool(),
            "llm_generate": LLMGenerateTool(),
            "template_renderer": TemplateRendererTool(),
            "report_builder": ReportBuilderTool(),
            "ui_prompt": UIPromptTool(),
            "supplier_api": SupplierSimulatorTool(),  # Uses simulator adapter interface in MVP
            "supplier_simulator": SupplierSimulatorTool(),
            "smtp_mailpit": SMTPMailpitTool(),
            "whatsapp_simulator": WhatsAppSimulatorTool(),
            "meta_simulator": MetaSimulatorTool(),
            "csv_parser": CSVParserTool()
        }

    def get_tool(self, tool_id: str) -> BaseTool:
        if tool_id not in self._tools:
            raise KeyError(f"Tool '{tool_id}' not found in ToolRunner registry.")
        return self._tools[tool_id]

    def inject_failure(self, tool_id: str, failure_type: Optional[str]):
        tool = self.get_tool(tool_id)
        tool.inject_failure(failure_type)

    def execute_tool(
        self,
        tool_id: str,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        tool = self.get_tool(tool_id)
        logger.info(f"Executing tool '{tool_id}' for task '{task_id}'")
        return tool.execute(params, tenant_context, task_id, workflow_id, db_session)


tool_runner = ToolRunner()

def get_tool_runner() -> ToolRunner:
    return tool_runner

