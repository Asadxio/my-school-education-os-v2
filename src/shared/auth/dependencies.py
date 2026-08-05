"""
FastAPI Dependencies for Authentication and Authorization.
SEC-001, SEC-004, SEC-002 Remediation.
"""
import logging
from typing import Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from src.shared.auth.tenant import TenantContext, UserContext, TenantResolver
from src.shared.auth.jwt_validator import validate_token
from fastapi import Header, Request

logger = logging.getLogger(__name__)

# FastAPI's built-in dependency that extracts the Bearer token from the Authorization header
oauth2_scheme = HTTPBearer(auto_error=False)

async def require_auth(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(oauth2_scheme),
    x_tenant_id: str | None = Header(None)
) -> dict:
    """
    Dependency that enforces authentication and tenant resolution.
    Extracts the token, validates it against Keycloak JWKS, returns claims,
    and sets the TenantContext and UserContext.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    claims = validate_token(token)
    
    # 1. Resolve user
    user_id = claims.get("sub")
    if user_id:
        UserContext.set_user_id(user_id)
        
    # 2. Resolve tenant
    jwt_tenant_id = claims.get("tenant_id")
    host = request.headers.get("host")
    tenant_id = TenantResolver.resolve_tenant(host=host, x_tenant_id=x_tenant_id, jwt_tenant_id=jwt_tenant_id)
    
    if not TenantResolver.validate_tenant(tenant_id):
        raise HTTPException(status_code=400, detail="Invalid Tenant ID")
        
    TenantContext.set_tenant_id(tenant_id)
    
    from opentelemetry import trace
    current_span = trace.get_current_span()
    if current_span and current_span.is_recording():
        current_span.set_attribute("tenant_id", tenant_id)
        if user_id:
            current_span.set_attribute("user_id", user_id)
    
    return claims


def require_role(required_roles: str | list) -> Callable[[dict], dict]:
    """
    Dependency factory for RBAC.
    Returns a dependency that first requires auth, then checks if the user has the required role.
    """
    if isinstance(required_roles, str):
        required_roles = [required_roles]
        
    async def role_checker(claims: dict = Depends(require_auth)) -> dict:
        # Keycloak puts realm roles in realm_access.roles
        realm_access = claims.get("realm_access", {})
        roles = realm_access.get("roles", [])
        
        if "Super Admin" in roles:
            return claims
            
        if not any(role in roles for role in required_roles):
            logger.warning(
                f"Access denied: user {claims.get('sub')} lacks required role '{required_roles}'. "
                f"User roles: {roles}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role(s): {required_roles}",
            )
        return claims
        
    return role_checker


def require_permission(required_permission: str) -> Callable[[dict], dict]:
    """
    Dependency factory for fine-grained permissions.
    Checks the user's resolved permission list in the database.
    """
    async def permission_checker(claims: dict = Depends(require_auth)) -> dict:
        user_id = claims.get("sub")
        tenant_id = claims.get("tenant_id", "default")
        
        from src.shared.events.outbox import SessionLocal
        from src.domain.auth.application.permission_resolver import PermissionResolver
        
        db = SessionLocal()
        try:
            # Bypass check if user is Super Admin
            realm_access = claims.get("realm_access", {})
            roles = realm_access.get("roles", [])
            if "Super Admin" in roles or "super_admin" in roles:
                return claims

            has_perm = PermissionResolver.has_permission(db, user_id, tenant_id, required_permission)
            if not has_perm:
                logger.warning(
                    f"Access denied: user {user_id} lacks required permission '{required_permission}'"
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient permissions. Required permission: {required_permission}",
                )
        finally:
            db.close()
        return claims
        
    return permission_checker
