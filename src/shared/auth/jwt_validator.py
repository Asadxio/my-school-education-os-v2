"""
JWT Validator — SEC-001 + SEC-004 Remediation.

Validates Keycloak-issued JWT tokens using JWKS public key discovery.

Design decisions:
- JWKS keys are fetched once and cached in-process.
- Cache can be invalidated (set _jwks_cache = None) for key rotation.
- KEYCLOAK_JWKS_URL points to internal Docker network endpoint.
- KEYCLOAK_ISSUER is the issuer string embedded in tokens (set to internal URL
  via KC_HOSTNAME so services can verify it directly).
- KEYCLOAK_AUDIENCE matches the 'account' audience Keycloak sets by default.
"""
import os
import logging
import httpx
from jose import jwt, JWTError, ExpiredSignatureError
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

# Environment-configurable — set in docker-compose.yml for each service
KEYCLOAK_JWKS_URL: str = os.getenv(
    "KEYCLOAK_JWKS_URL",
    "http://keycloak:8080/realms/my-school-os/protocol/openid-connect/certs"
)
KEYCLOAK_ISSUER: str = os.getenv(
    "KEYCLOAK_ISSUER",
    "http://keycloak:8080/realms/my-school-os"
)
KEYCLOAK_AUDIENCE: str = os.getenv("KEYCLOAK_AUDIENCE", "account")

_jwks_cache: dict | None = None


def _fetch_jwks() -> dict:
    """Fetch JWKS from Keycloak. Cached after first successful fetch."""
    global _jwks_cache
    if _jwks_cache is not None:
        return _jwks_cache
    try:
        response = httpx.get(KEYCLOAK_JWKS_URL, timeout=5.0)
        response.raise_for_status()
        _jwks_cache = response.json()
        logger.info(f"JWKS fetched from {KEYCLOAK_JWKS_URL}")
        return _jwks_cache
    except Exception as e:
        logger.error(f"Failed to fetch JWKS from {KEYCLOAK_JWKS_URL}: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service temporarily unavailable",
        )


def invalidate_jwks_cache() -> None:
    """Force JWKS refresh on next request (call after key rotation)."""
    global _jwks_cache
    _jwks_cache = None


def validate_token(token: str) -> dict:
    """
    Validate a JWT bearer token against Keycloak's JWKS.

    Returns the decoded token claims on success.
    Raises HTTPException 401 on any validation failure.
    """
    jwks = _fetch_jwks()
    try:
        payload = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            issuer=KEYCLOAK_ISSUER,
            audience=KEYCLOAK_AUDIENCE,
            options={
                "verify_exp": True,
                "verify_iss": True,
                "verify_aud": True,
            },
        )
        return payload
    except ExpiredSignatureError:
        logger.warning("Token expired")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except JWTError as e:
        logger.warning(f"JWT validation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
