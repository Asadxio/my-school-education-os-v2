import uuid
from datetime import datetime, UTC
from sqlalchemy import Column, String, Integer, Boolean, Float, JSON, DateTime, ForeignKey, text, UniqueConstraint
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, BaseEntity

# ─────────────────────────────────────────────────────────────────────────────
# 1. Identity & Credentials Context
# ─────────────────────────────────────────────────────────────────────────────

class UserIdentityDB(BaseEntity):
    __tablename__ = "users_identity"

    organization_id = Column(String(36), index=True, nullable=True)
    campus_id = Column(String(36), index=True, nullable=True)
    department_id = Column(String(36), index=True, nullable=True)
    username = Column(String(150), nullable=True)
    canonical_login = Column(String(150), nullable=False)
    primary_email = Column(String(255), nullable=True)
    primary_phone = Column(String(50), nullable=True)
    email_verified_at = Column(DateTime, nullable=True)
    phone_verified_at = Column(DateTime, nullable=True)
    account_type = Column(String(50), nullable=False, default="INDIVIDUAL")
    lifecycle_status = Column(String(50), nullable=False, default="ACTIVE")
    last_login_at = Column(DateTime, nullable=True)
    password_changed_at = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("tenant_id", "canonical_login", name="uq_tenant_canonical"),
        UniqueConstraint("tenant_id", "primary_email", name="uq_tenant_email"),
        UniqueConstraint("tenant_id", "primary_phone", name="uq_tenant_phone"),
    )

class PasswordPolicyDB(BaseEntity):
    __tablename__ = "password_policies"

    min_length = Column(Integer, nullable=False, default=8)
    require_uppercase = Column(Boolean, nullable=False, default=True)
    require_lowercase = Column(Boolean, nullable=False, default=True)
    require_number = Column(Boolean, nullable=False, default=True)
    require_symbol = Column(Boolean, nullable=False, default=True)
    history_count = Column(Integer, nullable=False, default=5)
    expiry_days = Column(Integer, nullable=False, default=90)

class UserCredentialsDB(BaseEntity):
    __tablename__ = "users_credentials"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    password_algorithm = Column(String(50), nullable=False, default="scrypt")
    password_version = Column(Integer, nullable=False, default=1)
    must_change_password = Column(Boolean, nullable=False, default=False)
    expires_at = Column(DateTime, nullable=True)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime, nullable=True)

class UserPasswordHistoryDB(BaseEntity):
    __tablename__ = "users_password_history"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    password_hash = Column(String(255), nullable=False)

class UserEmergencyContactDB(BaseEntity):
    __tablename__ = "user_emergency_contacts"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    contact_name = Column(String(150), nullable=False)
    relationship = Column(String(50), nullable=False)
    phone = Column(String(50), nullable=False)
    email = Column(String(255), nullable=True)

class UserBackupCodeDB(BaseEntity):
    __tablename__ = "user_backup_codes"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    code_hash = Column(String(255), unique=True, nullable=False)
    used_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)

class UserTrustedDeviceDB(BaseEntity):
    __tablename__ = "user_trusted_devices"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    device_fingerprint = Column(String(255), nullable=False)
    platform = Column(String(50), nullable=False, default="WEB") # Android, iOS, Web, Desktop
    device_model = Column(String(100), nullable=True)
    manufacturer = Column(String(100), nullable=True)
    app_version = Column(String(50), nullable=True)
    os_version = Column(String(50), nullable=True)
    app_build = Column(String(50), nullable=True)
    jailbreak_or_root_detected = Column(Boolean, default=False)
    emulator_detected = Column(Boolean, default=False)
    biometric_enabled = Column(Boolean, default=False)
    push_token = Column(String(255), nullable=True)
    last_seen = Column(DateTime, nullable=True)
    risk_score = Column(Float, default=0.0)

class UserProfileDB(BaseEntity):
    __tablename__ = "users_profiles"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), unique=True, nullable=False)
    first_name = Column(String(150), nullable=False)
    last_name = Column(String(150), nullable=False)
    avatar_storage_id = Column(String(255), nullable=True)

# ─────────────────────────────────────────────────────────────────────────────
# 2. Preferences
# ─────────────────────────────────────────────────────────────────────────────

