"""
Security configuration sub-settings.
"""
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "base-uri 'self';"
)


class SecuritySettings(BaseSettings):
    jwt_jwks_url: Optional[str] = Field(default=None, alias="JWT_JWKS_URL")
    allowed_origins: str = Field(default="*", alias="ALLOWED_ORIGINS")
    trusted_hosts: str = Field(default="*", alias="TRUSTED_HOSTS")
    hsts_max_age: int = Field(default=31536000, alias="HSTS_MAX_AGE")
    csp_policy: str = Field(default=_DEFAULT_CSP, alias="CSP_POLICY")
    rate_limit_requests: int = Field(default=100, alias="RATE_LIMIT_REQUESTS")
    rate_limit_window_seconds: int = Field(default=60, alias="RATE_LIMIT_WINDOW")
    max_request_body_size_mb: int = Field(default=10, alias="MAX_REQUEST_BODY_MB")

    def get_allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    def get_trusted_hosts_list(self) -> List[str]:
        if self.trusted_hosts == "*":
            return ["*"]
        return [h.strip() for h in self.trusted_hosts.split(",") if h.strip()]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )
