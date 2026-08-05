from datetime import datetime, UTC
from sqlalchemy import Column, String, DateTime, Boolean, Index
from src.shared.events.outbox import Base


class EmployeeModel(Base):
    __tablename__ = "hr_employees"

    id          = Column(String, primary_key=True)
    tenant_id   = Column(String, nullable=False, index=True)
    first_name  = Column(String, nullable=False)
    last_name   = Column(String, nullable=False)
    email       = Column(String, nullable=False, index=True)
    department  = Column(String, nullable=False)
    designation = Column(String, nullable=False)
    status      = Column(String, nullable=False, default="ACTIVE")

    # Soft delete
    is_deleted  = Column(Boolean, default=False, nullable=False)
    deleted_at  = Column(DateTime, nullable=True)
    deleted_by  = Column(String, nullable=True)

    # Audit timestamps
    created_at  = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at  = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=True)

    __table_args__ = (
        Index("ix_hr_employees_tenant_email", "tenant_id", "email"),
    )
