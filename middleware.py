"""
Middleware for BookVault API:
- RateLimitMiddleware: per-IP request throttling
- LoggingMiddleware: structured request/response logging
"""

import time
import json
from collections import defaultdict
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from fastapi import status


# ── Rate Limiter ──────────────────────────────────────────────────────────────

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Sliding-window rate limiter per IP address.
    Allows max_requests within window_seconds.
    """

    def __init__(self, app, max_requests: int = 30, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict = defaultdict(list)  # ip -> [timestamps]

    def _get_ip(self, request: Request) -> str:
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for docs / health
        if request.url.path in ("/docs", "/redoc", "/openapi.json", "/health", "/"):
            return await call_next(request)

        ip = self._get_ip(request)
        now = time.time()
        window_start = now - self.window_seconds

        # Purge old timestamps
        self._buckets[ip] = [t for t in self._buckets[ip] if t > window_start]

        if len(self._buckets[ip]) >= self.max_requests:
            oldest = self._buckets[ip][0]
            retry_after = int(self.window_seconds - (now - oldest)) + 1
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "success": False,
                    "error": "Rate limit exceeded",
                    "detail": f"Max {self.max_requests} requests per {self.window_seconds}s. "
                              f"Retry after {retry_after}s.",
                    "code": 429,
                },
                headers={"Retry-After": str(retry_after)},
            )

        self._buckets[ip].append(now)

        response = await call_next(request)

        # Add rate-limit headers
        remaining = self.max_requests - len(self._buckets[ip])
        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining))
        response.headers["X-RateLimit-Window"] = str(self.window_seconds)

        return response


# ── Logger ────────────────────────────────────────────────────────────────────

class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Logs every request with method, path, status, and duration.
    """

    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        duration_ms = round((time.time() - start) * 1000, 2)

        print(
            f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] "
            f"{request.method} {request.url.path} "
            f"→ {response.status_code} ({duration_ms}ms) "
            f"[{request.client.host if request.client else 'unknown'}]"
        )

        response.headers["X-Response-Time"] = f"{duration_ms}ms"
        return response
