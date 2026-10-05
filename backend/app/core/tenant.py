from dataclasses import dataclass
from typing import Union, Optional, List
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
    permissions: Optional[List[str]] = None

    def __init__(
        self,
        business_id: Union[UUID, str],
        user_id: Optional[Union[UUID, str]] = None,
        user_email: str = "operator@bizcrew.local",
        tenant_role: str = "owner",
        permissions: Optional[List[str]] = None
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
        object.__setattr__(self, "permissions", list(permissions) if permissions is not None else None)

    def get_permissions(self) -> List[str]:
        """Returns effective permissions. If permissions is None and role is owner, returns ['*']."""
        if self.permissions is not None:
            return list(self.permissions)
        if self.tenant_role == "owner":
            return ["*"]
        return []

    def has_permission(self, scope: str) -> bool:
        """Evaluates whether the tenant has access to a specific data scope."""
        perms = self.get_permissions()
        return "*" in perms or scope in perms

    def check_data_scopes(self, required_scopes: List[str]) -> List[str]:
        """Returns any missing permission scopes from required_scopes."""
        missing = []
        for scope in required_scopes:
            if not self.has_permission(scope):
                missing.append(scope)
        return missing
