#!/usr/bin/env python3
"""
Enterprise Fail-Fast Environment Configuration Validator.
Validates environment variables for Development, Testing, Staging, and Production.
Fails immediately with exit code 1 if required keys or security policies are violated.
"""

import os
import sys
from typing import List, Tuple

REQUIRED_KEYS = [
    "ENVIRONMENT",
    "DATABASE_URL",
    "JWT_SECRET_KEY",
    "DEFAULT_TENANT_ID",
]


def validate_environment() -> Tuple[bool, List[str]]:
    errors: List[str] = []
    env_mode = os.getenv("ENVIRONMENT", "development").lower()

    for key in ["ENVIRONMENT", "DATABASE_URL", "DEFAULT_TENANT_ID"]:
        val = os.getenv(key)
        if not val or not val.strip():
            errors.append(f"MISSING REQUIRED KEY: {key}")

    jwt_secret = os.getenv("JWT_SECRET") or os.getenv("JWT_SECRET_KEY", "")
    if not jwt_secret or not jwt_secret.strip():
        errors.append("MISSING REQUIRED KEY: JWT_SECRET or JWT_SECRET_KEY")

    if env_mode in ["staging", "production"]:
        if len(jwt_secret) < 32:
            errors.append(
                f"INSECURE JWT_SECRET: Length ({len(jwt_secret)}) must be >= 32 characters in {env_mode}."
            )
        if "change_in_production" in jwt_secret:
            errors.append(
                f"INSECURE JWT_SECRET: Default template key detected in {env_mode}."
            )

    db_url = os.getenv("DATABASE_URL", "")
    if env_mode in ["staging", "production"]:
        if "localhost" in db_url or "127.0.0.1" in db_url:
            errors.append(
                f"INVALID DATABASE_URL: Localhost DB URL is prohibited in {env_mode}."
            )

    return len(errors) == 0, errors


if __name__ == "__main__":
    valid, err_list = validate_environment()
    if not valid:
        print("❌ ENTERPRISE ENVIRONMENT VALIDATION FAILED:")
        for err in err_list:
            print(f"   - {err}")
        sys.exit(1)

    print(
        f"✅ Enterprise Environment validated successfully for profile: [{os.getenv('ENVIRONMENT', 'development')}]."
    )
    sys.exit(0)
