from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from backend.app.core.tenant import TenantContext
from backend.app.tools.tool_runner import ToolRunner, get_tool_runner
from backend.app.registries.registry_engine import get_registry_engine
from backend.app.core.logging import get_logger

logger = get_logger("BaseAgent")


class AgentExecutionError(Exception):
    def __init__(self, message: str, agent_id: str, capability: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.agent_id = agent_id
        self.capability = capability
        self.details = details or {}


class BaseAgent(ABC):
    def __init__(self, agent_id: str, name: str, tool_runner: Optional[ToolRunner] = None):
        self.agent_id = agent_id
        self.name = name
        self.tool_runner = tool_runner or get_tool_runner()
        self.registry = get_registry_engine()

    def execute(
        self,
        capability: str,
        inputs: Dict[str, Any],
        tool_name: str,
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Session
    ) -> Dict[str, Any]:
        """
        Executes an assigned capability using the strictly assigned tool.
        Ensures agent ownership and tool authorization according to registry.
        """
        # Validate that this capability belongs to this agent
        expected_agent = self.registry.resolve_agent_for_capability(capability)
        if expected_agent != self.agent_id:
            raise AgentExecutionError(
                f"Capability '{capability}' is assigned to '{expected_agent}', not '{self.agent_id}'",
                agent_id=self.agent_id,
                capability=capability
            )

        # Validate that the requested tool is allowed for this capability
        allowed_tools = self.registry.resolve_tools_for_capability(capability)
        if tool_name not in allowed_tools:
            raise AgentExecutionError(
                f"Tool '{tool_name}' is not authorized for capability '{capability}'. Allowed: {allowed_tools}",
                agent_id=self.agent_id,
                capability=capability
            )

        logger.info(
            f"Agent '{self.agent_id}' executing capability '{capability}' via tool '{tool_name}'",
            extra={
                "workflow_id": workflow_id,
                "task_id": task_id,
                "business_id": str(tenant_context.business_id)
            }
        )

        # Dispatch execution to tool via tool_runner
        try:
            result = self.tool_runner.execute_tool(
                tool_id=tool_name,
                params=inputs,
                tenant_context=tenant_context,
                task_id=task_id,
                workflow_id=workflow_id,
                db_session=db_session
            )
            return result
        except Exception as e:
            logger.error(
                f"Execution failed in agent '{self.agent_id}' for capability '{capability}': {str(e)}",
                extra={
                    "workflow_id": workflow_id,
                    "task_id": task_id,
                    "business_id": str(tenant_context.business_id)
                }
            )
            raise

