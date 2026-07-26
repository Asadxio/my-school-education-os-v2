from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
# In a real environment, we would use OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
import os

def setup_telemetry(service_name: str, app=None):
    resource = Resource(attributes={
        "service.name": service_name,
        "environment": os.getenv("ENVIRONMENT", "production")
    })
    
    provider = TracerProvider(resource=resource)
    
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

    # Use Jaeger/OTLP if available
    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
    processor = BatchSpanProcessor(OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True))
    provider.add_span_processor(processor)
    
    if app:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
        
        # Expose prometheus metrics endpoint
        from prometheus_client import make_asgi_app
        from src.shared.observability.prometheus import record_http_metrics
        
        # Add middleware for custom metrics
        app.middleware("http")(record_http_metrics(service_name))
        
        # Mount prometheus metrics
        metrics_app = make_asgi_app()
        app.mount("/metrics", metrics_app)
    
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
