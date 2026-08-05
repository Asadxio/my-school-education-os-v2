from sqlalchemy import Column, String, Integer, JSON, DateTime, Boolean, ForeignKey, Numeric
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, GlobalScopeMixin
import uuid
from datetime import datetime, UTC

def _uuid():
    return str(uuid.uuid4())

class TenantRegistryDB(GlobalScopeMixin, Base):
    __tablename__ = "superadmin_tenant_registry"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, unique=True, nullable=False, index=True)
    slug = Column(String, unique=True, nullable=False, index=True)
    display_name = Column(String, nullable=False)
    legal_name = Column(String, nullable=False)
    domain = Column(String, nullable=True)
    status = Column(String, nullable=False, default="REGISTERED") # REGISTERED, EMAIL_VERIFIED, TENANT_CREATED, IAM_CREATED, DEFAULT_DATA, SUBSCRIPTION_CREATED, ACTIVE, FAILED
    maintenance_mode = Column(Boolean, default=False, nullable=False)
    is_locked = Column(Boolean, default=False, nullable=False)
    internal_notes = Column(String, nullable=True)
    tags = Column(JSON, nullable=True)
    risk_flags = Column(JSON, nullable=True)
    organization_id = Column(String, nullable=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False)

class ImpersonationSessionDB(GlobalScopeMixin, Base):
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

class TenantFeatureOverrideDB(GlobalScopeMixin, Base):
    __tablename__ = "superadmin_feature_overrides"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, nullable=False, index=True)
    feature_key = Column(String, nullable=False) # e.g. ai_insights, sms_notifications
    is_enabled = Column(Boolean, default=True, nullable=False)
    expires_at = Column(DateTime, nullable=True) # None for permanent override
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

class ScheduledBroadcastDB(GlobalScopeMixin, Base):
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

class TenantCustomDomainDB(GlobalScopeMixin, Base):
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
    is_verified = Column(Boolean, default=False, nullable=False)
    verified_at = Column(DateTime, nullable=True)
    verification_method = Column(String, nullable=True)
    certificate_status = Column(String, default="PENDING", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False)

class StorageObjectDB(Base):
    __tablename__ = "storage_objects"
    
    id = Column(String, primary_key=True, default=_uuid)
    provider = Column(String, nullable=False) # Local, S3, GCS, Azure
    bucket = Column(String, nullable=False)
    region = Column(String, nullable=False)
    object_key = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)

class TenantInvitationDB(Base):
    __tablename__ = "tenant_invitations"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, nullable=False, index=True)
    email = Column(String, nullable=False, index=True)
    role = Column(String, nullable=False) # PRINCIPAL, TEACHER, PARENT, ACCOUNTANT, ADMIN
    invite_token = Column(String, unique=True, nullable=False, index=True)
    is_used = Column(Boolean, default=False, nullable=False)
    invited_by = Column(String, nullable=True)
    expires_at = Column(DateTime, nullable=False)
    accepted_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    max_uses = Column(Integer, default=1, nullable=False)
    used_count = Column(Integer, default=0, nullable=False)

class TenantFeatureFlagDB(Base):
    __tablename__ = "tenant_feature_flags"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, nullable=False, index=True)
    scope_type = Column(String, nullable=False) # tenant, campus, role, user
    scope_value = Column(String, nullable=False, index=True) # UUID or role name
    feature_key = Column(String, nullable=False, index=True) # e.g. Transport, Library, AI, WhatsApp, Payroll, Inventory, Hostel, GPS, Biometric
    is_enabled = Column(Boolean, default=False, nullable=False)

class ProvisionLogDB(GlobalScopeMixin, Base):
    __tablename__ = "provision_logs"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, nullable=False, index=True)
    step_name = Column(String, nullable=False)
    status = Column(String, nullable=False) # PENDING, SUCCESS, FAILED, ROLLED_BACK
    error_message = Column(String, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

class BackgroundJobDB(Base):
    __tablename__ = "background_jobs"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, nullable=True, index=True)
    job_type = Column(String, nullable=False, index=True) # e.g. School Provision, Seed Data, Emails
    payload = Column(JSON, nullable=True)
    status = Column(String, nullable=False, default="PENDING") # PENDING, RUNNING, SUCCESS, FAILED
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    next_retry_at = Column(DateTime, nullable=True)
    last_error = Column(String, nullable=True)
    worker_id = Column(String, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False)

class WebhookLogDB(Base):
    __tablename__ = "webhook_logs"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, nullable=True, index=True)
    url = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    response_status = Column(Integer, nullable=True)
    response_body = Column(String, nullable=True)
    status = Column(String, nullable=False) # SUCCESS, FAILED
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

class APIMetricsDB(Base):
    __tablename__ = "api_metrics"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, nullable=True, index=True)
    path = Column(String, nullable=False, index=True)
    method = Column(String, nullable=False)
    status_code = Column(Integer, nullable=False)
    latency_ms = Column(Integer, nullable=False)
    client_ip = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
