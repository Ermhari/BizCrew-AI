from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from backend.app.core.tenant import TenantContext
from backend.app.core.logging import get_logger

logger = get_logger("BaseTool")


class ToolExecutionError(Exception):
    def __init__(self, message: str, category: str = "general_error", is_transient: bool = False):
        super().__init__(message)
        self.category = category
        self.is_transient = is_transient


class BaseTool(ABC):
    """Abstract base class for all execution tools in BizCrew AI."""

    tool_id: str
    connector_type: str
    is_simulated: bool = False
    supports_failure_injection: bool = False

    def __init__(self):
        # Failure injection mode for testing: None, "timeout", "429", "schema_error", "tool_unavailable", "silent_failure"
        self._injected_failure: Optional[str] = None

    def inject_failure(self, failure_type: Optional[str]):
        """Configures controlled failure injection on simulated/test adapters."""
        self._injected_failure = failure_type

    def _check_injected_failure(self) -> Optional[Dict[str, Any]]:
        """Triggers controlled failure if configured."""
        if not self._injected_failure:
            return None
        f_type = self._injected_failure
        if f_type == "timeout":
            raise ToolExecutionError("Simulated connection timeout (HTTP 504)", category="timeout", is_transient=True)
        elif f_type in ("429", "rate_limit"):
            raise ToolExecutionError("Simulated rate limit exceeded (HTTP 429)", category="rate_limit", is_transient=True)
        elif f_type in ("503", "service_unavailable"):
            raise ToolExecutionError("Simulated service unavailable (HTTP 503)", category="service_unavailable", is_transient=True)
        elif f_type in ("auth_failure", "401", "403", "permanent_auth"):
            raise ToolExecutionError("Simulated authentication/authorization failure (HTTP 401)", category="permanent_auth", is_transient=False)
        elif f_type == "schema_error":
            raise ToolExecutionError("Simulated schema error: missing required fields", category="schema", is_transient=False)
        elif f_type == "tool_unavailable":
            raise ToolExecutionError("Simulated tool unavailable / connection refused", category="tool_unavailable", is_transient=False)
        elif f_type == "silent_failure":
            return {"status": "SILENT_FAILURE", "corrupted": True}
        else:
            raise ToolExecutionError(f"Simulated injected fault: {f_type}", category="injected_fault", is_transient=False)
        return None


    @abstractmethod
    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        """Executes the tool with validated parameters and tenant context."""
        pass
