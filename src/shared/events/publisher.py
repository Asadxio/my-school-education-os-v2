from typing import Protocol
from src.shared.events.envelope import EventEnvelope

class IEventPublisher(Protocol):
    """Standard interface for publishing events."""
    def publish(self, envelope: EventEnvelope) -> None:
        ...

class KafkaEventPublisher(IEventPublisher):
    """Kafka implementation of IEventPublisher."""
    def __init__(self, broker_url: str):
        self.broker_url = broker_url
        # In real code, initialize confluent_kafka Producer here

    def publish(self, envelope: EventEnvelope) -> None:
        # In real code, serialize envelope and send to Kafka
        pass
