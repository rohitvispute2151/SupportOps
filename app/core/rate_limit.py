import asyncio
import time
from collections import defaultdict, deque
from typing import Optional

from fastapi import Depends, HTTPException, Request, status

from app.core.config import settings
from app.core.security import get_current_customer
from app.models.business import Customer


class SlidingWindowRateLimiter:
    """Async-safe in-memory sliding-window rate limiter keyed by customer or IP."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def check(self, key: str) -> tuple[bool, int]:
        """Record a hit for key and return (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        async with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])) + 1)
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        self._hits.clear()


chat_rate_limiter = SlidingWindowRateLimiter(
    max_requests=settings.RATE_LIMIT_CHAT_REQUESTS,
    window_seconds=settings.RATE_LIMIT_CHAT_WINDOW_SECONDS,
)
auth_rate_limiter = SlidingWindowRateLimiter(
    max_requests=settings.RATE_LIMIT_AUTH_REQUESTS,
    window_seconds=settings.RATE_LIMIT_AUTH_WINDOW_SECONDS,
)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def enforce_chat_rate_limit(
    request: Request,
    current_customer: Optional[Customer] = Depends(get_current_customer),
) -> None:
    """Rate-limit chat requests per authenticated customer (with IP fallback)."""
    key = (
        f"customer:{current_customer.id}"
        if current_customer is not None
        else f"ip:{_client_ip(request)}"
    )
    allowed, retry_after = await chat_rate_limiter.check(key)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many chat requests. Please wait a moment before trying again.",
            headers={"Retry-After": str(retry_after)},
        )


async def enforce_auth_rate_limit(request: Request) -> None:
    """Rate-limit authentication attempts per client IP."""
    key = f"auth_ip:{_client_ip(request)}"
    allowed, retry_after = await auth_rate_limiter.check(key)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication attempts. Please try again shortly.",
            headers={"Retry-After": str(retry_after)},
        )
