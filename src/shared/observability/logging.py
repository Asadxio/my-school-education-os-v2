import logging
import json
import datetime
import os
from opentelemetry import trace

class PlatformJSONFormatter(logging.Formatter):
    """
    Standard JSON logging formatter enforcing Platform Observability rules.
    Every log entry includes:
    - timestamp, service, environment
    - OTEL correlation_id, trace_id, span_id
    - Contextual business metadata if injected (event_type, aggregate_id, tenant_id)
    """
    def __init__(self, service_name: str, environment: str = "production"):
        super().__init__()
        self.service_name = service_name
        self.environment = environment

    def format(self, record):
        span = trace.get_current_span()
        span_context = span.get_span_context() if span else None
        
        trace_id = format(span_context.trace_id, "032x") if span_context and span_context.is_valid else ""
        span_id = format(span_context.span_id, "016x") if span_context and span_context.is_valid else ""
        
        # Try to extract correlation_id from span attributes or record
        # In OTEL Python, span attributes are private, but we assume middleware injects into LogRecord
        correlation_id = getattr(record, "correlation_id", "")
        
        # Pull request/correlation IDs from context vars if available
        try:
            from src.shared.observability.middleware import get_request_id, get_correlation_id
            request_id = get_request_id() or getattr(record, "request_id", "")
            if not correlation_id:
                correlation_id = get_correlation_id() or getattr(record, "correlation_id", "")
        except ImportError:
            request_id = getattr(record, "request_id", "")
            
        event_type = getattr(record, "event_type", "")
        aggregate_id = getattr(record, "aggregate_id", "")
        tenant_id = getattr(record, "tenant_id", "default")

        log_obj = {
            "timestamp": datetime.datetime.fromtimestamp(record.created, datetime.UTC).isoformat(),
            "service": self.service_name,
            "environment": self.environment,
            "severity": record.levelname,
            "message": record.getMessage(),
            "trace_id": trace_id,
            "span_id": span_id,
            "request_id": request_id,
            "correlation_id": correlation_id,
            "event_type": event_type,
            "aggregate_id": aggregate_id,
            "tenant_id": tenant_id
        }
        
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
            
        return json.dumps(log_obj)

def configure_platform_logger(service_name: str, environment: str = "production") -> logging.Logger:
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Avoid duplicate handlers on root logger
    if not root_logger.handlers:
        handler = logging.StreamHandler()
        if os.getenv("ENVIRONMENT", "development") == "production":
            formatter = PlatformJSONFormatter(service_name, environment)
        else:
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)
        
    logger = logging.getLogger(service_name)
    logger.setLevel(logging.INFO)
    return logger
