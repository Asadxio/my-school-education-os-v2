"""
Phase 3.3 — Milestone 17: Enterprise Platform, Observability, DevOps & Reliability Engine
Infrastructure Domain Models

Table Disambiguation & RLS:
  - All models inherit from BaseEntity (id, tenant_id, created_at, updated_at, is_deleted, version, etc.)
  - Mapped to isolated `platform_*_v2` database schemas to prevent declarative base collisions
  - Class names explicitly prefixed with Platform* to avoid mapper collisions with legacy domain models.
"""

import enum
from datetime import datetime, UTC
from typing import Optional, Dict, Any, List
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, JSON, Enum as SQLEnum, ForeignKey
)

from src.shared.repository import BaseEntity


# ── ENUMS ──────────────────────────────────────────────────────────────────────

class HealthStatus(str, enum.Enum):
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    UNHEALTHY = "UNHEALTHY"


class JobStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class NotificationDeliveryStatus(str, enum.Enum):
    QUEUED = "QUEUED"
    SENT = "SENT"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    DEAD_LETTER = "DEAD_LETTER"


class RolloutStrategy(str, enum.Enum):
    TENANT = "TENANT"
    ORGANIZATION = "ORGANIZATION"
    DEPARTMENT = "DEPARTMENT"
    USER = "USER"
    PERCENTAGE = "PERCENTAGE"
    SCHEDULED = "SCHEDULED"


# ── CENTRAL AUDIT & OBSERVABILITY ─────────────────────────────────────────────

class PlatformAuditViewDB(BaseEntity):
    __tablename__ = "platform_audit_views_v2"

    module_name = Column(String(100), nullable=False, index=True)
    action = Column(String(100), nullable=False)
    performed_by = Column(String(36), nullable=False)
    details_json = Column(JSON, nullable=True)


class PlatformAuditTimelineDB(BaseEntity):
    __tablename__ = "platform_audit_timelines_v2"

    entity_type = Column(String(100), nullable=False, index=True)
    entity_id = Column(String(36), nullable=False, index=True)
    activity_description = Column(Text, nullable=False)


class PlatformAuditVerificationDB(BaseEntity):
    __tablename__ = "platform_audit_verifications_v2"

    audit_hash = Column(String(64), nullable=False)
    is_verified = Column(Boolean, default=True)


class PlatformMetricTraceDB(BaseEntity):
    __tablename__ = "platform_metric_traces_v2"

    trace_id = Column(String(64), nullable=False, index=True)
    span_id = Column(String(64), nullable=False)
    parent_span_id = Column(String(64), nullable=True)
    operation_name = Column(String(255), nullable=False)
    duration_ms = Column(Float, default=0.0)


class PlatformCorrelationLogDB(BaseEntity):
    __tablename__ = "platform_correlation_logs_v2"

    correlation_id = Column(String(64), nullable=False, index=True)
    request_path = Column(String(500), nullable=False)
    http_method = Column(String(10), nullable=False)


class PlatformHealthCheckDB(BaseEntity):
    __tablename__ = "platform_health_checks_v2"

    component_name = Column(String(100), nullable=False, index=True)
    status = Column(SQLEnum(HealthStatus), default=HealthStatus.HEALTHY)
    response_time_ms = Column(Float, default=0.0)


class PlatformDependencyHealthDB(BaseEntity):
    __tablename__ = "platform_dependency_health_v2"

    dependency_type = Column(String(100), nullable=False)  # DATABASE, REDIS, QUEUE, STORAGE, AI_PROVIDER
    status = Column(SQLEnum(HealthStatus), default=HealthStatus.HEALTHY)


# ── NOTIFICATIONS & BACKGROUND JOBS ───────────────────────────────────────────

