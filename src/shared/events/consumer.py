from sqlalchemy.orm import Session
from src.shared.events.inbox import InboxMessage
from src.shared.events.envelope import EventEnvelope
import logging
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.observability.prometheus import (
    EVENTS_PROCESSED_TOTAL, EVENTS_FAILED_TOTAL, EVENTS_RETRIED_TOTAL, EVENT_PROCESSING_DURATION_SECONDS
)

logger = logging.getLogger(__name__)

class EventConsumer:
    def __init__(self, session: Session):
        self.session = session

    def process_event(self, raw_event_dict: dict):
        import time as _time
        start_time = _time.time()
        
        event = EventEnvelope(**raw_event_dict)
        event_id = event.metadata.event_id
        tenant_id = event.metadata.tenant_id
        consumer_name = self.__class__.__name__

        try:
            with TenantContext.execute_in_tenant(tenant_id):
                UserContext.set_user_id("system_worker")

                existing = self.session.query(InboxMessage).filter(
                    InboxMessage.id == event_id,
                    InboxMessage.consumer == consumer_name
                ).with_for_update().first()
                if existing and existing.status == "PROCESSED":
                    logger.info(f"Event {event_id} already processed by {consumer_name}. Skipping.")
                    return

                if existing:
                    EVENTS_RETRIED_TOTAL.labels(consumer=consumer_name, event_type=event.event_type, tenant=tenant_id).inc()

                # Route to domain-specific handler
                self.handle(event)
                
                # Record scoped to consumer in inbox
                if existing:
                    existing.status = "PROCESSED"
                    existing.processed_at = __import__("datetime").datetime.now(__import__("datetime").UTC).replace(tzinfo=None)
                else:
                    inbox_msg = InboxMessage(
                        id=event_id,
                        consumer=consumer_name,
                        topic=event.topic,
                        event_type=event.event_type,
                        payload=__import__("json").loads(event.json()),
                        status="PROCESSED"
                    )
                    self.session.add(inbox_msg)
                
                self.session.commit()
                duration = _time.time() - start_time
                EVENTS_PROCESSED_TOTAL.labels(consumer=consumer_name, event_type=event.event_type, tenant=tenant_id).inc()
                EVENT_PROCESSING_DURATION_SECONDS.labels(consumer=consumer_name, event_type=event.event_type, tenant=tenant_id).observe(duration)
                logger.info(f"Successfully processed event {event_id} by {consumer_name}")
            
        except Exception as e:
            self.session.rollback()
            duration = _time.time() - start_time
            EVENTS_FAILED_TOTAL.labels(consumer=consumer_name, event_type=event.event_type, tenant=tenant_id).inc()
            EVENT_PROCESSING_DURATION_SECONDS.labels(consumer=consumer_name, event_type=event.event_type, tenant=tenant_id).observe(duration)
            logger.error(f"Failed to process event by {self.__class__.__name__}: {str(e)}")
            # Persist FAILED status in a separate transaction
            try:
                from src.shared.events.outbox import SessionLocal as FailSessionLocal
                fail_db = FailSessionLocal()
                try:
                    existing_fail = fail_db.query(InboxMessage).filter(
                        InboxMessage.id == event_id,
                        InboxMessage.consumer == consumer_name
                    ).first()
                    if existing_fail:
                        existing_fail.status = "FAILED"
                        existing_fail.processed_at = __import__("datetime").datetime.now(__import__("datetime").UTC).replace(tzinfo=None)
                    else:
                        inbox_msg = InboxMessage(
                            id=event_id,
                            consumer=consumer_name,
                            topic=event.topic,
                            event_type=event.event_type,
                            payload=__import__("json").loads(event.json()),
                            status="FAILED"
                        )
                        fail_db.add(inbox_msg)
                    fail_db.commit()
                finally:
                    fail_db.close()
            except Exception as fail_err:
                logger.error(f"Failed to write failure inbox record: {fail_err}")
            raise

    def handle(self, event: EventEnvelope):
        raise NotImplementedError("Subclasses must implement handle()")
