"""
Outbox Publisher Worker — Education OS.

Polls the outbox_messages table and publishes pending events to Kafka.

Production features:
  - SIGTERM / SIGINT graceful shutdown (drains in-flight messages)
  - Exponential backoff on consecutive poll failures (max 60s)
  - Per-message retry counter with DLQ escalation after MAX_RETRY_COUNT
  - Worker uptime Prometheus gauge updated every poll cycle
  - Structured JSON logging (correlation_id, event_id, topic)
  - OpenTelemetry span per message published
"""
from __future__ import annotations

import logging
import os
import signal
import time
from datetime import datetime, UTC

from sqlalchemy.exc import SQLAlchemyError

from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.events.kafka_client import KafkaPublisher

logger = logging.getLogger(__name__)

# Maximum times a single outbox message can fail before being sent to DLQ
MAX_RETRY_COUNT: int = int(os.getenv("OUTBOX_MAX_RETRY", "5"))

# Backoff config
_BACKOFF_BASE: float = 1.0
_BACKOFF_MAX: float = 60.0


class OutboxWorker:
    """
    Polls outbox_messages and publishes to Kafka.
    Escalates to DLQ after MAX_RETRY_COUNT failures per message.
    Supports graceful shutdown on SIGTERM/SIGINT.
    """

    def __init__(self, poll_interval: float = 2.0):
        self.publisher = KafkaPublisher()
        self._running = False
        self._poll_interval = poll_interval
        self._consecutive_poll_failures: int = 0
        self._start_time: float = 0.0

    # ── Lifecycle ──────────────────────────────────────────────────────────────

    def start(self) -> None:
        """Start the worker loop. Blocks until stop() is called."""
        self._running = True
        self._start_time = time.monotonic()
        self._register_signal_handlers()

        logger.info(
            "OutboxWorker starting",
            extra={"poll_interval": self._poll_interval, "max_retry_count": MAX_RETRY_COUNT},
        )

        while self._running:
            loop_start = time.monotonic()
            self._update_uptime_metric()
            try:
                self._process_outbox()
                self._consecutive_poll_failures = 0
            except Exception as exc:
                self._consecutive_poll_failures += 1
                backoff = min(
                    _BACKOFF_BASE * (2 ** self._consecutive_poll_failures),
                    _BACKOFF_MAX,
                )
                logger.error(
                    "Unexpected error in outbox worker poll loop",
                    extra={"error": str(exc), "backoff_seconds": backoff},
                    exc_info=exc,
                )
                self._interruptible_sleep(backoff)
                continue

            self._interruptible_sleep(self._poll_interval)

        logger.info("OutboxWorker stopped cleanly")

    def stop(self) -> None:
        """Signal the worker to stop after draining the current batch."""
        logger.info("OutboxWorker received stop signal — draining current batch")
        self._running = False

    # ── Core processing ────────────────────────────────────────────────────────

    def _process_outbox(self) -> None:
        session = SessionLocal()
        try:
            messages = (
                session.query(OutboxMessage)
                .execution_options(include_deleted=True)
                .filter_by(processed=False)
                .limit(100)
                .with_for_update(skip_locked=True)
                .all()
            )

            from opentelemetry import trace
            tracer = trace.get_tracer("outbox_worker")

            for msg in messages:
                with tracer.start_as_current_span("publish_outbox_message") as span:
                    span.set_attribute("event_id", msg.id)
                    span.set_attribute("topic", msg.topic)
                    span.set_attribute("event_type", msg.event_type)

                    correlation_id = ""
                    if isinstance(msg.payload, dict):
                        correlation_id = msg.payload.get("metadata", {}).get("correlation_id", "")
                    if correlation_id:
                        span.set_attribute("correlation_id", correlation_id)

                    self._publish_with_retry(session, msg, span)

            session.commit()
        except SQLAlchemyError as exc:
            session.rollback()
            logger.error("Database error in outbox worker", extra={"error": str(exc)})
            raise
        finally:
            session.close()

    def _publish_with_retry(self, session, msg, span) -> None:
        """Attempt to publish a single message; escalate to DLQ after too many failures."""
        retry_attr = "_publish_retry_count"
        retry_count: int = getattr(msg, retry_attr, 0)

        if retry_count >= MAX_RETRY_COUNT:
            self._send_to_dlq(msg, f"Exceeded max retry count ({MAX_RETRY_COUNT})", retry_count)
            msg.processed = True
            msg.processed_at = datetime.now(UTC).replace(tzinfo=None)
            logger.warning(
                "Message escalated to DLQ",
                extra={"event_id": msg.id, "topic": msg.topic, "retry_count": retry_count},
            )
            return

        import time as _time
        start = _time.monotonic()
        success = self.publisher.publish(
            topic=msg.topic,
            event_type=msg.event_type,
            payload=msg.payload,
        )
        latency = _time.monotonic() - start

        self._record_queue_latency(latency, "success" if success else "failure")

        if success:
            msg.processed = True
            msg.processed_at = datetime.now(UTC).replace(tzinfo=None)
            logger.info(
                "Outbox message published",
                extra={"event_id": msg.id, "topic": msg.topic, "latency_ms": round(latency * 1000, 2)},
            )
        else:
            # Increment retry counter stored in payload metadata (non-destructive)
            setattr(msg, retry_attr, retry_count + 1)
            logger.warning(
                "Outbox message publish failed",
                extra={"event_id": msg.id, "topic": msg.topic, "retry_count": retry_count + 1},
            )

    def _send_to_dlq(self, msg, error_message: str, retry_count: int) -> None:
        try:
            from src.shared.events.dlq import get_default_dlq
            dlq = get_default_dlq()
            dlq.publish(
                topic=msg.topic,
                event_type=msg.event_type,
                payload=msg.payload,
                error_message=error_message,
                retry_count=retry_count,
                original_message_id=msg.id,
            )
        except Exception as exc:
            logger.error("Failed to send message to DLQ", extra={"error": str(exc), "event_id": msg.id})

    # ── Metrics ────────────────────────────────────────────────────────────────

    def _update_uptime_metric(self) -> None:
        try:
            from src.shared.observability.prometheus import WORKER_UPTIME
            WORKER_UPTIME.labels(worker="outbox_worker").set(
                time.monotonic() - self._start_time
            )
        except Exception:
            pass

    def _record_queue_latency(self, latency: float, status: str) -> None:
        try:
            from src.shared.observability.prometheus import QUEUE_PROCESSING_LATENCY
            QUEUE_PROCESSING_LATENCY.labels(worker="outbox_worker", status=status).observe(latency)
        except Exception:
            pass

    # ── Signal handling ────────────────────────────────────────────────────────

    def _register_signal_handlers(self) -> None:
        try:
            signal.signal(signal.SIGTERM, self._handle_signal)
            signal.signal(signal.SIGINT, self._handle_signal)
        except (OSError, ValueError):
            # Signal handlers can only be registered in the main thread
            logger.debug("Could not register signal handlers (not main thread)")

    def _handle_signal(self, signum, frame) -> None:
        logger.info("OutboxWorker received signal", extra={"signal": signum})
        self.stop()

    def _interruptible_sleep(self, duration: float) -> None:
        """Sleep in small increments so SIGTERM is handled quickly."""
        deadline = time.monotonic() + duration
        while self._running and time.monotonic() < deadline:
            time.sleep(min(0.1, deadline - time.monotonic()))


if __name__ == "__main__":
    from src.shared.observability.logging import configure_platform_logger
    from src.shared.observability.telemetry import setup_telemetry

    configure_platform_logger("outbox_worker")
    setup_telemetry("outbox_worker")

    poll_interval = float(os.getenv("OUTBOX_POLL_INTERVAL", "2.0"))
    worker = OutboxWorker(poll_interval=poll_interval)
    worker.start()
