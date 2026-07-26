from sqlalchemy.orm import Session
from datetime import datetime, UTC
import logging

from src.domain.billing.infrastructure.models import TenantSubscriptionDB, PlanFeatureDB
from src.domain.onboarding.infrastructure.models import PlatformSettingDB
from src.domain.super_admin.infrastructure.models import TenantFeatureOverrideDB

logger = logging.getLogger(__name__)

class FeatureManager:
    @staticmethod
    def resolve_feature(db: Session, tenant_id: str, feature_key: str) -> bool:
        """
        Deterministically resolve feature licensing based on precedence hierarchy:
        Platform Default -> Subscription Plan -> Tenant Override -> Temporary Override
        """
        now = datetime.now(UTC).replace(tzinfo=None)

        # 1. Platform Default
        platform_default = False
        
        # Redis caching for PlatformSettings (platform settings are global, not per-tenant)
        from src.shared.caching.redis import redis_client, single_flight
        
        setting_key = f"default_feature_{feature_key}"
        # Use global scope - PlatformSettings apply across all tenants
        cache_key = f"platform_setting:{setting_key}"
        
        cached_value = None
        if redis_client:
            try:
                cached_value = redis_client.get(cache_key)
            except Exception as e:
                logger.error(f"Redis get setting error: {e}")
                
        if cached_value is not None and cached_value != "":
            if cached_value.lower() == "true":
                platform_default = True
        else:
            def _fetch_setting():
                return db.query(PlatformSettingDB).filter_by(
                    key=setting_key
                ).execution_options(include_deleted=True).first()
                
            setting = single_flight.execute(cache_key, _fetch_setting)
            if setting:
                val = setting.value
                if val.lower() == "true":
                    platform_default = True
                if redis_client:
                    try:
                        redis_client.setex(cache_key, 3600, val)
                    except Exception as e:
                        logger.error(f"Redis set setting error: {e}")
            # NOTE: We do NOT cache negative (not found) results to avoid stale state
            # when settings are later created, and to maintain correct test isolation.

        # 2. Subscription Plan Features
        plan_feature_value = platform_default
        sub = db.query(TenantSubscriptionDB).filter_by(
            tenant_id=tenant_id
        ).execution_options(include_deleted=True).first()
        
        if sub and sub.status in ["TRIAL", "ACTIVE", "GRACE_PERIOD"]:
            plan_feature = db.query(PlanFeatureDB).filter_by(
                plan_version_id=sub.plan_version_id,
                feature_key=feature_key
            ).execution_options(include_deleted=True).first()
            if plan_feature:
                plan_feature_value = plan_feature.is_enabled

        # 3 & 4. Tenant Override and Temporary Override
        # Fetch all overrides for the tenant and feature key
        overrides = db.query(TenantFeatureOverrideDB).filter_by(
            tenant_id=tenant_id,
            feature_key=feature_key
        ).execution_options(include_deleted=True).all()

        if not overrides:
            return plan_feature_value

        # Separate overrides to check precedence:
        # Temporary overrides (expires_at is not None) override permanent overrides (expires_at is None)
        permanent_override = None
        temporary_override = None

        for o in overrides:
            if o.expires_at is None:
                permanent_override = o
            else:
                # Deterministic check for expired overrides
                if o.expires_at > now:
                    temporary_override = o

        # Resolve precedence: Temporary Override takes highest priority
        if temporary_override is not None:
            return temporary_override.is_enabled
        elif permanent_override is not None:
            return permanent_override.is_enabled

        return plan_feature_value