class PlatformNotificationInboxDB(BaseEntity):
    __tablename__ = "platform_notification_inboxes_v2"

    recipient_id = Column(String(36), nullable=False, index=True)
    channel = Column(String(50), nullable=False)  # EMAIL, SMS, PUSH, WHATSAPP, IN_APP
    subject = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    status = Column(SQLEnum(NotificationDeliveryStatus), default=NotificationDeliveryStatus.SENT)
    idempotency_key = Column(String(100), nullable=True, unique=True)


class PlatformNotificationPrefDB(BaseEntity):
    __tablename__ = "platform_notification_prefs_v2"

    user_id = Column(String(36), nullable=False, index=True)
    email_enabled = Column(Boolean, default=True)
    sms_enabled = Column(Boolean, default=True)
    push_enabled = Column(Boolean, default=True)
    whatsapp_enabled = Column(Boolean, default=True)


class PlatformBackgroundJobDB(BaseEntity):
    __tablename__ = "platform_background_jobs_v2"

    job_name = Column(String(255), nullable=False, index=True)
    idempotency_key = Column(String(100), nullable=False, unique=True)
    status = Column(SQLEnum(JobStatus), default=JobStatus.PENDING)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    cron_expression = Column(String(100), nullable=True)


class PlatformWorkerPoolDB(BaseEntity):
    __tablename__ = "platform_worker_pools_v2"

    pool_name = Column(String(100), nullable=False)
    active_workers = Column(Integer, default=10)
    queue_depth = Column(Integer, default=0)


class PlatformDeadLetterJobDB(BaseEntity):
    __tablename__ = "platform_dead_letter_jobs_v2"

    job_id = Column(String(36), nullable=False, index=True)
    error_message = Column(Text, nullable=False)


# ── API GATEWAY & VAULT SECRETS ───────────────────────────────────────────────

class PlatformAPIKeyDB(BaseEntity):
    __tablename__ = "platform_api_keys_v2"

    key_hash = Column(String(64), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)


class PlatformRateLimitPolicyDB(BaseEntity):
    __tablename__ = "platform_rate_limit_policies_v2"

    policy_name = Column(String(100), nullable=False)
    requests_per_minute = Column(Integer, default=60)
    burst_limit = Column(Integer, default=100)


class PlatformIPAccessRuleDB(BaseEntity):
    __tablename__ = "platform_ip_access_rules_v2"

    ip_pattern = Column(String(50), nullable=False)
    rule_type = Column(String(20), default="ALLOW")  # ALLOW or DENY


class PlatformVaultSecretDB(BaseEntity):
    __tablename__ = "platform_vault_secrets_v2"

    secret_key = Column(String(255), nullable=False, index=True)
    encrypted_payload = Column(Text, nullable=False)  # Envelope encrypted
    key_version = Column(Integer, default=1)


class PlatformSecretAuditDB(BaseEntity):
    __tablename__ = "platform_secret_audits_v2"

    secret_key = Column(String(255), nullable=False)
    accessed_by = Column(String(36), nullable=False)
    action = Column(String(50), default="READ")


class PlatformKeyRotationLogDB(BaseEntity):
    __tablename__ = "platform_key_rotations_v2"

    secret_key = Column(String(255), nullable=False)
    rotated_by = Column(String(36), nullable=False)


# ── TENANT MANAGEMENT, FEATURE FLAGS & LICENSING ────────────────────────────

class PlatformTenantLifecycleDB(BaseEntity):
    __tablename__ = "platform_tenant_lifecycles_v2"

    status = Column(String(50), default="ACTIVE")
    tier = Column(String(50), default="ENTERPRISE")


class PlatformFeatureFlagDB(BaseEntity):
    __tablename__ = "platform_feature_flags_v2"

    flag_key = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    is_enabled = Column(Boolean, default=True)
    rollout_strategy = Column(SQLEnum(RolloutStrategy), default=RolloutStrategy.TENANT)
    kill_switch_active = Column(Boolean, default=False)


