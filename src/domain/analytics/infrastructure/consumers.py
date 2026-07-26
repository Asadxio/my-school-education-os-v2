from src.shared.events.consumer import EventConsumer
from src.shared.events.envelope import EventEnvelope
import logging

logger = logging.getLogger(__name__)

class AnalyticsEventConsumer(EventConsumer):
    def __init__(self, session):
        super().__init__(session)
        self.data_lake_path = "data_lake.jsonl"

    def handle(self, event: EventEnvelope):
        logger.info(f"Analytics sinking event {event.event_type} (Correlation ID: {event.metadata.correlation_id}) to Data Lake.")
        
        sink_payload = {
            "event_id": event.metadata.event_id,
            "correlation_id": event.metadata.correlation_id,
            "timestamp": event.metadata.occurred_at.isoformat() if hasattr(event.metadata.occurred_at, 'isoformat') else event.metadata.occurred_at,
            "domain": event.topic.split(".")[0],
            "event_type": event.event_type,
            "data": event.payload
        }
        
        # Real file-based sink for the platform
        with open(self.data_lake_path, "a") as f:
            import json
            f.write(json.dumps(sink_payload) + "\n")

