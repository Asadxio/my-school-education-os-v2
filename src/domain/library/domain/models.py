from dataclasses import dataclass, field
import uuid
from datetime import datetime, UTC
from typing import Optional
from src.shared.events.envelope import EventEnvelope

@dataclass
class Book:
    id: str
    isbn: str
    title: str
    author: str

    def create_book_added_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="BookAdded",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "book_id": self.id,
                "isbn": self.isbn,
                "title": self.title
            }
        )

    def create_book_updated_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="BookUpdated",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "book_id": self.id,
                "isbn": self.isbn,
                "title": self.title
            }
        )

    def create_book_deleted_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="BookDeleted",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "book_id": self.id
            }
        )

@dataclass
class BorrowRecord:
    id: str
    book_id: str
    student_id: str
    borrowed_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    returned_at: Optional[datetime] = None

    def create_book_checked_out_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="BookCheckedOut",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "checkout_id": self.id,
                "book_id": self.book_id,
                "student_id": self.student_id
            }
        )

    def create_book_returned_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="BookReturned",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "checkout_id": self.id,
                "book_id": self.book_id,
                "student_id": self.student_id
            }
        )