class PlatformFlagRolloutDB(BaseEntity):
    __tablename__ = "platform_flag_rollouts_v2"

    flag_id = Column(String(36), nullable=False, index=True)
    percentage = Column(Float, default=100.0)


class PlatformCanaryReleaseDB(BaseEntity):
    __tablename__ = "platform_canary_releases_v2"

    feature_key = Column(String(100), nullable=False)
    traffic_pct = Column(Float, default=10.0)


class PlatformSubscriptionPlanDB(BaseEntity):
    __tablename__ = "platform_subscription_plans_v2"

    plan_name = Column(String(100), nullable=False)
    seat_limit = Column(Integer, default=1000)
    storage_limit_gb = Column(Float, default=500.0)
    api_quota_per_month = Column(Integer, default=1000000)


class PlatformUsageQuotaDB(BaseEntity):
    __tablename__ = "platform_usage_quotas_v2"

    used_seats = Column(Integer, default=0)
    used_storage_gb = Column(Float, default=0.0)
    used_api_calls = Column(Integer, default=0)


class PlatformUsageMeterDB(BaseEntity):
    __tablename__ = "platform_usage_meters_v2"

    metric_name = Column(String(100), nullable=False)
    consumed_units = Column(Float, default=1.0)


class PlatformQuotaAlertDB(BaseEntity):
    __tablename__ = "platform_quota_alerts_v2"

    quota_type = Column(String(50), nullable=False)
    threshold_pct = Column(Float, default=90.0)


# ── DISASTER RECOVERY & DEVOPS READINESS ──────────────────────────────────────

class PlatformBackupJobDB(BaseEntity):
    __tablename__ = "platform_backup_jobs_v2"

    backup_name = Column(String(255), nullable=False)
    backup_path = Column(String(500), nullable=False)
    size_bytes = Column(Integer, default=0)
    status = Column(String(50), default="COMPLETED")


class PlatformRestoreVerificationDB(BaseEntity):
    __tablename__ = "platform_restore_verifications_v2"

    backup_id = Column(String(36), nullable=False, index=True)
    rpo_seconds = Column(Float, default=0.0)
    rto_seconds = Column(Float, default=0.0)
    is_verified = Column(Boolean, default=True)


class PlatformBackupVerificationDB(BaseEntity):
    __tablename__ = "platform_backup_verifications_v2"

    backup_id = Column(String(36), nullable=False, index=True)
    checksum = Column(String(64), nullable=False)


class PlatformDRDrillDB(BaseEntity):
    __tablename__ = "platform_dr_drills_v2"

    drill_name = Column(String(255), nullable=False)
    success = Column(Boolean, default=True)


class PlatformDeploymentConfigDB(BaseEntity):
    __tablename__ = "platform_deployment_configs_v2"

    environment = Column(String(50), default="PRODUCTION")
    k8s_replicas = Column(Integer, default=3)
    zero_downtime_enabled = Column(Boolean, default=True)


class PlatformZeroDowntimeLogDB(BaseEntity):
    __tablename__ = "platform_zero_downtime_logs_v2"

    version_tag = Column(String(50), nullable=False)
    status = Column(String(50), default="SUCCESSFUL")


class PlatformClusterNodeDB(BaseEntity):
    __tablename__ = "platform_cluster_nodes_v2"

    node_name = Column(String(100), nullable=False)
    cpu_usage_pct = Column(Float, default=15.0)
    memory_usage_pct = Column(Float, default=40.0)


# ── OPERATIONAL CONSOLE & SECURITY CENTER ─────────────────────────────────────

class PlatformSystemConsoleDB(BaseEntity):
    __tablename__ = "platform_system_consoles_v2"

    queue_depth = Column(Integer, default=0)
    worker_utilization_pct = Column(Float, default=25.0)
    cache_hit_ratio_pct = Column(Float, default=98.5)
    active_workflows = Column(Integer, default=12)
    event_lag_ms = Column(Float, default=5.0)


