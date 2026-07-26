from src.domain.analytics.domain.events import create_analytics_completed_event
from src.domain.analytics.infrastructure.repositories import AnalyticsRepository
from src.shared.events.envelope import EventEnvelope
from src.shared.events.inbox import InboxMessage
from datetime import datetime, UTC

class AnalyticsService:
    def __init__(self, repository: AnalyticsRepository):
        self.repository = repository

    def handle_notification_dispatched(self, event: EventEnvelope) -> None:
        """Consumer logic for NotificationDispatched event."""
        metric_name = "total_notifications_dispatched"
        
        # 1. Idempotency Inbox Record
        inbox_msg = InboxMessage(
            id=event.metadata.event_id,
            consumer="analytics",
            topic=event.topic,
            event_type=event.event_type,
            payload=event.payload,
            processed_at=datetime.now(UTC)
        )

        # 2. Emit AnalyticsCompleted Event (will carry the new aggregated value)
        outbox_event = create_analytics_completed_event(
            metric_name=metric_name,
            new_value=0, # Populated accurately by repository
            correlation_id=event.metadata.correlation_id,
            causation_id=event.metadata.event_id
        )

        # 3. Apply projection atomically
        self.repository.update_projection(metric_name, inbox_msg, outbox_event)
