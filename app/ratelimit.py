"""In-memory sliding-window rate limiting for public-facing endpoints."""
import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse

PROTECTED_PATHS = {"/auth/login", "/qa/ask"}


class SlidingWindowLimiter:
    """Per-key sliding-window counter. Not distributed — one process only."""

    def __init__(self, max_requests: int, window_s: float = 60.0):
        self.max_requests = max_requests
        self.window_s = window_s
        self._hits: dict[str, deque] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        window = self._hits[key]
        while window and now - window[0] > self.window_s:
            window.popleft()
        if len(window) >= self.max_requests:
            return False
        window.append(now)
        return True


def make_rate_limit_middleware(limiter: SlidingWindowLimiter):
    async def middleware(request: Request, call_next):
        if request.url.path in PROTECTED_PATHS:
            client_ip = request.client.host if request.client else "unknown"
            if not limiter.allow(client_ip):
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests — please slow down."},
                )
        return await call_next(request)

    return middleware
