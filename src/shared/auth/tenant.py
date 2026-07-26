import contextvars
from typing import Optional

# Context variable to hold the current tenant ID
# Default is "default" to prevent massive breakage during migration.
_tenant_id_ctx_var: contextvars.ContextVar[str] = contextvars.ContextVar("tenant_id", default="default")
_user_id_ctx_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("user_id", default=None)

class TenantContext:
    @staticmethod
    def get_tenant_id() -> str:
        """Get the current tenant ID from context."""
        return _tenant_id_ctx_var.get()

    @staticmethod
    def set_tenant_id(tenant_id: str) -> contextvars.Token:
        """Set the current tenant ID in context. Returns a token for resetting."""
        return _tenant_id_ctx_var.set(tenant_id)

    @staticmethod
    def reset_tenant_id(token: contextvars.Token) -> None:
        """Reset the tenant ID context using the token."""
        _tenant_id_ctx_var.reset(token)
        
    @staticmethod
    def execute_in_tenant(tenant_id: str):
        """Context manager to execute a block of code (e.g. background job) as a specific tenant."""
        from contextlib import contextmanager
        @contextmanager
        def _context_manager():
            token = TenantContext.set_tenant_id(tenant_id)
            try:
                yield
            finally:
                TenantContext.reset_tenant_id(token)
        return _context_manager()

class UserContext:
    @staticmethod
    def get_user_id() -> Optional[str]:
        return _user_id_ctx_var.get()

    @staticmethod
    def set_user_id(user_id: str) -> contextvars.Token:
        return _user_id_ctx_var.set(user_id)

    @staticmethod
    def reset_user_id(token: contextvars.Token) -> None:
        _user_id_ctx_var.reset(token)

class TenantResolver:
    @staticmethod
    def validate_tenant(tenant_id: str) -> bool:
        """
        Validates if a tenant exists.
        In a real application, this might query the database or a cache.
        For now, we allow any non-empty string.
        """
        if not tenant_id or not isinstance(tenant_id, str):
            return False
        return True
