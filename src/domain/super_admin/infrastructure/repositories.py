from typing import List, Optional
from datetime import datetime, UTC
from sqlalchemy.orm import Session
from src.domain.super_admin.infrastructure.models import (
    TenantRegistryDB, TenantCustomDomainDB, TenantInvitationDB, TenantFeatureFlagDB
)
from src.domain.billing.infrastructure.models import TenantSubscriptionDB

class TenantRegistryRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, tenant_id: str) -> Optional[TenantRegistryDB]:
        return self.db.query(TenantRegistryDB).filter(
            TenantRegistryDB.tenant_id == tenant_id,
            TenantRegistryDB.is_deleted == False
        ).first()

    def get_by_slug(self, slug: str) -> Optional[TenantRegistryDB]:
        return self.db.query(TenantRegistryDB).filter(
            TenantRegistryDB.slug == slug,
            TenantRegistryDB.is_deleted == False
        ).first()

    def list_all(self, status: Optional[str] = None) -> List[TenantRegistryDB]:
        query = self.db.query(TenantRegistryDB).filter(TenantRegistryDB.is_deleted == False)
        if status:
            query = query.filter(TenantRegistryDB.status == status)
        return query.all()

    def create(self, tenant: TenantRegistryDB) -> TenantRegistryDB:
        self.db.add(tenant)
        self.db.flush()
        return tenant

    def update(self, tenant: TenantRegistryDB) -> TenantRegistryDB:
        tenant.updated_at = datetime.now(UTC)
        self.db.flush()
        return tenant

    def soft_delete(self, tenant_id: str, deleted_by: Optional[str] = None) -> bool:
        tenant = self.get_by_id(tenant_id)
        if tenant:
            tenant.is_deleted = True
            tenant.deleted_at = datetime.now(UTC)
            tenant.deleted_by = deleted_by
            self.db.flush()
            return True
        return False


class TenantSubscriptionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_tenant(self, tenant_id: str) -> Optional[TenantSubscriptionDB]:
        return self.db.query(TenantSubscriptionDB).filter_by(tenant_id=tenant_id).first()

    def create(self, subscription: TenantSubscriptionDB) -> TenantSubscriptionDB:
        self.db.add(subscription)
        self.db.flush()
        return subscription


class TenantDomainRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_domain(self, domain: str) -> Optional[TenantCustomDomainDB]:
        return self.db.query(TenantCustomDomainDB).filter(
            TenantCustomDomainDB.domain == domain.lower().strip(),
            TenantCustomDomainDB.is_deleted == False
        ).first()

    def list_by_tenant(self, tenant_id: str) -> List[TenantCustomDomainDB]:
        return self.db.query(TenantCustomDomainDB).filter(
            TenantCustomDomainDB.tenant_id == tenant_id,
            TenantCustomDomainDB.is_deleted == False
        ).all()

    def create(self, domain_record: TenantCustomDomainDB) -> TenantCustomDomainDB:
        self.db.add(domain_record)
        self.db.flush()
        return domain_record

    def verify_domain(self, domain: str, verification_method: str) -> bool:
        record = self.get_by_domain(domain)
        if record:
            record.is_verified = True
            record.verified_at = datetime.now(UTC)
            record.verification_method = verification_method
            record.certificate_status = "ACTIVE"
            self.db.flush()
            return True
        return False


class TenantFeatureFlagRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_flag(self, tenant_id: str, scope_type: str, scope_value: str, feature_key: str) -> Optional[TenantFeatureFlagDB]:
        return self.db.query(TenantFeatureFlagDB).filter_by(
            tenant_id=tenant_id,
            scope_type=scope_type,
            scope_value=scope_value,
            feature_key=feature_key
        ).first()

    def set_flag(self, tenant_id: str, scope_type: str, scope_value: str, feature_key: str, is_enabled: bool) -> TenantFeatureFlagDB:
        flag = self.get_flag(tenant_id, scope_type, scope_value, feature_key)
        if not flag:
            flag = TenantFeatureFlagDB(
                tenant_id=tenant_id,
                scope_type=scope_type,
                scope_value=scope_value,
                feature_key=feature_key,
                is_enabled=is_enabled
            )
            self.db.add(flag)
        else:
            flag.is_enabled = is_enabled
        self.db.flush()
        return flag


class TenantInvitationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_token(self, token: str) -> Optional[TenantInvitationDB]:
        return self.db.query(TenantInvitationDB).filter_by(invite_token=token).first()

    def create(self, invitation: TenantInvitationDB) -> TenantInvitationDB:
        self.db.add(invitation)
        self.db.flush()
        return invitation
