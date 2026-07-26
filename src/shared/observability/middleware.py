"""
Request Context Middleware for Education OS.

For every HTTP request:
 - Generates or propagates X-Request-ID (UUID4)
 - Propagates X-Correlation-ID from incoming headers or generates one
 - Stores both in contextvars for structured log enrichment
 - Injects both into the response headers
 - Logs structured request entry (method, path, client IP)
 - Logs structured response (status, duration_ms)
"""
import uuid
import time
import logging
from contextvars import ContextVar
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("platform.request")

# Module-level ContextVars — propagated to async tasks and threadpool workers
request_id_var: ContextVar[str] = ContextVar("request_id", default="")
correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="")


def get_request_id() -> str:
    return request_id_var.get()


def get_correlation_id() -> str:
    return correlation_id_var.get()


class RequestContextMiddleware(BaseHTTPMiddleware):
    """
    Attaches a unique request_id and correlation_id to every request.
    Both IDs are available via contextvars throughout the request lifecycle.
    Both are emitted in response headers for client-side tracing.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # Resolve or generate request ID
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        correlation_id = request.headers.get("X-Correlation-ID") or request_id

        # Store in contextvars
        token_rid = request_id_var.set(request_id)
        token_cid = correlation_id_var.set(correlation_id)

        start_time = time.monotonic()
        client_ip = request.client.host if request.client else "unknown"

        logger.info(
            "Request received",
            extra={
                "request_id": request_id,
                "correlation_id": correlation_id,
                "http_method": request.method,
                "request_path": request.url.path,
                "client_ip": client_ip,
            },
        )

        try:
            response = await call_next(request)
        except Exception as exc:
            duration_ms = (time.monotonic() - start_time) * 1000
            logger.error(
                "Request failed with unhandled exception",
                extra={
                    "request_id": request_id,
                    "correlation_id": correlation_id,
                    "http_method": request.method,
                    "request_path": request.url.path,
                    "duration_ms": round(duration_ms, 2),
                },
                exc_info=exc,
            )
            raise
        finally:
            request_id_var.reset(token_rid)
            correlation_id_var.reset(token_cid)

        duration_ms = (time.monotonic() - start_time) * 1000

        logger.info(
            "Request completed",
            extra={
                "request_id": request_id,
                "correlation_id": correlation_id,
                "http_method": request.method,
                "request_path": request.url.path,
                "http_status": response.status_code,
                "duration_ms": round(duration_ms, 2),
            },
        )

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Correlation-ID"] = correlation_id
        return response
