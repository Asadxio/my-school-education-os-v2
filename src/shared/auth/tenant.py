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
        if not tenant_id or not isinstance(tenant_id, str):
            return False
        return True

    @staticmethod
    def resolve_tenant(host: Optional[str], x_tenant_id: Optional[str], jwt_tenant_id: Optional[str] = None) -> str:
        import os
        from src.shared.events.outbox import SessionLocal
        
        # 1. JWT claim takes absolute priority
        if jwt_tenant_id:
            if jwt_tenant_id == "01901300-0000-7000-8000-000000000001":
                return "default"
            return jwt_tenant_id
            
        db = SessionLocal()
        try:
            # 2. Custom Domain — system-level lookup, bypass tenant isolation filter
            if host:
                # Remove port if present
                clean_host = host.split(":")[0].strip().lower()
                from src.domain.super_admin.infrastructure.models import TenantCustomDomainDB
                domain_record = db.query(TenantCustomDomainDB).execution_options(include_deleted=True).filter(
                    TenantCustomDomainDB.domain == clean_host,
                    TenantCustomDomainDB.is_verified == True,
                    TenantCustomDomainDB.is_deleted == False
                ).first()
                if domain_record:
                    return domain_record.tenant_id
                    
                # 3. Subdomain / Slug lookup — system-level lookup, bypass tenant isolation filter
                # E.g. st-johns.myschool.com -> st-johns
                parts = clean_host.split(".")
                if len(parts) > 1:
                    # E.g. for st-johns.localhost or st-johns.localhost:8000
                    subdomain = parts[0]
                    # Exclude common subdomains
                    if subdomain not in ("www", "api", "admin", "platform", "app", "localhost"):
                        from src.domain.super_admin.infrastructure.models import TenantRegistryDB
                        registry = db.query(TenantRegistryDB).execution_options(include_deleted=True).filter(
                            TenantRegistryDB.slug == subdomain,
                            TenantRegistryDB.is_deleted == False
                        ).first()
                        if registry:
                            return registry.tenant_id
                            
            # 4. Internal X-Tenant-ID (dev / testing only)
            is_dev_or_test = os.getenv("TESTING") == "1" or os.getenv("ENV", "development") == "development"
            if is_dev_or_test and x_tenant_id:
                if x_tenant_id == "01901300-0000-7000-8000-000000000001":
                    return "default"
                return x_tenant_id
        except Exception:
            pass
        finally:
            db.close()
            
        return "default"
