from sqlalchemy import Column, String, Float, DateTime, Integer, Boolean
from src.shared.events.outbox import Base

class DocumentDB(Base):
    __tablename__ = "documents_metadata"
    id = Column(String, primary_key=True)
    tenant_id = Column(String, nullable=False)
    file_key = Column(String, nullable=False, unique=True)
    file_name = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    verification_status = Column(String, nullable=False, default="pending")
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
