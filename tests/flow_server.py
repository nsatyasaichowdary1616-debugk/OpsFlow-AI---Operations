"""A single injected 503 verifies n8n retry. This server is never deployed."""

from api import app, root
from fastapi.responses import JSONResponse


@app.middleware("http")
async def transient(request, call_next):
    marker = root / "retried"
    if request.url.path == "/api/v1/hook" and not marker.exists():
        marker.touch()
        return JSONResponse({"detail": "Transient test failure"}, 503)
    return await call_next(request)
