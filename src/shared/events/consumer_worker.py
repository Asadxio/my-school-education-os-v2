"""
Event Consumer Worker — Education OS.

Subscribes to Kafka topics and routes events to domain handlers.

Production features:
  - SIGTERM / SIGINT graceful shutdown
  - Exponential backoff on transient errors
  - Dead-letter queue escalation on poison messages (after MAX_RETRY)
  - Worker uptime Prometheus gauge
  - OpenTelemetry context propagation from event headers
  - Structured JSON logging
"""
from __future__ import annotations

import logging
import os
import signal
import time
from typing import Any, Callable

from src.shared.events.kafka_client import KafkaSubscriber
from src.shared.events.registry import EventRegistry

logger = logging.getLogger(__name__)

MAX_RETRY_COUNT: int = int(os.getenv("CONSUMER_MAX_RETRY", "5"))
_BACKOFF_BASE: float = 1.0
_BACKOFF_MAX: float = 60.0

# Per-message retry tracking: message_key → retry_count
_retry_counts: dict[str, int] = {}


class ConsumerWorker:
    """
    Subscribes to Kafka topics and routes events to domain handlers.
    Escalates to DLQ after MAX_RETRY_COUNT failures per message.
    Supports graceful shutdown on SIGTERM/SIGINT.
    """

    def __init__(self, group_id: str, topics: list[str], consumer_handler):
        self.subscriber = KafkaSubscriber(group_id, topics)
        self.consumer_handler = consumer_handler
        self._running = False
        self._consecutive_errors: int = 0
        self._start_time: float = 0.0

    # ── Lifecycle ──────────────────────────────────────────────────────────────

    def start(self) -> None:
        """Start the consumer loop. Blocks until stop() is called."""
        self._running = True
        self._start_time = time.monotonic()
        self._register_signal_handlers()

        logger.info(
            "ConsumerWorker starting",
            extra={"group_id": getattr(self.subscriber, 'group_id', ''), "max_retry": MAX_RETRY_COUNT},
        )

        try:
            while self._running:
                self._update_uptime_metric()
                try:
                    self.subscriber.consume(self._process_event_safe, timeout=0.1)
                    self._consecutive_errors = 0
                except Exception as exc:
                    self._consecutive_errors += 1
                    backoff = min(
                        _BACKOFF_BASE * (2 ** self._consecutive_errors),
                        _BACKOFF_MAX,
                    )
                    logger.error(
                        "ConsumerWorker poll error",
                        extra={"error": str(exc), "backoff_seconds": backoff},
                        exc_info=exc,
                    )
                    self._interruptible_sleep(backoff)
        finally:
            self.subscriber.close()
            logger.info("ConsumerWorker stopped cleanly")

    def stop(self) -> None:
        """Signal the consumer to stop after current message processing."""
        logger.info("ConsumerWorker received stop signal")
        self._running = False

    # ── Processing ─────────────────────────────────────────────────────────────

    def _process_event_safe(self, raw_payload: dict[str, Any]) -> None:
        """
        Wrapper around _process_event that handles retries and DLQ escalation.
        """
        import json
        from jsonschema import validate, ValidationError

        event_type = raw_payload.get("event_type", "unknown")
        # Use a stable key based on payload content for retry tracking
        msg_key = raw_payload.get("metadata", {}).get("event_id", "") if isinstance(raw_payload.get("metadata"), dict) else ""
        if not msg_key:
            import hashlib
            msg_key = hashlib.md5(str(raw_payload).encode()).hexdigest()

        retry_count = _retry_counts.get(msg_key, 0)

        if retry_count >= MAX_RETRY_COUNT:
            logger.warning(
                "Poison message detected — escalating to DLQ",
                extra={"event_type": event_type, "msg_key": msg_key, "retry_count": retry_count},
            )
            self._send_to_dlq(event_type, raw_payload, "Poison message: exceeded max retry count", retry_count)
            _retry_counts.pop(msg_key, None)
            return

        # Schema validation
        definition = EventRegistry.get(event_type)
        if definition:
            try:
                schema_path = (
                    f"schemas/{definition.topic.split('.')[0]}/"
                    f"{definition.event_schema.location.split('/')[-1]}"
                )
                with open(schema_path) as f:
                    schema = json.load(f)
                validate(instance=raw_payload.get("payload", {}), schema=schema)
            except ValidationError as exc:
                logger.error(
                    "Schema validation failed",
                    extra={"event_type": event_type, "error": str(exc)},
                )
                self._send_to_dlq(event_type, raw_payload, f"Schema validation failed: {exc.message}", retry_count)
                _retry_counts.pop(msg_key, None)
                return
            except FileNotFoundError:
                logger.warning("Schema file not found — skipping validation", extra={"event_type": event_type})

        # Route to handler with OTEL context propagation
        start = time.monotonic()
        try:
            from src.shared.events.envelope import EventEnvelope
            env = EventEnvelope(**raw_payload)

            from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
            from opentelemetry import trace
            from src.shared.observability.telemetry import enrich_span_from_event

            parent_context = TraceContextTextMapPropagator().extract(carrier=env.headers)
            tracer = trace.get_tracer("consumer_worker")

            with tracer.start_as_current_span(f"consume_{env.event_type}", context=parent_context) as span:
                enrich_span_from_event(span, env)
                self.consumer_handler.process_event(raw_payload)

            latency = time.monotonic() - start
            self._record_queue_latency(latency, "success")
            _retry_counts.pop(msg_key, None)

        except Exception as exc:
            latency = time.monotonic() - start
            self._record_queue_latency(latency, "failure")
            _retry_counts[msg_key] = retry_count + 1
            logger.error(
                "ConsumerWorker event processing failed",
                extra={
                    "event_type": event_type,
                    "retry_count": retry_count + 1,
                    "error": str(exc),
                },
                exc_info=exc,
            )
            raise

    def _send_to_dlq(self, event_type: str, raw_payload: dict, error_message: str, retry_count: int) -> None:
        try:
            from src.shared.events.dlq import get_default_dlq
            dlq = get_default_dlq()
            dlq.publish(
                topic=raw_payload.get("topic", "unknown"),
                event_type=event_type,
                payload=raw_payload,
                error_message=error_message,
                retry_count=retry_count,
            )
        except Exception as exc:
            logger.error("Failed to send to DLQ", extra={"error": str(exc)})

    # ── Metrics ────────────────────────────────────────────────────────────────

    def _update_uptime_metric(self) -> None:
        try:
            from src.shared.observability.prometheus import WORKER_UPTIME
            WORKER_UPTIME.labels(worker="consumer_worker").set(
                time.monotonic() - self._start_time
            )
        except Exception:
            pass

    def _record_queue_latency(self, latency: float, status: str) -> None:
        try:
            from src.shared.observability.prometheus import QUEUE_PROCESSING_LATENCY
            QUEUE_PROCESSING_LATENCY.labels(worker="consumer_worker", status=status).observe(latency)
        except Exception:
            pass

    # ── Signal handling ────────────────────────────────────────────────────────

    def _register_signal_handlers(self) -> None:
        try:
            signal.signal(signal.SIGTERM, self._handle_signal)
            signal.signal(signal.SIGINT, self._handle_signal)
        except (OSError, ValueError):
            logger.debug("Could not register signal handlers (not main thread)")

    def _handle_signal(self, signum, frame) -> None:
        logger.info("ConsumerWorker received signal", extra={"signal": signum})
        self.stop()

    def _interruptible_sleep(self, duration: float) -> None:
        deadline = time.monotonic() + duration
        while self._running and time.monotonic() < deadline:
            time.sleep(min(0.1, deadline - time.monotonic()))


