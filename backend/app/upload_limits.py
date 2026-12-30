from fastapi import HTTPException
from starlette.responses import JSONResponse
from .config import MAX_UPLOAD


class UploadLimitMiddleware:
    """Bound multipart requests before the parser can spool unbounded data."""
    def __init__(self, app):
        self.app = app
        self.limit = MAX_UPLOAD + 1024 * 1024

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] not in ("/resumes", "/resumes/preview"):
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        try:
            length = int(headers.get(b"content-length", b"0"))
        except ValueError:
            length = self.limit + 1
        if length > self.limit:
            return await JSONResponse({"detail": "Upload request too large"}, status_code=413)(scope, receive, send)
        size = 0

        async def limited_receive():
            nonlocal size
            message = await receive()
            if message["type"] == "http.request":
                size += len(message.get("body", b""))
                if size > self.limit:
                    raise HTTPException(413, "Upload request too large")
            return message

        await self.app(scope, limited_receive, send)
