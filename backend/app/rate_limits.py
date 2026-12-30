"""Bounded per-process limits. Production deployments should also limit at the edge."""
import time
from collections import OrderedDict, deque
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class SensitiveRateLimit(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.buckets = OrderedDict()

    async def dispatch(self, request, call_next):
        path = request.url.path
        group = None
        if request.method == "POST":
            if path.startswith("/auth/"):
                group, limit = "auth", 60
            elif path in ("/resumes", "/resumes/preview"):
                group, limit = "upload", 120
            elif path.endswith("/match") or path.endswith("/match-jobs"):
                group, limit = "matching", 30
        if group:
            key = (request.client.host if request.client else "unknown", group)
            now = time.monotonic()
            bucket = self.buckets.pop(key, deque())
            while bucket and bucket[0] <= now - 60:
                bucket.popleft()
            if len(bucket) >= limit:
                self.buckets[key] = bucket
                return JSONResponse({"detail": "Too many requests"}, status_code=429,
                                    headers={"Retry-After": "60"})
            bucket.append(now)
            self.buckets[key] = bucket
            while len(self.buckets) > 10000:
                self.buckets.popitem(last=False)
        return await call_next(request)
