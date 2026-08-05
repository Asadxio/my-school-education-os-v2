import logging
from typing import Set, Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text

logger = logging.getLogger(__name__)

class PermissionCache:
    """In-memory cache for resolved user permissions to bypass DB queries."""
    _cache: Dict[str, Set[str]] = {}

    @classmethod
    def get(cls, identity_id: str) -> Optional[Set[str]]:
        return cls._cache.get(identity_id)

    @classmethod
    def set(cls, identity_id: str, permissions: Set[str]):
        cls._cache[identity_id] = permissions

    @classmethod
    def invalidate(cls, identity_id: str):
        if identity_id in cls._cache:
            del cls._cache[identity_id]

    @classmethod
    def invalidate_all(cls):
        cls._cache.clear()

class PermissionResolver:
    @classmethod
    def resolve_effective_permissions(cls, db: Session, identity_id: str, tenant_id: str) -> Set[str]:
        """
        Resolves the list of flat permissions for an identity.
        Evaluates role hierarchies and handles explicit DENY rules which override ALLOW.
        """
        cached = PermissionCache.get(identity_id)
        if cached is not None:
            return cached

        # 1. Fetch user's direct roles
        from src.domain.auth.infrastructure.models import AuthUserRoleDB, AuthRoleDB, AuthRolePermissionDB, AuthPermissionDB
        user_roles = db.query(AuthUserRoleDB.role_id).filter_by(identity_id=identity_id).all()
        role_ids = {r[0] for r in user_roles}

        # 2. Traverse role hierarchy to gather all inherited roles
        all_roles = set(role_ids)
        queue = list(role_ids)
        while queue:
            current_role_id = queue.pop(0)
            role = db.query(AuthRoleDB).filter_by(id=current_role_id).first()
            if role and role.parent_role_id:
                if role.parent_role_id not in all_roles:
                    all_roles.add(role.parent_role_id)
                    queue.append(role.parent_role_id)

        # 3. Resolve permissions & effects
        allowed_permissions = set()
        denied_permissions = set()

        if all_roles:
            role_perms = db.query(
                AuthRolePermissionDB.permission_id,
                AuthRolePermissionDB.effect,
                AuthPermissionDB.name
            ).join(
                AuthPermissionDB, AuthPermissionDB.id == AuthRolePermissionDB.permission_id
            ).filter(
                AuthRolePermissionDB.role_id.in_(all_roles)
            ).all()

            for perm_id, effect, name in role_perms:
                if effect == "DENY":
                    denied_permissions.add(name)
                elif effect == "ALLOW":
                    allowed_permissions.add(name)

        # Explicit Deny wins
        effective = allowed_permissions - denied_permissions
        PermissionCache.set(identity_id, effective)
        return effective

    @classmethod
    def has_permission(cls, db: Session, identity_id: str, tenant_id: str, required_permission: str) -> bool:
        """Helper to quickly check if a user has a specific permission."""
        effective = cls.resolve_effective_permissions(db, identity_id, tenant_id)
        return required_permission in effective
