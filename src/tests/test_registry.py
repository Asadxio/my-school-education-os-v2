import pytest
import os
from src.shared.events.registry import EventRegistry, EventDefinition, SchemaDefinition

def test_registry_consistency():
    """
    Validates that the EventRegistry is consistent and complies with the Architecture Constitution.
    """
    registry = EventRegistry._events

    # Ensure registry is not empty
    assert len(registry) > 0, "EventRegistry is empty."

    seen_schemas = set()

    for event_name, definition in registry.items():
        # 1. Owner exists
        assert definition.owner, f"Event {event_name} must have an owner."
        
        # 2. Consumers list exists (can be empty, but must be a list)
        assert isinstance(definition.consumers, list), f"Event {event_name} consumers must be a list."

        # 3. Schema path exists
        schema = definition.event_schema
        schema_path = os.path.join(os.getcwd(), schema.location)
        assert os.path.exists(schema_path), f"Schema path for {event_name} does not exist: {schema_path}"

        # 4. Version uniqueness (a schema location should map uniquely to a specific version of an event)
        schema_key = f"{definition.topic}.{definition.event_type}.{schema.version}"
        assert schema_key not in seen_schemas, f"Duplicate schema version detected: {schema_key}"
        seen_schemas.add(schema_key)
