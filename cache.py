"""Basic in-memory cache: a Python dictionary with time-based expiry."""
import os
import time
from typing import Any, Dict, Optional, Tuple

CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "60"))

# key -> (expiry_timestamp, value)
_store: Dict[str, Tuple[float, Any]] = {}


def ticket_list_key(user_id: int) -> str:
    """Each user has their own key, so one user's data can never reach another."""
    return f"tickets:user:{user_id}"


def get_cache(key: str) -> Optional[Any]:
    """Return the cached value, or None on a miss / expired entry.
    (An empty list is a valid cached value and is returned as a hit.)"""
    entry = _store.get(key)
    if entry is None:
        return None
    expires_at, value = entry
    if time.time() >= expires_at:
        _store.pop(key, None)
        return None
    return value


def set_cache(key: str, value: Any, ttl: int = CACHE_TTL_SECONDS) -> None:
    _store[key] = (time.time() + ttl, value)


def invalidate_user_tickets(user_id: int) -> None:
    """Drop the cached ticket list of ONE user (after create/update/delete)."""
    _store.pop(ticket_list_key(user_id), None)


def clear_cache() -> None:
    _store.clear()
