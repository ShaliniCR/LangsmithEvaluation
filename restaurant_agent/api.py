"""HTTP API + a minimal chat page. Run: uvicorn restaurant_agent.api:app --port 8000"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import __version__, config
from .service import ChatService

STATIC = Path(__file__).parent / "static"
log = logging.getLogger("restaurant_agent.api")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    user_id: str = Field(default="anonymous", max_length=64)
    thread_id: str | None = Field(default=None, max_length=64)


def create_app(service_factory=ChatService) -> FastAPI:
    app = FastAPI(title="Restaurant Agent", version=__version__)
    state: dict = {}

    def service() -> ChatService:
        if "svc" not in state:  # lazy: /health must work even without API keys
            state["svc"] = service_factory()
        return state["svc"]

    @app.get("/health")
    def health():
        return {"status": "ok", "version": __version__, "app_version": config.APP_VERSION}

    @app.get("/ready")
    def ready():
        missing = [k for k in ("ANTHROPIC_API_KEY", "LANGSMITH_API_KEY") if not os.getenv(k)]
        if missing:
            raise HTTPException(503, detail={"status": "not ready", "missing": missing})
        service()
        return {"status": "ready"}

    @app.post("/chat")
    def chat(body: ChatIn):
        try:
            out = service().chat(body.message, user_id=body.user_id, thread_id=body.thread_id)
        except Exception:  # never leak keys, URLs or stack traces to the browser
            log.exception("chat failed")
            raise HTTPException(503, detail="The assistant is temporarily unavailable. Please try again.")
        return {k: out[k] for k in ("thread_id", "run_id", "answer", "tools_called", "latency_s")}

    @app.get("/history/{thread_id}")
    def history(thread_id: str):
        return {"thread_id": thread_id, "messages": service().history(thread_id)}

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html")

    return app


app = create_app()
