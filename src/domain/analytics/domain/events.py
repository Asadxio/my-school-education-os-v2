from src.shared.events.envelope import EventEnvelope, EventMetadata
from src.shared.events.registry import EventRegistry

def create_analytics_completed_event(
    metric_name: str,
    new_value: int,
    correlation_id: str,
    causation_id: str
) -> EventEnvelope:
    """Factory for AnalyticsCompleted event."""
    definition = EventRegistry.get("AnalyticsCompleted")
    
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=correlation_id,
            causation_id=causation_id,
            aggregate_id=metric_name,  # The metric acts as the logical aggregate
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload={
            "metric_name": metric_name,
            "new_value": new_value
        }
    )
