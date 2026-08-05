"""
Gate 2: bcrypt Staged Password Migration Module
================================================
Phase 3.3 — Security & Correctness.

Strategy: Transparent on-login re-hash (Strategy A agreed with CTO).

1. New user registrations always use bcrypt.
2. Existing SHA-256 users:
   - On login, verify with SHA-256.
   - If valid, immediately re-hash with bcrypt and save.
   - Next login uses bcrypt.
   - No forced password reset.
   - No batch migration job needed.
3. `password_hash_algorithm` column in `users_credentials` tracks the
   algorithm per user (migration `ph33g1_hardening` adds this column).

Algorithm identifiers:
  "sha256" — legacy SHA-256 hash (hex digest)
  "bcrypt" — bcrypt with work factor BCRYPT_ROUNDS

Usage:
    from src.shared.security.hashing import hash_password, verify_password, needs_rehash

    # On registration:
    hash = hash_password("MySecurePass123!")  # always bcrypt

    # On login:
    if verify_password(stored_hash, algorithm, plain_password):
        if needs_rehash(algorithm):
            new_hash = hash_password(plain_password)
            credentials.password_hash = new_hash
            credentials.password_hash_algorithm = "bcrypt"
            db.commit()
"""
from __future__ import annotations

import hashlib
import os

# Lazy import bcrypt to avoid hard dependency at import time
# (bcrypt may not be installed yet in some environments)
_BCRYPT_AVAILABLE = False
try:
    import bcrypt as _bcrypt_lib
    _BCRYPT_AVAILABLE = True
except ImportError:
    pass

# Work factor for bcrypt. 12 is recommended for production (2024+).
# Adjust via environment variable to allow tuning in test environments.
BCRYPT_ROUNDS: int = int(os.getenv("BCRYPT_ROUNDS", "12"))


# ── Public API ────────────────────────────────────────────────────────────────

def hash_password(plain_password: str) -> str:
    """
    Hash a plain-text password using bcrypt.
    Always bcrypt for new passwords — never SHA-256.
    Returns the bcrypt hash string (includes salt + algorithm prefix).
    """
    if not _BCRYPT_AVAILABLE:
        raise RuntimeError(
            "bcrypt package is not installed. Run: pip install bcrypt"
        )
    if not plain_password:
        raise ValueError("password must not be empty")

    hashed = _bcrypt_lib.hashpw(
        plain_password.encode("utf-8"),
        _bcrypt_lib.gensalt(rounds=BCRYPT_ROUNDS)
    )
    return hashed.decode("utf-8")


def verify_password(
    stored_hash: str,
    algorithm: str,
    plain_password: str,
) -> bool:
    """
    Verify a plain-text password against a stored hash.

    Handles both bcrypt and legacy SHA-256 hashes transparently.

    Args:
        stored_hash:    The hash stored in users_credentials.password_hash
        algorithm:      The algorithm from users_credentials.password_hash_algorithm
                        Either "bcrypt" or "sha256"
        plain_password: The password provided by the user

    Returns:
        True if the password matches, False otherwise.
        Never raises — returns False on any comparison error.
    """
    if not stored_hash or not plain_password:
        return False

    alg = (algorithm or "sha256").lower()

    try:
        if alg == "bcrypt":
            return _verify_bcrypt(stored_hash, plain_password)
        elif alg == "sha256":
            return _verify_sha256(stored_hash, plain_password)
        else:
            # Unknown algorithm — fail closed
            return False
    except Exception:
        return False


def needs_rehash(algorithm: str) -> bool:
    """
    Returns True if the stored password should be re-hashed.
    Use after a successful login to transparently upgrade SHA-256 → bcrypt.
    """
    alg = (algorithm or "sha256").lower()
    return alg != "bcrypt"


def get_default_algorithm() -> str:
    """Returns the current default hashing algorithm for new passwords."""
    return "bcrypt" if _BCRYPT_AVAILABLE else "sha256"


# ── Private Helpers ───────────────────────────────────────────────────────────

def _verify_bcrypt(stored_hash: str, plain_password: str) -> bool:
    """Constant-time bcrypt comparison."""
    if not _BCRYPT_AVAILABLE:
        raise RuntimeError("bcrypt package is not installed")
    return _bcrypt_lib.checkpw(
        plain_password.encode("utf-8"),
        stored_hash.encode("utf-8")
    )


def _verify_sha256(stored_hash: str, plain_password: str) -> bool:
    """Constant-time SHA-256 comparison using hmac.compare_digest."""
    import hmac
    h = hashlib.sha256()
    h.update(plain_password.encode("utf-8"))
    computed = h.hexdigest()
    # Use compare_digest to prevent timing attacks
    return hmac.compare_digest(stored_hash, computed)