class PlatformObservabilityDashboardDB(BaseEntity):
    __tablename__ = "platform_observability_dashboards_v2"

    error_rate_pct = Column(Float, default=0.0)
    avg_latency_ms = Column(Float, default=12.5)


class PlatformQueueMonitorDB(BaseEntity):
    __tablename__ = "platform_queue_monitors_v2"

    queue_name = Column(String(100), nullable=False)
    backlog_count = Column(Integer, default=0)


class PlatformSecurityAnomalyDB(BaseEntity):
    __tablename__ = "platform_security_anomalies_v2"

    user_id = Column(String(36), nullable=False, index=True)
    anomaly_type = Column(String(100), nullable=False)  # IMPOSSIBLE_TRAVEL, SUSPICIOUS_LOGIN
    risk_score = Column(Float, default=85.0)


class PlatformDeviceSessionDB(BaseEntity):
    __tablename__ = "platform_device_sessions_v2"

    user_id = Column(String(36), nullable=False, index=True)
    device_name = Column(String(255), nullable=False)
    ip_address = Column(String(50), nullable=False)
    is_active = Column(Boolean, default=True)


class PlatformPasswordPolicyAuditDB(BaseEntity):
    __tablename__ = "platform_password_audits_v2"

    compliance_status = Column(String(50), default="COMPLIANT")


class PlatformMFAAuditDB(BaseEntity):
    __tablename__ = "platform_mfa_audits_v2"

    user_id = Column(String(36), nullable=False, index=True)
    mfa_method = Column(String(50), default="TOTP")
    success = Column(Boolean, default=True)


class PlatformSessionPolicyDB(BaseEntity):
    __tablename__ = "platform_session_policies_v2"

    max_session_hours = Column(Integer, default=8)


class PlatformIntrusionAlertDB(BaseEntity):
    __tablename__ = "platform_intrusion_alerts_v2"

    source_ip = Column(String(50), nullable=False)
    reason = Column(Text, nullable=False)


# ── SETTINGS & UTILITIES ──────────────────────────────────────────────────────

class PlatformAPIDocMetaDB(BaseEntity):
    __tablename__ = "platform_api_doc_metas_v2"

    openapi_version = Column(String(20), default="3.0.3")
    sdk_languages = Column(JSON, nullable=True)


class PlatformAPIVersionDB(BaseEntity):
    __tablename__ = "platform_api_versions_v2"

    version_str = Column(String(20), default="v1")
    is_deprecated = Column(Boolean, default=False)


class PlatformSDKGeneratorDB(BaseEntity):
    __tablename__ = "platform_sdk_generators_v2"

    target_language = Column(String(50), nullable=False)  # PYTHON, TYPESCRIPT, JAVA


class PlatformBrandingSettingDB(BaseEntity):
    __tablename__ = "platform_branding_settings_v2"

    theme_color = Column(String(50), default="#0052CC")
    logo_url = Column(String(500), nullable=True)


class PlatformCircuitBreakerDB(BaseEntity):
    __tablename__ = "platform_circuit_breakers_v2"

    service_name = Column(String(100), nullable=False)
    state = Column(String(20), default="CLOSED")  # CLOSED, OPEN, HALF_OPEN


class PlatformCachePolicyDB(BaseEntity):
    __tablename__ = "platform_cache_policies_v2"

    cache_name = Column(String(100), nullable=False)
    ttl_seconds = Column(Integer, default=300)


class PlatformDevOpsRunbookDB(BaseEntity):
    __tablename__ = "platform_devops_runbooks_v2"

    title = Column(String(255), nullable=False)
    procedure_text = Column(Text, nullable=False)


class PlatformPlatformSettingsDB(BaseEntity):
    __tablename__ = "platform_settings_v2"

    maintenance_mode = Column(Boolean, default=False)
    global_rate_limit = Column(Integer, default=10000)
