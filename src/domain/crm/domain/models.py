from dataclasses import dataclass
from typing import Optional
from src.shared.events.envelope import EventEnvelope


@dataclass
class Lead:
    id: str
    first_name: str
    last_name: str
    email: str
    source: str
    status: str  # new | contacted | qualified | converted | lost

    def event_created(self, corr: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="LeadCreated",
            aggregate_id=self.id,
            correlation_id=corr,
            payload={"lead_id": self.id, "first_name": self.first_name,
                     "last_name": self.last_name, "email": self.email,
                     "source": self.source, "status": self.status},
        )

    def event_updated(self, corr: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="LeadUpdated",
            aggregate_id=self.id,
            correlation_id=corr,
            payload={"lead_id": self.id, "first_name": self.first_name,
                     "last_name": self.last_name, "email": self.email,
                     "source": self.source, "status": self.status},
        )

    def event_deleted(self, corr: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="LeadDeleted",
            aggregate_id=self.id,
            correlation_id=corr,
            payload={"lead_id": self.id},
        )


@dataclass
class Enquiry:
    id: str
    lead_id: str
    message: str
    channel: str  # email | phone | walk-in

    def event_created(self, corr: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="EnquiryCreated",
            aggregate_id=self.id,
            correlation_id=corr,
            payload={"enquiry_id": self.id, "lead_id": self.lead_id,
                     "message": self.message, "channel": self.channel},
        )


@dataclass
class FollowUp:
    id: str
    lead_id: str
    notes: str
    scheduled_at: str   # ISO-8601 string

    def event_scheduled(self, corr: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="FollowUpScheduled",
            aggregate_id=self.id,
            correlation_id=corr,
            payload={"followup_id": self.id, "lead_id": self.lead_id,
                     "notes": self.notes, "scheduled_at": self.scheduled_at},
        )
