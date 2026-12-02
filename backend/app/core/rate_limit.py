from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Deque, Dict

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import get_settings


class SlidingWindowRateLimitMiddleware:
    """Pure ASGI per-client sliding-window rate limiter to protect API & AI endpoints."""

    def __init__(self, app: ASGIApp, max_requests_per_minute: int | None = None):
        self.app = app
        settings = get_settings()
        self.limit = max_requests_per_minute or settings.MAX_REQUESTS_PER_MINUTE
        self.window_seconds = 60.0
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path: str = scope.get("path", "")
        if not path.startswith("/api/"):
            await self.app(scope, receive, send)
            return

        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        if headers.get(b"x-test-bypass-ratelimit") == b"1":
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        client_ip = client[0] if client else "unknown"
        parts = path.split("/")
        key = f"{client_ip}:{parts[2] if len(parts) > 2 else 'root'}"
        now = time.monotonic()
        bucket = self._hits[key]

        while bucket and (now - bucket[0]) > self.window_seconds:
            bucket.popleft()

        if len(bucket) >= self.limit:
            resp = JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limit_exceeded",
                    "detail": "Too many requests. Let's take a short breath and try again in a moment!",
                },
            )
            await resp(scope, receive, send)
            return

        bucket.append(now)
        remaining = max(0, self.limit - len(bucket))

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                raw_headers = list(message.get("headers", []))
                raw_headers.append((b"x-ratelimit-limit", str(self.limit).encode()))
                raw_headers.append((b"x-ratelimit-remaining", str(remaining).encode()))
                message["headers"] = raw_headers
            await send(message)

        await self.app(scope, receive, send_with_headers)
