from typing import Any, Dict, Optional
from datetime import datetime, UTC
from pydantic import Field
from src.shared.core.base import EnterpriseBaseModel
from src.shared.ids.generate import generate_id

from src.shared.auth.tenant import TenantContext

class EventMetadata(EnterpriseBaseModel):
    """Metadata for all domain events."""
    event_id: str = Field(default_factory=generate_id)
    correlation_id: str
    causation_id: Optional[str] = None
    aggregate_id: str
    tenant_id: str = Field(default_factory=TenantContext.get_tenant_id)
    organization_id: Optional[str] = None
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    version: str
    event_version: str = "v1"
    schema_version: str = "1.0.0"
    producer: str = "core_platform"
    owner: str = "core_platform"
    consumers: list[str] = Field(default_factory=list)
    idempotency_key: str = Field(default_factory=generate_id)
    schema_location: str = "schemas/default.json"

class EventEnvelope(EnterpriseBaseModel):
    """The standard wrapper for all events sent to the Event Bus (Kafka)."""
    topic: str
    event_type: str
    metadata: EventMetadata
    payload: Dict[str, Any]
    headers: Dict[str, str] = Field(default_factory=dict)

    @classmethod
    def create(cls, event_type: str, payload: Dict[str, Any], correlation_id: str, aggregate_id: str) -> "EventEnvelope":
        from src.shared.events.registry import EventRegistry
        definition = EventRegistry.get(event_type)
        metadata = EventMetadata(
            correlation_id=correlation_id,
            aggregate_id=aggregate_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        )
        headers = {}
        try:
            from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
            TraceContextTextMapPropagator().inject(headers)
        except Exception:
            pass
        return cls(
            topic=definition.topic,
            event_type=event_type,
            metadata=metadata,
            payload=payload,
            headers=headers
        )
