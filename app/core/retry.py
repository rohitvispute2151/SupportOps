import asyncio
import logging
import random
from collections.abc import Awaitable, Callable
from typing import TypeVar

logger = logging.getLogger("SupportOps.retry")

T = TypeVar("T")

_TRANSIENT_EXC_NAMES = {
    "ResourceExhausted",
    "ServiceUnavailable",
    "DeadlineExceeded",
    "TooManyRequests",
    "InternalServerError",
    "BadGateway",
    "GatewayTimeout",
    "APIConnectionError",
    "APITimeoutError",
    "RateLimitError",
}


def is_transient_error(exc: BaseException) -> bool:
    """Return True if the exception represents a transient network or provider failure."""
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError, ConnectionError, OSError)):
        return True
    cls_name = type(exc).__name__
    if cls_name in _TRANSIENT_EXC_NAMES:
        return True
    status_code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if isinstance(status_code, int) and status_code in (429, 500, 502, 503, 504):
        return True
    msg = str(exc).lower()
    return any(
        token in msg
        for token in ("429", "rate limit", "temporarily unavailable", "timed out", "503")
    )


async def retry_with_backoff(
    operation: Callable[[], Awaitable[T]],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 4.0,
    operation_name: str = "provider_call",
) -> T:
    """Execute an async operation with exponential backoff and jitter on transient failures."""
    last_exc: BaseException | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return await operation()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            last_exc = exc
            if attempt >= max_attempts or not is_transient_error(exc):
                raise
            delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
            jitter = random.uniform(0, delay * 0.25)
            sleep_for = delay + jitter
            logger.warning(
                "Transient error in %s (attempt %d/%d): %s; retrying in %.2fs",
                operation_name,
                attempt,
                max_attempts,
                exc,
                sleep_for,
            )
            await asyncio.sleep(sleep_for)

    assert last_exc is not None
    raise last_exc
