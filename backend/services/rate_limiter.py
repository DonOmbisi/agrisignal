import asyncio
import logging
import os
import time
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RateLimitRule:
    name: str
    limit: int
    window_seconds: int


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    reset_seconds: int
    retry_after: int


class RateLimiter:
    def __init__(self, redis_url: str = ""):
        self.redis_url = redis_url
        self._redis: Any | None = None
        self._redis_checked = False
        self._memory: dict[str, tuple[int, float]] = {}
        self._lock = asyncio.Lock()

    async def close(self) -> None:
        if self._redis:
            await self._redis.aclose()

    async def check(self, key: str, rule: RateLimitRule) -> RateLimitResult:
        if self.redis_url:
            redis = await self._get_redis()
            if redis:
                try:
                    return await self._check_redis(redis, key, rule)
                except Exception as e:
                    logger.warning("Redis rate limiter failed; using memory fallback: %s", e)

        return await self._check_memory(key, rule)

    async def _get_redis(self) -> Any | None:
        if self._redis_checked:
            return self._redis

        self._redis_checked = True
        try:
            from redis.asyncio import Redis

            self._redis = Redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
            await self._redis.ping()
            logger.info("Rate limiter using Redis")
        except Exception as e:
            self._redis = None
            logger.warning("Redis rate limiter unavailable; using memory fallback: %s", e)
        return self._redis

    async def _check_redis(
        self,
        redis: Any,
        key: str,
        rule: RateLimitRule,
    ) -> RateLimitResult:
        window_start = int(time.time() // rule.window_seconds)
        redis_key = f"rate:{rule.name}:{window_start}:{key}"
        count = await redis.incr(redis_key)
        if count == 1:
            await redis.expire(redis_key, rule.window_seconds)

        reset_seconds = int((window_start + 1) * rule.window_seconds - time.time())
        reset_seconds = max(reset_seconds, 1)
        remaining = max(rule.limit - count, 0)
        allowed = count <= rule.limit
        return RateLimitResult(
            allowed=allowed,
            limit=rule.limit,
            remaining=remaining,
            reset_seconds=reset_seconds,
            retry_after=0 if allowed else reset_seconds,
        )

    async def _check_memory(self, key: str, rule: RateLimitRule) -> RateLimitResult:
        now = time.monotonic()
        memory_key = f"{rule.name}:{key}"

        async with self._lock:
            count, expires_at = self._memory.get(memory_key, (0, now + rule.window_seconds))
            if expires_at <= now:
                count = 0
                expires_at = now + rule.window_seconds

            count += 1
            self._memory[memory_key] = (count, expires_at)
            self._cleanup_memory(now)

        reset_seconds = max(int(expires_at - now), 1)
        remaining = max(rule.limit - count, 0)
        allowed = count <= rule.limit
        return RateLimitResult(
            allowed=allowed,
            limit=rule.limit,
            remaining=remaining,
            reset_seconds=reset_seconds,
            retry_after=0 if allowed else reset_seconds,
        )

    def _cleanup_memory(self, now: float) -> None:
        if len(self._memory) < 10000:
            return

        expired = [key for key, (_, expires_at) in self._memory.items() if expires_at <= now]
        for key in expired:
            self._memory.pop(key, None)


def parse_rate_limit(value: str, default_limit: int, default_window: int) -> tuple[int, int]:
    if not value:
        return default_limit, default_window

    try:
        limit_part, window_part = value.split("/", 1)
        limit = int(limit_part)
        unit = window_part.strip().lower()
        multipliers = {"s": 1, "sec": 1, "m": 60, "min": 60, "h": 3600, "hour": 3600}
        window = multipliers.get(unit)
        if window is None:
            window = int(unit)
        return max(limit, 1), max(window, 1)
    except Exception:
        logger.warning("Invalid rate limit %r; using default", value)
        return default_limit, default_window


def build_rate_limit_rules() -> dict[str, RateLimitRule]:
    default_limit, default_window = parse_rate_limit(
        os.getenv("RATE_LIMIT_DEFAULT", ""),
        default_limit=120,
        default_window=60,
    )
    heavy_limit, heavy_window = parse_rate_limit(
        os.getenv("RATE_LIMIT_HEAVY", ""),
        default_limit=60,
        default_window=60,
    )
    tree_limit, tree_window = parse_rate_limit(
        os.getenv("RATE_LIMIT_TREES_ANALYZE", ""),
        default_limit=5,
        default_window=3600,
    )

    return {
        "default": RateLimitRule("default", default_limit, default_window),
        "heavy": RateLimitRule("heavy", heavy_limit, heavy_window),
        "trees_analyze": RateLimitRule("trees_analyze", tree_limit, tree_window),
    }
