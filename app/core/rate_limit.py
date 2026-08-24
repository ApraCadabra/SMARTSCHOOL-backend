"""Small process-local limiter for authentication attempts."""

import asyncio
from collections import defaultdict, deque
from time import monotonic

from app.core.config import get_settings
from app.core.exceptions import TooManyRequestsError


class LoginRateLimiter:
    """Limit failed logins per normalized email and client address."""

    def __init__(self, attempts: int, window_seconds: int) -> None:
        self.attempts = attempts
        self.window_seconds = window_seconds
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def check_allowed(self, key: str) -> None:
        async with self._lock:
            failures = self._active_failures(key)
            if len(failures) >= self.attempts:
                raise TooManyRequestsError(
                    "Too many login attempts; try again later",
                    code="LOGIN_RATE_LIMITED",
                )

    async def record_failure(self, key: str) -> None:
        async with self._lock:
            self._active_failures(key).append(monotonic())

    async def clear(self, key: str) -> None:
        async with self._lock:
            self._failures.pop(key, None)

    async def reset(self) -> None:
        """Clear limiter state, primarily for isolated application tests."""
        async with self._lock:
            self._failures.clear()

    def _active_failures(self, key: str) -> deque[float]:
        failures = self._failures[key]
        threshold = monotonic() - self.window_seconds
        while failures and failures[0] <= threshold:
            failures.popleft()
        return failures


settings = get_settings()
login_rate_limiter = LoginRateLimiter(
    attempts=settings.login_rate_limit_attempts,
    window_seconds=settings.login_rate_limit_window_seconds,
)
