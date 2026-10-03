from dataclasses import dataclass
from typing import Union, Optional
from uuid import UUID, NAMESPACE_DNS, uuid4, uuid5


@dataclass(frozen=True)
class TenantContext:
    """Immutable tenant context loaded strictly from authenticated operator session.
    
    CRITICAL SECURITY RULE:
    business_id is NEVER accepted from LLM output or untrusted JSON payloads.
    """
    business_id: UUID
    user_id: UUID
    user_email: str = "operator@bizcrew.local"
    tenant_role: str = "owner"

    def __init__(
        self,
        business_id: Union[UUID, str],
        user_id: Optional[Union[UUID, str]] = None,
        user_email: str = "operator@bizcrew.local",
        tenant_role: str = "owner"
    ):
        if isinstance(business_id, str):
            try:
                b_id = UUID(business_id)
            except ValueError:
                b_id = uuid5(NAMESPACE_DNS, business_id)
        elif isinstance(business_id, UUID):
            b_id = business_id
        else:
            raise ValueError(f"business_id must be a UUID or string, got {type(business_id)}")

        if user_id is None:
            u_id = uuid4()
        elif isinstance(user_id, str):
            try:
                u_id = UUID(user_id)
            except ValueError:
                u_id = uuid5(NAMESPACE_DNS, user_id)
        elif isinstance(user_id, UUID):
            u_id = user_id
        else:
            raise ValueError(f"user_id must be a UUID or string, got {type(user_id)}")

        object.__setattr__(self, "business_id", b_id)
        object.__setattr__(self, "user_id", u_id)
        object.__setattr__(self, "user_email", user_email)
        object.__setattr__(self, "tenant_role", tenant_role)