class LanguagePreferenceDB(BaseEntity):
    __tablename__ = "language_preferences"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), unique=True, nullable=False)
    preferred_language = Column(String(10), nullable=False, default="en")
    fallback_language = Column(String(10), nullable=False, default="en")

class NotificationPreferenceDB(BaseEntity):
    __tablename__ = "notification_preferences"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), unique=True, nullable=False)
    email_enabled = Column(Boolean, default=True, nullable=False)
    sms_enabled = Column(Boolean, default=False, nullable=False)
    push_enabled = Column(Boolean, default=True, nullable=False)

class AccessibilityPreferenceDB(BaseEntity):
    __tablename__ = "accessibility_preferences"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), unique=True, nullable=False)
    high_contrast = Column(Boolean, default=False, nullable=False)
    font_size = Column(String(20), default="medium", nullable=False)

class UIPreferenceDB(BaseEntity):
    __tablename__ = "ui_preferences"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), unique=True, nullable=False)
    theme = Column(String(20), default="dark", nullable=False)
    compact_mode = Column(Boolean, default=False, nullable=False)

# ─────────────────────────────────────────────────────────────────────────────
# 3. Federated Accounts
# ─────────────────────────────────────────────────────────────────────────────

class OAuthAccountDB(BaseEntity):
    __tablename__ = "oauth_accounts"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    provider = Column(String(50), nullable=False) # GOOGLE, MICROSOFT, APPLE
    provider_uid = Column(String(255), nullable=False)

class SAMLAccountDB(BaseEntity):
    __tablename__ = "saml_accounts"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    idp_entity_id = Column(String(255), nullable=False)
    provider_uid = Column(String(255), nullable=False)

class OIDCAccountDB(BaseEntity):
    __tablename__ = "oidc_accounts"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    issuer = Column(String(255), nullable=False)
    provider_uid = Column(String(255), nullable=False)

class LDAPAccountDB(BaseEntity):
    __tablename__ = "ldap_accounts"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    dn = Column(String(255), nullable=False)
    server_url = Column(String(255), nullable=False)

# ─────────────────────────────────────────────────────────────────────────────
# 4. Session Context
# ─────────────────────────────────────────────────────────────────────────────

class UserSessionDB(BaseEntity):
    __tablename__ = "users_sessions"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    access_token_jti = Column(String(36), unique=True, nullable=False)
    refresh_token_jti = Column(String(36), unique=True, nullable=False)
    refresh_token_hash = Column(String(64), nullable=False)
    csrf_token = Column(String(64), nullable=False)
    session_version = Column(Integer, default=1, nullable=False)
    token_version = Column(Integer, default=1, nullable=False)
    mfa_verified = Column(Boolean, default=False, nullable=False)
    trusted_device_id = Column(String(36), ForeignKey("user_trusted_devices.id", ondelete="SET NULL", onupdate="CASCADE"), nullable=True)
    client_type = Column(String(20), default="WEB", nullable=False) # WEB, MOBILE, DESKTOP, API
    remember_me = Column(Boolean, default=False, nullable=False)
    refresh_created_at = Column(DateTime, nullable=False)
    rotated_from_session = Column(String(36), nullable=True)
    login_method = Column(String(50), default="PASSWORD", nullable=False) # PASSWORD, OTP, GOOGLE, APPLE, MICROSOFT
    is_active = Column(Boolean, default=True, nullable=False)
    revoked_at = Column(DateTime, nullable=True)
    revoked_by = Column(String(36), nullable=True)
    idle_timeout_at = Column(DateTime, nullable=False)
    absolute_timeout_at = Column(DateTime, nullable=False)
    refresh_counter = Column(Integer, default=0, nullable=False)
    last_ip = Column(String(45), nullable=False)
    last_activity_at = Column(DateTime, nullable=False)
    last_refresh_at = Column(DateTime, nullable=False)
    logout_reason = Column(String(100), nullable=True)

# ─────────────────────────────────────────────────────────────────────────────
# 5. RBAC
# ─────────────────────────────────────────────────────────────────────────────

class AuthPermissionCategoryDB(BaseEntity):
    __tablename__ = "auth_permission_categories"
    name = Column(String(100), unique=True, nullable=False)

