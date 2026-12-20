"""Vercel serverless entrypoint for the FastAPI app, with a self-diagnosing fallback."""
import json
import os
import sys
import traceback

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

try:
    from app.main import app
except Exception:  # pragma: no cover - only hit on a broken deployment
    _traceback = traceback.format_exc()

    async def app(scope, receive, send):
        body = json.dumps({"error": "import failed", "traceback": _traceback}).encode()
        await send({
            "type": "http.response.start",
            "status": 500,
            "headers": [(b"content-type", b"application/json")],
        })
        await send({"type": "http.response.body", "body": body})
