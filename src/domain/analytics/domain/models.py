from dataclasses import dataclass, field
import uuid
from datetime import datetime, UTC
from src.shared.events.envelope import EventEnvelope
from src.shared.events.registry import EventRegistry

@dataclass
class Report:
    id: str
    report_type: str
    generated_by: str
    s3_key: str
    generated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def create_report_generated_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="ReportGenerated",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "report_id": self.id,
                "report_type": self.report_type,
                "generated_by": self.generated_by,
                "s3_key": self.s3_key
            }
        )
