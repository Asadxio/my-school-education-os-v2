from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
import logging

from src.shared.auth.tenant import TenantContext
from src.domain.billing.infrastructure.models import TenantSubscriptionDB, PlanVersionDB, PlanLimitDB, PlanFeatureDB
from src.domain.students.infrastructure.models import StudentDB
from src.domain.hr.infrastructure.models import EmployeeModel
from src.domain.documents.infrastructure.models import DocumentDB

logger = logging.getLogger(__name__)

class SubscriptionLimitError(HTTPException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )

class UsageValidator:
    @staticmethod
    def get_active_subscription(db: Session, tenant_id: str) -> TenantSubscriptionDB:
        """Fetch active subscription, verifying it exists and is in a valid state."""
        # Use execution option include_deleted to prevent cross-tenant lookup blocks
        sub = db.query(TenantSubscriptionDB).filter(
            TenantSubscriptionDB.tenant_id == tenant_id
        ).execution_options(include_deleted=True).first()
        
        if not sub:
            raise SubscriptionLimitError("No active subscription plan found for this institution.")
            
        if sub.status not in ["TRIAL", "ACTIVE", "GRACE_PERIOD"]:
            raise SubscriptionLimitError(f"Operation denied. Subscription status is {sub.status}.")
            
        return sub

    @classmethod
    def validate_limit(cls, db: Session, tenant_id: str, limit_key: str, requested_increment: int = 1) -> None:
        """
        Validate dynamic plan usage limits.
        Compares requested allocation against database counts for student, staff, and storage rules.
        """
        sub = cls.get_active_subscription(db, tenant_id)
        
        # Query active plan limits (bypass tenant checks for plan configurations)
        limit_record = db.query(PlanLimitDB).filter(
            PlanLimitDB.plan_version_id == sub.plan_version_id,
            PlanLimitDB.limit_key == limit_key
        ).execution_options(include_deleted=True).first()
        
        if not limit_record or limit_record.limit_value == -1:
            return  # Unlimited allocation
            
        max_allowed = limit_record.limit_value
        current_usage = 0

        # Calculate current counts based on key type
        if limit_key == "max_students":
            current_usage = db.query(func.count(StudentDB.id)).filter(
                StudentDB.tenant_id == tenant_id,
                StudentDB.deleted_at.is_(None)
            ).scalar() or 0
        elif limit_key == "max_teachers":
            current_usage = db.query(func.count(EmployeeModel.id)).filter(
                EmployeeModel.tenant_id == tenant_id,
                EmployeeModel.status == "active"
            ).scalar() or 0
        elif limit_key == "max_storage_gb":
            total_bytes = db.query(func.sum(DocumentDB.size_bytes)).filter(
                DocumentDB.tenant_id == tenant_id
            ).scalar() or 0
            # Convert bytes to GB
            current_usage = total_bytes / (1024 * 1024 * 1024)

        if current_usage + requested_increment > max_allowed:
            logger.warning(f"[LIMIT CHECK] Tenant {tenant_id} exceeded '{limit_key}'. Usage: {current_usage}/{max_allowed}")
            raise SubscriptionLimitError(f"Subscription plan limit exceeded for {limit_key}. Limit: {max_allowed}. Current: {current_usage}.")

    @classmethod
    def validate_license(cls, db: Session, tenant_id: str, feature_key: str) -> None:
        """Verify if a specific platform feature license is unlocked on the current plan version."""
        sub = cls.get_active_subscription(db, tenant_id)
        
        feature_record = db.query(PlanFeatureDB).filter(
            PlanFeatureDB.plan_version_id == sub.plan_version_id,
            PlanFeatureDB.feature_key == feature_key
        ).execution_options(include_deleted=True).first()
        
        if not feature_record or not feature_record.is_enabled:
            logger.warning(f"[LICENSE CHECK] Tenant {tenant_id} attempted to access locked feature: '{feature_key}'")
            raise SubscriptionLimitError(f"Feature '{feature_key}' is not included in your current subscription plan.")
