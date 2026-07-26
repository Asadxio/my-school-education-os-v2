from sqlalchemy import Column, String, Integer, JSON, DateTime, Boolean, ForeignKey, Numeric
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base
import uuid
from datetime import datetime, UTC

def _uuid():
    return str(uuid.uuid4())

class TenantRegistryDB(Base):
    __tablename__ = "superadmin_tenant_registry"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, unique=True, nullable=False, index=True)
    legal_name = Column(String, nullable=False)
    domain = Column(String, nullable=True)
    status = Column(String, nullable=False, default="PROVISIONED") # PROVISIONED, TRIAL, ACTIVE, GRACE_PERIOD, SUSPENDED, EXPIRED, CANCELLED, ARCHIVED
    maintenance_mode = Column(Boolean, default=False, nullable=False)
    is_locked = Column(Boolean, default=False, nullable=False)
    internal_notes = Column(String, nullable=True)
    tags = Column(JSON, nullable=True) # list of tags
    risk_flags = Column(JSON, nullable=True) # list of risk flags
    organization_id = Column(String, nullable=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False)

class ImpersonationSessionDB(Base):
    __tablename__ = "superadmin_impersonation_sessions"
    
    id = Column(String, primary_key=True, default=_uuid)
    admin_user_id = Column(String, nullable=False)
    target_tenant_id = Column(String, nullable=False)
    reason = Column(String, nullable=False)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    device_fingerprint = Column(String, nullable=True)
    read_only_mode = Column(Boolean, default=True, nullable=False)
    is_revoked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    last_activity_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

class TenantFeatureOverrideDB(Base):
    __tablename__ = "superadmin_feature_overrides"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, nullable=False, index=True)
    feature_key = Column(String, nullable=False) # e.g. ai_insights, sms_notifications
    is_enabled = Column(Boolean, default=True, nullable=False)
    expires_at = Column(DateTime, nullable=True) # None for permanent override
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

class ScheduledBroadcastDB(Base):
    __tablename__ = "superadmin_scheduled_broadcasts"
    
    id = Column(String, primary_key=True, default=_uuid)
    title = Column(String, nullable=False)
    message = Column(String, nullable=False)
    status = Column(String, nullable=False, default="Draft") # Draft, Scheduled, Published, Expired, Cancelled
    priority = Column(String, nullable=False, default="INFO") # INFO, WARNING, CRITICAL
    target_plans = Column(JSON, nullable=True) # list of plan codes, null for all
    target_regions = Column(JSON, nullable=True) # list of regions, null for all
    target_tags = Column(JSON, nullable=True) # list of tags, null for all
    scheduled_start = Column(DateTime, nullable=False)
    scheduled_end = Column(DateTime, nullable=False)
    delivery_status = Column(String, nullable=False, default="PENDING") # PENDING, SUCCESS, FAILED
    retry_count = Column(Integer, default=0, nullable=False)
    acknowledgement_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

class BrandThemeVersionDB(Base):
    __tablename__ = "brand_theme_versions"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, nullable=False, index=True)
    theme_version = Column(Integer, nullable=False)
    status = Column(String, nullable=False, default="draft") # draft, preview, published, archived
    primary_color = Column(String, nullable=False, default="#4F46E5")
    secondary_color = Column(String, nullable=False, default="#06B6D4")
    accent_color = Column(String, nullable=True)
    typography = Column(String, nullable=True)
    light_theme = Column(JSON, nullable=True)
    dark_theme = Column(JSON, nullable=True)
    published_by = Column(String, nullable=True)
    published_at = Column(DateTime, nullable=True)
    rollback_to = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False)

class TenantCustomDomainDB(Base):
    __tablename__ = "tenant_custom_domains"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, nullable=False, index=True)
    domain = Column(String, unique=True, nullable=False, index=True)
    is_subdomain = Column(Boolean, default=False, nullable=False)
    is_primary = Column(Boolean, default=False, nullable=False)
    ssl_status = Column(String, default="PENDING", nullable=False) # PENDING, ACTIVE, EXPIRED, FAILED
    verification_status = Column(String, default="PENDING", nullable=False) # PENDING, VERIFIED, FAILED
    verification_token = Column(String, nullable=True)
    redirect_rules = Column(JSON, nullable=True)
    cert_provider = Column(String, nullable=True)
    cert_expires_at = Column(DateTime, nullable=True)
    last_verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False)
