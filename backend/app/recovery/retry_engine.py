import time
from typing import Dict, Any, Optional
from backend.app.core.logging import get_logger

logger = get_logger("RetryEngine")


class RetryBudgetExceeded(Exception):
    pass


class RetryEngine:
    MAX_TRANSIENT_RETRIES = 3
    MAX_SCHEMA_RETRIES = 2
    MAX_WORKFLOW_TOTAL_RETRIES = 10

    @staticmethod
    def categorize_error(error: Exception) -> str:
        """Categorize an execution failure into retry-policy categories."""
        err_msg = str(error).lower()
        if any(term in err_msg for term in ["timeout", "429", "connection", "rate_limit", "temporary", "service_unavailable"]):
            return "transient"
        elif any(term in err_msg for term in ["schema", "validation", "pydantic", "missing key", "parse"]):
            return "schema"
        elif any(term in err_msg for term in ["approval", "permission", "unauthorized", "cross-tenant", "security"]):
            return "security"
        else:
            return "fatal"

    @classmethod
    def can_retry(
        cls,
        category: str,
        current_retries: int,
        workflow_total_retries: int = 0
    ) -> bool:
        if workflow_total_retries >= cls.MAX_WORKFLOW_TOTAL_RETRIES:
            logger.warning(f"Workflow retry budget exhausted ({workflow_total_retries} total retries).")
            return False

        if category == "transient":
            return current_retries < cls.MAX_TRANSIENT_RETRIES
        elif category == "schema":
            return current_retries < cls.MAX_SCHEMA_RETRIES
        else:
            return False

    @staticmethod
    def apply_backoff(attempt: int, base_seconds: float = 0.05):
        """Calculates and applies exponential backoff for bounded retries."""
        sleep_time = base_seconds * (2 ** attempt)
        time.sleep(sleep_time)