if __name__ == "__main__":
    from src.shared.observability.logging import configure_platform_logger
    from src.shared.observability.telemetry import setup_telemetry
    from src.shared.events.outbox import SessionLocal
    from src.domain.finance.infrastructure.consumers import FinanceEventConsumer
    from src.domain.finance.domain.services import FinanceService
    from src.domain.finance.infrastructure.repositories import FinanceRepository
    from src.domain.admissions.infrastructure.consumers import AdmissionsEventConsumer
    from src.domain.admissions.application.services import AdmissionsService
    from src.domain.admissions.infrastructure.repositories import AdmissionsRepository

    configure_platform_logger("consumer_worker")
    setup_telemetry("consumer_worker")

    class MultiConsumer:
        def __init__(self, consumers):
            self.consumers = consumers

        def process_event(self, raw_payload):
            for c in self.consumers:
                try:
                    c.process_event(raw_payload)
                except Exception as exc:
                    logger.error(f"Consumer {c.__class__.__name__} failed: {exc}")
                    raise

    session = SessionLocal()
    finance_repo = FinanceRepository(session)
    finance_service = FinanceService(finance_repo)
    finance_consumer = FinanceEventConsumer(session, finance_service)

    admissions_repo = AdmissionsRepository(session)
    admissions_service = AdmissionsService(admissions_repo)
    admissions_consumer = AdmissionsEventConsumer(session, admissions_service)

    multi_consumer = MultiConsumer([finance_consumer, admissions_consumer])
    worker = ConsumerWorker(
        group_id="platform_group",
        topics=["crm.leads", "admissions.students"],
        consumer_handler=multi_consumer,
    )
    worker.start()
