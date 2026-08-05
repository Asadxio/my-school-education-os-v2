"""
Shared datetime utilities.
Phase 3.3 Production Hardening.
"""
from datetime import datetime, UTC

def utc_now_naive() -> datetime:
    """
    Returns the current datetime in UTC as a timezone-naive object.
    Used for safe comparisons with naive database datetime columns (e.g. SQLite/PG defaults).
    """
    return datetime.now(UTC).replace(tzinfo=None)
