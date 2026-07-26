from prometheus_client import Counter, Histogram
import time
from fastapi import Request

# Define global metrics for the platform
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "endpoint", "http_status", "service", "tenant"]
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "endpoint", "service", "tenant"]
)

DOMAIN_EVENT_PUBLISHED = Counter(
    "domain_events_published_total",
    "Total domain events published to outbox",
    ["topic", "event_type", "service", "tenant"]
)

DOMAIN_EVENT_CONSUMED = Counter(
    "domain_events_consumed_total",
    "Total domain events consumed from inbox",
    ["topic", "event_type", "service", "status", "tenant"]
)

def record_http_metrics(service_name: str):
    """FastAPI Middleware to record HTTP metrics."""
    async def middleware(request: Request, call_next):
        from src.shared.auth.tenant import TenantContext
        method = request.method
        endpoint = request.url.path
        
        start_time = time.time()
        response = await call_next(request)
        duration = time.time() - start_time
        
        status_code = str(response.status_code)
        tenant_id = TenantContext.get_tenant_id() or "unknown"
        
        REQUEST_COUNT.labels(
            method=method, 
            endpoint=endpoint, 
            http_status=status_code, 
            service=service_name,
            tenant=tenant_id
        ).inc()
        
        REQUEST_LATENCY.labels(
            method=method, 
            endpoint=endpoint, 
            service=service_name,
            tenant=tenant_id
        ).observe(duration)
        
        return response
    return middleware

from prometheus_client import Gauge

# DB connection pool
DB_POOL_SIZE = Gauge(
    "db_pool_size",
    "Total database connection pool size",
    ["service"]
)

DB_POOL_CHECKED_OUT = Gauge(
    "db_pool_checked_out",
    "Number of database connections currently checked out",
    ["service"]
)

# Cache hit/miss counters
CACHE_HITS = Counter(
    "cache_hits_total",
    "Total cache hits",
    ["service", "tenant"]
)

CACHE_MISSES = Counter(
    "cache_misses_total",
    "Total cache misses",
    ["service", "tenant"]
)

# Queue processing latency
QUEUE_PROCESSING_LATENCY = Histogram(
    "queue_processing_latency_seconds",
    "Time taken to process a queue message",
    ["worker", "status"],
    buckets=(0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0, 5.0)
)

# Storage operation latency
STORAGE_OPERATION_LATENCY = Histogram(
    "storage_operation_latency_seconds",
    "Time taken for a storage operation",
    ["operation", "provider"],
    buckets=(0.001, 0.01, 0.1, 0.5, 1.0, 5.0, 30.0)
)

# Worker uptime
WORKER_UPTIME = Gauge(
    "worker_uptime_seconds",
    "Worker process uptime in seconds",
    ["worker"]
)

# Circuit breaker state: 0=OPEN, 0.5=HALF_OPEN, 1.0=CLOSED
CIRCUIT_BREAKER_STATE = Gauge(
    "circuit_breaker_state",
    "Current circuit breaker state (1=CLOSED, 0.5=HALF_OPEN, 0=OPEN)",
    ["dependency"]
)

# Build info metric (informational)
from prometheus_client import Info
BUILD_INFO = Info(
    "application_build",
    "Application build information"
)

# Event Consumer Metrics
EVENTS_PROCESSED_TOTAL = Counter(
    "events_processed_total",
    "Total events successfully processed by consumers",
    ["consumer", "event_type", "tenant"]
)

EVENTS_FAILED_TOTAL = Counter(
    "events_failed_total",
    "Total events that failed processing by consumers",
    ["consumer", "event_type", "tenant"]
)

EVENTS_RETRIED_TOTAL = Counter(
    "events_retried_total",
    "Total events retried by consumers",
    ["consumer", "event_type", "tenant"]
)

EVENT_PROCESSING_DURATION_SECONDS = Histogram(
    "event_processing_duration_seconds",
    "Time taken to process an event",
    ["consumer", "event_type", "tenant"]
)
