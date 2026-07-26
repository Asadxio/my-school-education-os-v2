"""
Security Headers Middleware for Education OS.

Applies OWASP-recommended HTTP security headers to every response.
All header values are configurable via SecuritySettings.
Provides defense-in-depth alongside Nginx upstream headers.
"""
import logging
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Injects production-grade HTTP security headers into every response.

    Headers applied:
      - Strict-Transport-Security (HSTS)
      - X-Content-Type-Options
      - X-Frame-Options
      - Referrer-Policy
      - Permissions-Policy
      - Content-Security-Policy (configurable)
      - X-XSS-Protection (legacy browsers)
    """

    def __init__(
        self,
        app,
        hsts_max_age: int = 31536000,
        csp_policy: str = "default-src 'self'; object-src 'none'; frame-ancestors 'none';",
    ):
        super().__init__(app)
        self.hsts_max_age = hsts_max_age
        self.csp_policy = csp_policy

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)

        # HSTS — only meaningful over TLS; included for completeness
        response.headers["Strict-Transport-Security"] = (
            f"max-age={self.hsts_max_age}; includeSubDomains; preload"
        )
        # Prevent MIME-type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"
        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"
        # Control referrer information leakage
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        # Disable browser features not required by the API
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
        )
        # Content Security Policy
        response.headers["Content-Security-Policy"] = self.csp_policy
        # Legacy XSS protection header (belt-and-suspenders)
        response.headers["X-XSS-Protection"] = "1; mode=block"
        # Do not expose server technology
        response.headers["Server"] = "education-os"

        return response
