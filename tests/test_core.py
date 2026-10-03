import uuid
import pytest
from backend.app.core.config import settings
from backend.app.core.logging import mask_pii, get_logger
from backend.app.core.tenant import TenantContext


def test_settings_loaded():
    assert settings.APP_PORT == 8000
    assert settings.MAX_VALIDATION_ATTEMPTS == 2
    assert settings.MAX_TASK_RETRIES == 3
    assert settings.MAX_WORKFLOW_REPLANS == 1


def test_pii_masking():
    raw = "Customer email is john.doe@example.com and phone is 555-123-4567"
    masked = mask_pii(raw)
    assert "john.doe@example.com" not in masked
    assert "[EMAIL_MASKED]" in masked
    assert "555-123-4567" not in masked
    assert "[PHONE_MASKED]" in masked


def test_tenant_context_immutability():
    biz_id = uuid.uuid4()
    usr_id = uuid.uuid4()
    ctx = TenantContext(business_id=biz_id, user_id=usr_id, user_email="owner@store.local")
    assert ctx.business_id == biz_id
    assert ctx.tenant_role == "owner"

    with pytest.raises(Exception):
        ctx.business_id = uuid.uuid4()  # Frozen dataclass must reject mutation
