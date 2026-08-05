"""
Shared utilities for extracting authenticated context in service layer.
Phase 3.3 Production Hardening — tenant and user context access.
"""
from src.shared.auth.tenant import TenantContext, UserContext


class TenantContextError(RuntimeError):
    """Raised when TenantContext is required but not initialized."""
    def __init__(self):
        super().__init__(
            "TenantContext is not initialized. Ensure require_auth middleware has run "
            "before calling this service, or initialize TenantContext explicitly in "
            "background workers from the event payload."
        )


def get_tenant_id_or_raise() -> str:
    """
    Returns the current tenant ID or raises TenantContextError.
    Use in service layer instead of TenantContext.get_tenant_id() or 'default'.
    """
    tenant_id = TenantContext.get_tenant_id()
    if not tenant_id:
        raise TenantContextError()
    return tenant_id


def get_current_user_id(fallback: str = "system") -> str:
    """
    Returns the current authenticated user ID.
    Falls back to 'system' for background worker operations.
    """
    return UserContext.get_user_id() or fallback
