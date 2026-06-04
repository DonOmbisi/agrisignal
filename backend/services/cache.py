import hashlib
import json
import logging
import os
from time import monotonic
from typing import Any, Hashable

_CACHE: dict[Hashable, tuple[float, Any]] = {}
_REDIS_CLIENT: Any | None = None
_REDIS_CHECKED = False

logger = logging.getLogger(__name__)


def _redis_client() -> Any | None:
    global _REDIS_CHECKED, _REDIS_CLIENT

    if _REDIS_CHECKED:
        return _REDIS_CLIENT

    _REDIS_CHECKED = True
    redis_url = os.getenv("REDIS_URL", "")
    if not redis_url:
        return None

    try:
        from redis import Redis

        _REDIS_CLIENT = Redis.from_url(redis_url, decode_responses=True)
        _REDIS_CLIENT.ping()
        logger.info("Cache using Redis")
    except Exception as e:
        _REDIS_CLIENT = None
        logger.warning("Redis cache unavailable; using memory fallback: %s", e)

    return _REDIS_CLIENT


def _redis_key(key: Hashable) -> str:
    digest = hashlib.sha256(repr(key).encode("utf-8")).hexdigest()
    return f"cache:{digest}"


def get_cache(key: Hashable) -> Any | None:
    redis = _redis_client()
    if redis:
        try:
            value = redis.get(_redis_key(key))
            return json.loads(value) if value is not None else None
        except Exception as e:
            logger.warning("Redis cache read failed; using memory fallback: %s", e)

    entry = _CACHE.get(key)
    if not entry:
        return None

    expires_at, value = entry
    if expires_at <= monotonic():
        _CACHE.pop(key, None)
        return None
    return value


def set_cache(key: Hashable, value: Any, ttl_seconds: float) -> Any:
    redis = _redis_client()
    if redis:
        try:
            redis.setex(_redis_key(key), int(ttl_seconds), json.dumps(value))
        except (TypeError, ValueError):
            logger.warning("Value for cache key %r is not JSON serializable", key)
        except Exception as e:
            logger.warning("Redis cache write failed; using memory fallback: %s", e)

    _CACHE[key] = (monotonic() + ttl_seconds, value)
    return value
