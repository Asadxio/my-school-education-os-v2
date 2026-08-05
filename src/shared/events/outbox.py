from sqlalchemy import Column, String, JSON, DateTime, Boolean, create_engine, event, Integer, true
from sqlalchemy.orm import declarative_base, sessionmaker, with_loader_criteria, declared_attr
from sqlalchemy.orm.session import Session
from datetime import datetime, UTC
import os
import uuid

from src.shared.auth.tenant import TenantContext, UserContext

try:
    from dotenv import load_dotenv as _load_dotenv
    _load_dotenv(override=False)   # Only set vars not already in the OS environment
except ImportError:
    pass  # python-dotenv not installed; rely on OS env (Docker / CI sets it)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./platform.db")

if "sqlite" in DATABASE_URL:
    if ":memory:" in DATABASE_URL:
        from sqlalchemy.pool import StaticPool
        engine = create_engine(
            DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    else:
        engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(
        DATABASE_URL,
        pool_size=int(os.getenv("DATABASE_POOL_SIZE", "20")),
        max_overflow=int(os.getenv("DATABASE_MAX_OVERFLOW", "10")),
        pool_timeout=int(os.getenv("DATABASE_POOL_TIMEOUT", "30")),
    )
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class EnterpriseBase:
    __global_scope__ = False
    tenant_id = Column(String, default="default", index=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))
    created_by = Column(String, nullable=True)
    updated_by = Column(String, nullable=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(String, nullable=True)
    is_deleted = Column(Boolean, default=False, index=True, nullable=False)
    version = Column(Integer, default=1, nullable=False)

    @declared_attr
    def __mapper_args__(cls):
        return {
            "version_id_col": cls.version
        }

class GlobalScopeMixin:
    """Mixin to explicitly mark database models as globally scoped (RLS bypass)."""
    __global_scope__ = True

Base = declarative_base(cls=EnterpriseBase)

class BaseEntity(Base):
    __abstract__ = True
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))

    def restore(self):
        self.deleted_at = None
        self.deleted_by = None

@event.listens_for(Session, "do_orm_execute")
def _add_filtering_criteria(execute_state):
    # Skip filtering if explicitly bypassed (useful for some superadmin/migration tasks)
    if execute_state.execution_options.get("include_deleted", False):
        return

    # Automatically scope to the current tenant and filter out deleted rows
    # This ensures row-level isolation and soft-delete semantics globally.
    tenant_id = TenantContext.get_tenant_id()
    
    # We apply the criteria to all subclasses of EnterpriseBase.
    # Exclude global system models from tenant-based filtering to allow global queries.
    execute_state.statement = execute_state.statement.options(
        with_loader_criteria(
            EnterpriseBase,
            lambda cls: (
                true() if getattr(cls, "__global_scope__", False) else (cls.tenant_id == tenant_id)
            ) & (cls.deleted_at.is_(None)) & (cls.is_deleted.is_(False)),
            include_aliases=True
        )
    )

@event.listens_for(Session, "before_flush")
def _set_audit_fields(session, flush_context, instances):
    tenant_id = TenantContext.get_tenant_id()
    user_id = UserContext.get_user_id()
    
    from src.shared.events.audit import AuditLog, emit_audit_event
    
    for obj in session.new:
        if isinstance(obj, EnterpriseBase):
            if not obj.tenant_id:
                obj.tenant_id = tenant_id
            obj.created_by = user_id
            obj.updated_by = user_id
            
            # Create AuditLog
            audit = AuditLog(
                tenant_id=obj.tenant_id,
                user_id=user_id,
                entity_name=obj.__class__.__name__,
                entity_id=getattr(obj, 'id', None) or 'unknown',
                action='CREATE',
                changes=None
            )
            session.add(audit)
            emit_audit_event(audit)
            
    for obj in session.dirty:
        if isinstance(obj, EnterpriseBase):
            obj.updated_by = user_id
            # Note: deleted_by is handled manually or via a soft-delete method
            
            # Create AuditLog
            audit = AuditLog(
                tenant_id=obj.tenant_id,
                user_id=user_id,
                entity_name=obj.__class__.__name__,
                entity_id=getattr(obj, 'id', None) or 'unknown',
                action='UPDATE',
                changes=None # Getting changes from SQLAlchemy history is possible but complex
            )
            session.add(audit)
            emit_audit_event(audit)
            
    for obj in session.deleted:
        if isinstance(obj, EnterpriseBase):
            # Create AuditLog
            audit = AuditLog(
                tenant_id=obj.tenant_id,
                user_id=user_id,
                entity_name=obj.__class__.__name__,
                entity_id=getattr(obj, 'id', None) or 'unknown',
                action='DELETE',
                changes=None
            )
            session.add(audit)
            emit_audit_event(audit)


class OutboxMessage(Base):
    """SQLAlchemy model for the Transactional Outbox pattern."""
    __tablename__ = 'outbox_messages'

    id = Column(String, primary_key=True)
    topic = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    processed = Column(Boolean, default=False)
    processed_at = Column(DateTime, nullable=True)


