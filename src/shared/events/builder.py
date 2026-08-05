"""
Outbox Event Envelope Builder — Phase 3.3 Gate 2.
=================================================
Provides a standardized 12-field envelope for all domain events published
to the transactional outbox. All cross-domain events MUST use build_envelope().

Fields (required):
  event_id        — UUID v4, globally unique event identifier
  event_type      — dot-notation string, e.g. "student.created"
  event_version   — semantic version string, e.g. "1.0"
  schema_version  — integer schema version for consumer migrations
  occurred_at     — ISO-8601 UTC timestamp
  tenant_id       — tenant this event belongs to
  organization_id — org within tenant (may equal tenant_id if single-org)
  correlation_id  — traces causal request chain (X-Correlation-ID header)
  causation_id    — ID of the event that caused this event (or request ID)
  producer        — producing bounded context name, e.g. "students"
  trace_id        — OpenTelemetry trace ID (empty string if not available)
  payload         — domain-specific event data dict

Usage:
    from src.shared.events.builder import build_envelope

    envelope = build_envelope(
        event_type="student.created",
        event_version="1.0",
        tenant_id=tenant_id,
        producer="students",
        payload={
            "student_id": student.id,
            "admission_number": student.admission_number,
        },
    )
    outbox_msg = OutboxMessage(
        id=envelope["event_id"],
        event_type=envelope["event_type"],
        payload=json.dumps(envelope),
        tenant_id=envelope["tenant_id"],
        ...
    )
"""
from __future__ import annotations

import uuid
from datetime import datetime, UTC
from typing import Any


def build_envelope(
    *,
    event_type: str,
    event_version: str,
    tenant_id: str,
    payload: dict[str, Any],
    producer: str,
    schema_version: int = 1,
    organization_id: str | None = None,
    correlation_id: str | None = None,
    causation_id: str | None = None,
    trace_id: str | None = None,
    event_id: str | None = None,
    occurred_at: str | None = None,
) -> dict[str, Any]:
    """
    Build a standardized 12-field outbox event envelope.

    All required fields enforced. Returns a dict ready to be JSON-serialized
    into OutboxMessage.payload.

    Args:
        event_type:      Dot-notation event name. e.g. "student.created"
        event_version:   SemVer string. e.g. "1.0"
        tenant_id:       Tenant that owns this event.
        payload:         Domain-specific data dict.
        producer:        Bounded context name. e.g. "students"
        schema_version:  Integer schema version (increment on breaking changes).
        organization_id: Organization within tenant. Defaults to tenant_id.
        correlation_id:  Propagated from request X-Correlation-ID header.
        causation_id:    ID of the event/request that caused this event.
        trace_id:        OpenTelemetry trace ID string.
        event_id:        Override generated UUID (for testing / idempotency).
        occurred_at:     Override ISO-8601 timestamp (for testing).

    Returns:
        dict with exactly the 12 required envelope fields + payload.

    Raises:
        ValueError: If any required argument is empty/None.
    """
    if not event_type:
        raise ValueError("event_type is required")
    if not event_version:
        raise ValueError("event_version is required")
    if not tenant_id:
        raise ValueError("tenant_id is required")
    if not producer:
        raise ValueError("producer is required")
    if payload is None:
        raise ValueError("payload is required (may be empty dict)")

    # Try to get correlation/trace from OpenTelemetry context
    _trace_id = trace_id or _get_otel_trace_id()
    _correlation_id = correlation_id or _get_correlation_id()

    return {
        "event_id": event_id or str(uuid.uuid4()),
        "event_type": event_type,
        "event_version": event_version,
        "schema_version": schema_version,
        "occurred_at": occurred_at or datetime.now(UTC).isoformat(),
        "tenant_id": tenant_id,
        "organization_id": organization_id or tenant_id,
        "correlation_id": _correlation_id,
        "causation_id": causation_id or "",
        "producer": producer,
        "trace_id": _trace_id,
        "payload": payload,
    }


def _get_otel_trace_id() -> str:
    """Extract OpenTelemetry trace ID if available. Returns empty string otherwise."""
    try:
        from opentelemetry import trace as otel_trace
        span = otel_trace.get_current_span()
        if span and span.is_recording():
            ctx = span.get_span_context()
            if ctx and ctx.is_valid:
                return format(ctx.trace_id, "032x")
    except Exception:
        pass
    return ""


def _get_correlation_id() -> str:
    """Get correlation ID from context variable if available."""
    try:
        from src.shared.auth.tenant import UserContext
        # Correlation ID may be stored in context by middleware
        corr = getattr(UserContext, "get_correlation_id", lambda: None)()
        return corr or ""
    except Exception:
        pass
    return ""


# ── Convenience: validate that an existing envelope has all required fields ──

REQUIRED_ENVELOPE_FIELDS = frozenset({
    "event_id", "event_type", "event_version", "schema_version",
    "occurred_at", "tenant_id", "organization_id",
    "correlation_id", "causation_id", "producer", "trace_id", "payload",
})


def validate_envelope(envelope: dict[str, Any]) -> list[str]:
    """
    Return list of missing field names in an envelope dict.
    Empty list means envelope is valid.
    """
    return [f for f in REQUIRED_ENVELOPE_FIELDS if f not in envelope]
