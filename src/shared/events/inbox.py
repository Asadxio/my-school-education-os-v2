from sqlalchemy import Column, String, DateTime, JSON
from src.shared.events.outbox import Base
from datetime import datetime, UTC

class InboxMessage(Base):
    __tablename__ = "platform_inbox"
    
    id = Column(String, primary_key=True)  # This is the event_id from the envelope
    consumer = Column(String, primary_key=True, default="default")
    topic = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    processed_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    status = Column(String, default="PROCESSED", nullable=False)
