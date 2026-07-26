"""
Rate Limiter for Education OS.

Primary: Redis-backed sliding window (ZSet per key).
Fallback: In-memory deque-based sliding window (single-process only).

Falls back automatically when Redis is unavailable — logs a warning.
FastAPI middleware: RateLimitMiddleware — returns 429 with Retry-After header.
"""
from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Sliding window rate limiter.

    Args:
        requests:        Maximum requests allowed within `window_seconds`.
        window_seconds:  Duration of the sliding window.
        redis_client:    Optional redis.Redis instance. Falls back to in-memory if None.
    """

    def __init__(
        self,
        requests: int = 100,
        window_seconds: int = 60,
        redis_client=None,
    ):
        self.requests = requests
        self.window_seconds = window_seconds
        self._redis = redis_client
        self._memory: dict[str, deque] = defaultdict(deque)
        self._lock = Lock()

    def is_allowed(self, key: str) -> tuple[bool, int]:
        """
        Check if request is allowed for `key`.
        Returns (allowed: bool, retry_after_seconds: int).
        """
        if self._redis is not None:
            try:
                return self._redis_check(key)
            except Exception as exc:
                logger.warning(
                    "Redis rate limiter unavailable, falling back to in-memory",
                    extra={"error": str(exc)},
                )
                self._redis = None  # stop retrying Redis until next startup

        return self._memory_check(key)

    # ── Redis implementation (sliding window with ZSet) ───────────────────────

    def _redis_check(self, key: str) -> tuple[bool, int]:
        import redis as redis_module

        now = time.time()
        window_start = now - self.window_seconds
        pipe_key = f"rate_limit:{key}"

        pipe = self._redis.pipeline()
        pipe.zremrangebyscore(pipe_key, 0, window_start)
        pipe.zcard(pipe_key)
        pipe.zadd(pipe_key, {str(now): now})
        pipe.expire(pipe_key, self.window_seconds + 1)
        results = pipe.execute()

        current_count = results[1]  # count before adding current request
        if current_count >= self.requests:
            # Undo the zadd — we denied this request
            self._redis.zrem(pipe_key, str(now))
            return False, self.window_seconds
        return True, 0

    # ── In-memory fallback (sliding window with deque) ────────────────────────

    def _memory_check(self, key: str) -> tuple[bool, int]:
        now = time.time()
        window_start = now - self.window_seconds

        with self._lock:
            dq = self._memory[key]
            # Evict expired timestamps
            while dq and dq[0] <= window_start:
                dq.popleft()

            if len(dq) >= self.requests:
                return False, self.window_seconds

            dq.append(now)
            return True, 0


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware wrapping RateLimiter.

    Rate-limit key is derived from:
      1. Authorization header (authenticated key)
      2. X-Real-IP header
      3. Client IP from request.client
    
    Returns 429 with Retry-After header when limit exceeded.
    Skips rate limiting for /health, /liveness, /readiness, /startup, /version, /metrics.
    """

    EXEMPT_PATHS = frozenset({"/health", "/liveness", "/readiness", "/startup", "/version", "/metrics"})

    def __init__(self, app, requests: int = 100, window_seconds: int = 60, redis_client=None):
        super().__init__(app)
        self._limiter = RateLimiter(requests=requests, window_seconds=window_seconds, redis_client=redis_client)

    async def dispatch(self, request: Request, call_next) -> Response:
        import os
        if os.getenv("TESTING") == "1" or request.url.path in self.EXEMPT_PATHS or request.url.path.startswith("/metrics"):
            return await call_next(request)

        # Determine rate-limit key
        auth = request.headers.get("Authorization", "")
        if auth:
            limit_key = f"auth:{hash(auth)}"
        else:
            limit_key = (
                request.headers.get("X-Real-IP")
                or (request.client.host if request.client else "unknown")
            )

        allowed, retry_after = self._limiter.is_allowed(limit_key)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too Many Requests"},
                headers={"Retry-After": str(retry_after)},
            )

        return await call_next(request)
