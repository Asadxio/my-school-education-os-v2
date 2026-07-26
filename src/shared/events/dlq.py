"""
Dead Letter Queue (DLQ) abstraction for Education OS.

Provides a pluggable IDeadLetterQueue interface with a database-backed
implementation (DatabaseDLQ).

Messages arrive in the DLQ when:
  - A worker exhausts all retries
  - Schema validation fails repeatedly
  - A poison message is detected

Operators can replay or discard DLQ messages via the admin API.
"""
from __future__ import annotations

import logging
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, UTC
from enum import Enum
from typing import Any, Optional

from sqlalchemy import Column, DateTime, Enum as SAEnum, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON
from sqlalchemy.orm import Session

from src.shared.events.outbox import Base

logger = logging.getLogger(__name__)


class DLQMessageStatus(str, Enum):
    PENDING = "PENDING"
    REPLAYED = "REPLAYED"
    DISCARDED = "DISCARDED"


class DeadLetterMessageDB(Base):
    """SQLAlchemy model for dead-letter messages."""

    __tablename__ = "dead_letter_messages"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    original_message_id = Column(String, nullable=True, index=True)
    topic = Column(String(255), nullable=False)
    event_type = Column(String(255), nullable=False)
    payload = Column(JSON, nullable=False)
    error_message = Column(Text, nullable=False)
    retry_count = Column(Integer, nullable=False, default=0)
    status = Column(
        SAEnum(DLQMessageStatus, name="dlq_status", native_enum=False),
        nullable=False,
        default=DLQMessageStatus.PENDING,
    )
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC).replace(tzinfo=None))
    updated_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC).replace(tzinfo=None), onupdate=lambda: datetime.now(UTC).replace(tzinfo=None))

    def __repr__(self) -> str:
        return f"<DeadLetterMessageDB id={self.id} topic={self.topic} status={self.status}>"


class IDeadLetterQueue(ABC):
    """Abstract interface for dead-letter queue implementations."""

    @abstractmethod
    def publish(
        self,
        topic: str,
        event_type: str,
        payload: dict[str, Any],
        error_message: str,
        retry_count: int = 0,
        original_message_id: Optional[str] = None,
    ) -> str:
        """
        Publish a failed message to the dead-letter queue.
        Returns the DLQ message ID.
        """

    @abstractmethod
    def list_pending(self, limit: int = 50) -> list[dict[str, Any]]:
        """Return up to `limit` pending DLQ messages."""

    @abstractmethod
    def replay(self, dlq_message_id: str) -> bool:
        """
        Replay a DLQ message by re-publishing it to the outbox.
        Returns True on success.
        """

    @abstractmethod
    def discard(self, dlq_message_id: str, reason: str = "") -> bool:
        """
        Mark a DLQ message as DISCARDED (permanently ignored).
        Returns True on success.
        """


class DatabaseDLQ(IDeadLetterQueue):
    """
    Database-backed dead-letter queue.

    Messages are persisted to the `dead_letter_messages` table.
    Replay re-inserts the message payload into the `outbox_messages` table.
    Discard marks the message DISCARDED for operator audit.
    """

    def __init__(self, session_factory):
        """
        Args:
            session_factory: Callable that returns a SQLAlchemy Session.
                             E.g. `SessionLocal` from `src.shared.events.outbox`.
        """
        self._session_factory = session_factory

    def publish(
        self,
        topic: str,
        event_type: str,
        payload: dict[str, Any],
        error_message: str,
        retry_count: int = 0,
        original_message_id: Optional[str] = None,
    ) -> str:
        session: Session = self._session_factory()
        try:
            msg = DeadLetterMessageDB(
                id=str(uuid.uuid4()),
                original_message_id=original_message_id,
                topic=topic,
                event_type=event_type,
                payload=payload,
                error_message=error_message,
                retry_count=retry_count,
                status=DLQMessageStatus.PENDING,
            )
            session.add(msg)
            session.commit()
            logger.warning(
                "Message sent to dead-letter queue",
                extra={
                    "dlq_message_id": msg.id,
                    "original_message_id": original_message_id,
                    "topic": topic,
                    "event_type": event_type,
                    "retry_count": retry_count,
                    "error": error_message,
                },
            )
            return msg.id
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def list_pending(self, limit: int = 50) -> list[dict[str, Any]]:
        session: Session = self._session_factory()
        try:
            rows = (
                session.query(DeadLetterMessageDB)
                .filter_by(status=DLQMessageStatus.PENDING)
                .order_by(DeadLetterMessageDB.created_at.desc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "id": r.id,
                    "original_message_id": r.original_message_id,
                    "topic": r.topic,
                    "event_type": r.event_type,
                    "payload": r.payload,
                    "error_message": r.error_message,
                    "retry_count": r.retry_count,
                    "status": r.status,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in rows
            ]
        finally:
            session.close()

    def replay(self, dlq_message_id: str) -> bool:
        session: Session = self._session_factory()
        try:
            msg = session.query(DeadLetterMessageDB).filter_by(id=dlq_message_id).first()
            if not msg or msg.status != DLQMessageStatus.PENDING:
                return False

            # Re-insert into outbox
            from src.shared.events.outbox import OutboxMessage
            outbox_msg = OutboxMessage(
                id=str(uuid.uuid4()),
                topic=msg.topic,
                event_type=msg.event_type,
                payload=msg.payload,
                processed=False,
            )
            session.add(outbox_msg)

            msg.status = DLQMessageStatus.REPLAYED
            msg.updated_at = datetime.now(UTC).replace(tzinfo=None)
            session.commit()

            logger.info(
                "DLQ message replayed",
                extra={"dlq_message_id": dlq_message_id, "new_outbox_id": outbox_msg.id},
            )
            return True
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def discard(self, dlq_message_id: str, reason: str = "") -> bool:
        session: Session = self._session_factory()
        try:
            msg = session.query(DeadLetterMessageDB).filter_by(id=dlq_message_id).first()
            if not msg or msg.status != DLQMessageStatus.PENDING:
                return False

            msg.status = DLQMessageStatus.DISCARDED
            msg.updated_at = datetime.now(UTC).replace(tzinfo=None)
            if reason:
                msg.error_message = f"{msg.error_message} | DISCARDED: {reason}"
            session.commit()
            logger.info("DLQ message discarded", extra={"dlq_message_id": dlq_message_id})
            return True
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()


# Default singleton — uses the platform session factory
_default_dlq: Optional[DatabaseDLQ] = None


def get_default_dlq() -> DatabaseDLQ:
    global _default_dlq
    if _default_dlq is None:
        from src.shared.events.outbox import SessionLocal
        _default_dlq = DatabaseDLQ(session_factory=SessionLocal)
    return _default_dlq
