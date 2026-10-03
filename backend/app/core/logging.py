import logging
import re
import sys
from typing import Any, Dict
from backend.app.core.config import settings

# Regex patterns for PII detection
EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_REGEX = re.compile(r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}")


def mask_pii(text: str) -> str:
    """Mask sensitive PII such as email addresses and phone numbers."""
    if not isinstance(text, str):
        return text
    masked = EMAIL_REGEX.sub("[EMAIL_MASKED]", text)
    masked = PHONE_REGEX.sub("[PHONE_MASKED]", masked)
    return masked


class StructuredFormatter(logging.Formatter):
    """Custom logging formatter outputting clean, PII-masked logs."""

    def format(self, record: logging.LogRecord) -> str:
        orig_msg = record.getMessage()
        masked_msg = mask_pii(orig_msg)
        
        workflow_id = getattr(record, "workflow_id", "-")
        task_id = getattr(record, "task_id", "-")
        business_id = getattr(record, "business_id", "-")

        log_line = (
            f"[{self.formatTime(record, self.datefmt)}] "
            f"[{record.levelname}] "
            f"[biz:{business_id} wf:{workflow_id} task:{task_id}] "
            f"{record.name}: {masked_msg}"
        )
        if record.exc_info:
            log_line += "\n" + self.formatException(record.exc_info)
        return log_line


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(StructuredFormatter())
        logger.addHandler(handler)
        logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
    return logger
