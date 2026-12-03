"""
CODEBUFFET — Lightweight Thread-Safe TTL Response & Auth Status Cache
Eliminates repeated remote Neon PostgreSQL round-trips across dashboard reads
while keeping read-after-write consistency via automatic mutation invalidation.
"""

import functools
import threading
import time
from typing import Any, Callable, Dict, Optional, Tuple

_LOCK = threading.Lock()
_STORE: Dict[str, Dict[Any, Tuple[float, Any]]] = {}


def ttl_get(namespace: str, key: Any) -> Optional[Any]:
    """Return cached value if present and unexpired, else None."""
    now = time.monotonic()
    with _LOCK:
        ns = _STORE.get(namespace)
        if not ns or key not in ns:
            return None
        expires_at, val = ns[key]
        if now >= expires_at:
            ns.pop(key, None)
            return None
        return val


def ttl_set(namespace: str, key: Any, value: Any, ttl_seconds: float = 45.0) -> Any:
    """Store value in namespace cache for ttl_seconds."""
    expires_at = time.monotonic() + max(0.5, float(ttl_seconds))
    with _LOCK:
        ns = _STORE.setdefault(namespace, {})
        # Bound per-namespace cache cardinality cleanly
        if len(ns) >= 256 and key not in ns:
            ns.clear()
        ns[key] = (expires_at, value)
    return value


def invalidate_namespace(*namespaces: str) -> None:
    """Clear one or more cache namespaces; clears all if none provided."""
    with _LOCK:
        if not namespaces:
            _STORE.clear()
            return
        for name in namespaces:
            _STORE.pop(name, None)


def invalidate_all_data_caches(include_users: bool = False) -> None:
    """Clear read caches after mutating endpoints."""
    if include_users:
        invalidate_namespace("institution", "placement", "student", "user_status")
    else:
        invalidate_namespace("institution", "placement", "student")


def _freeze_arg(val: Any) -> Any:
    if isinstance(val, (str, int, float, bool, type(None))):
        return val
    if isinstance(val, (list, tuple)):
        return tuple(_freeze_arg(x) for x in val)
    if isinstance(val, dict):
        return tuple(sorted((str(k), _freeze_arg(v)) for k, v in val.items()))
    return str(val)


def cached_endpoint(namespace: str = "institution", ttl_seconds: float = 45.0, key_by_user: bool = False):
    """Decorator caching sync FastAPI route return payloads by function & query parameters."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            user_key = None
            if key_by_user:
                cu = kwargs.get("current_user") or {}
                user_key = (cu.get("sub"), cu.get("role"), cu.get("email"), cu.get("roll_no"))
            params_key = tuple(
                (k, _freeze_arg(v))
                for k, v in sorted(kwargs.items())
                if k != "current_user"
            )
            cache_key = (func.__module__, func.__name__, user_key, params_key)
            cached = ttl_get(namespace, cache_key)
            if cached is not None:
                return cached
            result = func(*args, **kwargs)
            return ttl_set(namespace, cache_key, result, ttl_seconds=ttl_seconds)

        return wrapper

    return decorator
