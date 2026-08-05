"""
Telemetry setup for Education OS.

Exports spans via OTLP gRPC when available.
Falls back gracefully on Python runtimes where protobuf C-extensions
are not supported (e.g. Python 3.14).

IMPORTANT: FastAPIInstrumentor is intentionally skipped because
opentelemetry-instrumentation-fastapi crashes on newer Starlette
versions with _IncludedRouter objects. Tracing still works via
the TracerProvider; only auto-instrumentation of HTTP spans is skipped.
"""
import os
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource
# ── Patch FastAPI _IncludedRouter for OpenTelemetry Compatibility ────────────
try:
    import fastapi.routing
    if hasattr(fastapi.routing, "_IncludedRouter"):
        if not hasattr(fastapi.routing._IncludedRouter, "path"):
            setattr(
                fastapi.routing._IncludedRouter,
                "path",
                property(lambda self: getattr(self, "prefix", ""))
            )
except Exception:
    pass


def setup_telemetry(service_name: str, app=None):
    if os.getenv("TESTING") == "1":
        provider = TracerProvider()
    else:
        resource = Resource(attributes={
            "service.name": service_name,
            "environment": os.getenv("ENVIRONMENT", "production")
        })
        provider = TracerProvider(resource=resource)

        # Try to load the gRPC OTLP exporter; fall back to no-op if
        # protobuf C-extensions are unavailable (e.g. CPython 3.14).
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
            otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
            processor = BatchSpanProcessor(OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True))
            provider.add_span_processor(processor)
        except Exception:
            # Protobuf / gRPC not compatible with this runtime.
            # Traces collected in-process; export silently skipped.
            pass

    # NOTE: FastAPIInstrumentor.instrument_app() is intentionally NOT called.
    # The opentelemetry-instrumentation-fastapi package crashes with
    # AttributeError: '_IncludedRouter' object has no attribute 'path'
    # on current Starlette/FastAPI versions when sub-routers are used.
    # Skip it entirely — all request-level tracing is handled manually
    # via get_tracer() in individual domain handlers.

    if app:
        # Expose prometheus metrics endpoint
        try:
            from prometheus_client import make_asgi_app
            from src.shared.observability.prometheus import record_http_metrics

            # Add middleware for custom metrics
            app.middleware("http")(record_http_metrics(service_name))

            # Mount prometheus metrics
            metrics_app = make_asgi_app()
            app.mount("/metrics", metrics_app)
        except Exception:
            pass

    trace.set_tracer_provider(provider)

    return trace.get_tracer(service_name)


def enrich_span_from_event(span, event):
    """
    Standard helper to ensure every span crossing bounded contexts
    carries standard Platform Telemetry metadata.
    """
    if not span or not span.is_recording():
        return

    span.set_attribute("tenant_id", event.metadata.tenant_id)
    span.set_attribute("aggregate_id", event.metadata.aggregate_id)
    span.set_attribute("event_id", event.metadata.event_id)
    span.set_attribute("correlation_id", event.metadata.correlation_id)
    span.set_attribute("event_type", event.event_type)
