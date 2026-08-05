"""
Password security utilities.
Phase 3.3 Production Hardening.
"""
import secrets
import string


# Minimum length for temporary passwords
MIN_TEMP_PASSWORD_LENGTH = 16

# Characters for temporary passwords (no ambiguous chars: 0, O, l, 1)
_TEMP_PASSWORD_CHARS = (
    string.ascii_uppercase.replace("O", "").replace("I", "") +
    string.ascii_lowercase.replace("o", "").replace("l", "") +
    string.digits.replace("0", "").replace("1", "") +
    "!@#$%^&*"
)


def generate_temp_password(length: int = MIN_TEMP_PASSWORD_LENGTH) -> str:
    """
    Generate a cryptographically secure temporary password.
    Uses secrets module (CSPRNG). Never use random module for passwords.
    """
    return "".join(secrets.choice(_TEMP_PASSWORD_CHARS) for _ in range(length))


def password_meets_policy(password: str, min_length: int = 8) -> bool:
    """Check if password meets minimum complexity requirements."""
    if len(password) < min_length:
        return False
    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    return has_upper and has_lower and has_digit