class AuthPermissionGroupDB(BaseEntity):
    __tablename__ = "auth_permission_groups"
    category_id = Column(String(36), ForeignKey("auth_permission_categories.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    name = Column(String(100), unique=True, nullable=False)

class AuthPermissionDB(BaseEntity):
    __tablename__ = "auth_permissions"

    group_id = Column(String(36), ForeignKey("auth_permission_groups.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    name = Column(String(100), unique=True, nullable=False)
    scope = Column(String(50), nullable=False) # GLOBAL, CAMPUS, DEPARTMENT, CLASS
    resource_type = Column(String(100), nullable=False)
    resource_instance_id = Column(String(36), nullable=True)

class AuthRoleDB(BaseEntity):
    __tablename__ = "auth_roles"

    name = Column(String(50), unique=True, nullable=False)
    parent_role_id = Column(String(36), ForeignKey("auth_roles.id", ondelete="SET NULL", onupdate="CASCADE"), nullable=True)

class AuthRolePermissionDB(Base):
    __tablename__ = "auth_role_permissions"

    role_id = Column(String(36), ForeignKey("auth_roles.id", ondelete="CASCADE", onupdate="CASCADE"), primary_key=True)
    permission_id = Column(String(36), ForeignKey("auth_permissions.id", ondelete="CASCADE", onupdate="CASCADE"), primary_key=True)
    effect = Column(String(20), default="ALLOW", nullable=False) # ALLOW, DENY, CONDITIONAL, READONLY

class AuthUserRoleDB(Base):
    __tablename__ = "auth_user_roles"

    identity_id = Column(String(36), ForeignKey("users_identity.id", ondelete="CASCADE", onupdate="CASCADE"), primary_key=True)
    role_id = Column(String(36), ForeignKey("auth_roles.id", ondelete="CASCADE", onupdate="CASCADE"), primary_key=True)
    expires_at = Column(DateTime, nullable=True)

# ─────────────────────────────────────────────────────────────────────────────
# 6. School Administration Preferences
# ─────────────────────────────────────────────────────────────────────────────

class TenantBrandingDB(BaseEntity):
    __tablename__ = "tenant_branding"

    tenant_id = Column(String(36), unique=True, nullable=False)
    primary_color = Column(String(10), default="#4F46E5", nullable=False)
    secondary_color = Column(String(10), default="#06B6D4", nullable=False)
    logo_storage_id = Column(String(255), nullable=True)
    dark_logo_storage_id = Column(String(255), nullable=True)

class TenantRegionalSettingDB(BaseEntity):
    __tablename__ = "tenant_regional_settings"

    tenant_id = Column(String(36), unique=True, nullable=False)
    default_locale = Column(String(10), default="en", nullable=False)
    timezone = Column(String(50), default="UTC", nullable=False)
    currency = Column(String(10), default="USD", nullable=False)

class TenantSecuritySettingDB(BaseEntity):
    __tablename__ = "tenant_security_settings"

    tenant_id = Column(String(36), unique=True, nullable=False)
    max_login_attempts = Column(Integer, default=5, nullable=False)
    session_idle_timeout_mins = Column(Integer, default=30, nullable=False)
    session_absolute_timeout_hours = Column(Integer, default=24, nullable=False)



# ─────────────────────────────────────────────────────────────────────────────
# 7. Audit Log
# ─────────────────────────────────────────────────────────────────────────────

class PlatformAuditLogDB(BaseEntity):
    __tablename__ = "platform_audit_logs"

    actor_id = Column(String(36), ForeignKey("users_identity.id", ondelete="SET NULL", onupdate="CASCADE"), nullable=True)
    actor_type = Column(String(50), default="USER", nullable=False)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(String(36), nullable=True)
    action = Column(String(100), nullable=False)
    state_before = Column(JSON, nullable=True)
    state_after = Column(JSON, nullable=True)
    previous_hash = Column(String(64), nullable=True)
    current_hash = Column(String(64), nullable=False)
    correlation_id = Column(String(36), nullable=False)
    request_id = Column(String(50), nullable=False)
    request_method = Column(String(10), nullable=False)
    endpoint = Column(String, nullable=False)
    response_status = Column(Integer, nullable=False)
    latency_ms = Column(Integer, nullable=False)
    source_service = Column(String(100), default="auth_service", nullable=False)
    event_version = Column(String(10), default="v1", nullable=False)
    schema_version = Column(String(10), default="1.0.0", nullable=False)
    signature_algorithm = Column(String(50), default="HmacSHA256", nullable=False)
    checksum_verified = Column(Boolean, default=True, nullable=False)
