from sqlalchemy.orm import Session
from src.domain.analytics.domain.models import Report
from src.domain.analytics.infrastructure.models import ReportModel
from src.shared.events.outbox import OutboxMessage
from src.shared.events.envelope import EventEnvelope

class AnalyticsRepository:
    def __init__(self, session: Session):
        self.session = session

    def save_report(self, report: Report, event: EventEnvelope):
        model = ReportModel(
            id=report.id,
            report_type=report.report_type,
            generated_by=report.generated_by,
            s3_key=report.s3_key,
            generated_at=report.generated_at
        )
        outbox_msg = OutboxMessage(
            id=event.metadata.event_id,
            topic=event.topic,
            event_type=event.event_type,
            payload=__import__("json").loads(event.json())
        )
        self.session.add(model)
        self.session.add(outbox_msg)
        self.session.commit()
