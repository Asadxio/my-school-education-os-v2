import os
import json
from datetime import datetime, UTC
from sqlalchemy import Column, String, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
import logging
audit_logger = logging.getLogger("audit")
from confluent_kafka import Producer as KafkaProducer
import uuid
import logging

from src.shared.events.outbox import Base
AuditBase = declarative_base(metadata=Base.metadata)

class AuditLog(AuditBase):
    __tablename__ = 'audit_logs'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, index=True, nullable=False)
    user_id = Column(String, nullable=True)
    entity_name = Column(String, nullable=False)
    entity_id = Column(String, nullable=False)
    action = Column(String, nullable=False) # CREATE, UPDATE, DELETE
    changes = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC))

    # Phase 2 normalized audit columns
    organization_id = Column(String, index=True, nullable=True)
    entity_type = Column(String, nullable=True)
    old_value = Column(JSON, nullable=True)
    new_value = Column(JSON, nullable=True)
    performed_by = Column(String, nullable=True)
    performed_at = Column(DateTime, default=lambda: datetime.now(UTC))
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    actor_id = Column(String, nullable=True)
    correlation_id = Column(String, nullable=True, index=True)

KAFKA_BROKER = os.getenv("KAFKA_BROKERS", os.getenv("KAFKA_BROKER_URL", "kafka:29092"))
if os.getenv("TESTING") == "1":
    class MockKafkaProducer:
        def __init__(self, conf): pass
        def produce(self, topic, value): pass
    audit_producer = MockKafkaProducer({"bootstrap.servers": KAFKA_BROKER})
else:
    try:
        audit_producer = KafkaProducer(
            {"bootstrap.servers": KAFKA_BROKER}
        )
    except Exception:
        audit_logger.warning("Could not initialize Kafka Producer for audit logs", exc_info=True)
        audit_producer = None

def emit_audit_event(audit_log: AuditLog):
    if not audit_log.organization_id:
        audit_log.organization_id = audit_log.tenant_id
    if not audit_log.entity_type:
        audit_log.entity_type = audit_log.entity_name
    if not audit_log.performed_by:
        audit_log.performed_by = audit_log.user_id
    if not audit_log.performed_at:
        audit_log.performed_at = audit_log.timestamp

    # 1. Structured log to Loki (via platform_logger)
    log_data = {
        "audit_id": audit_log.id,
        "tenant_id": audit_log.tenant_id,
        "user_id": audit_log.user_id,
        "entity_name": audit_log.entity_name,
        "entity_id": audit_log.entity_id,
        "action": audit_log.action,
        "changes": audit_log.changes,
        "timestamp": audit_log.timestamp.isoformat() if audit_log.timestamp else datetime.now(UTC).isoformat(),
        "organization_id": audit_log.organization_id,
        "entity_type": audit_log.entity_type,
        "performed_by": audit_log.performed_by,
        "performed_at": audit_log.performed_at.isoformat() if audit_log.performed_at else None,
        "ip_address": audit_log.ip_address,
        "user_agent": audit_log.user_agent
    }
    audit_logger.info(f"AUDIT {audit_log.action} {audit_log.entity_name}", extra={"audit": log_data})
    
    # 2. Kafka audit topic
    if audit_producer:
        try:
            audit_producer.produce("audit_events", value=json.dumps(log_data).encode('utf-8'))
            # We don't flush immediately to avoid blocking, Kafka producer is async
        except Exception:
            audit_logger.error("Failed to send audit event to Kafka", exc_info=True)
