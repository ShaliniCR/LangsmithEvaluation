"""Chat service with per-thread memory. The HTTP API and the production-traffic
script both go through this one class, so what we monitor is what users hit."""

from __future__ import annotations

import sqlite3
import time
import uuid
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.sqlite import SqliteSaver

from . import config
from .agent import build_agent, summarize, text_of


def sqlite_checkpointer(path: Path) -> SqliteSaver:
    """Durable memory: conversations survive page reloads and server restarts."""
    path.parent.mkdir(parents=True, exist_ok=True)
    return SqliteSaver(sqlite3.connect(str(path), check_same_thread=False))


class ChatService:
    def __init__(self, agent=None, checkpointer=None, *, version: str | None = None):
        self.version = version or config.APP_VERSION
        self.checkpointer = checkpointer if checkpointer is not None else sqlite_checkpointer(config.MEMORY_DB)
        self.agent = agent or build_agent(version=self.version, checkpointer=self.checkpointer)

    def _cfg(self, thread_id: str) -> dict:
        return {"configurable": {"thread_id": thread_id}}

    def history(self, thread_id: str) -> list[dict]:
        state = self.agent.get_state(self._cfg(thread_id))
        out = []
        for m in (state.values or {}).get("messages", []):
            if isinstance(m, HumanMessage):
                out.append({"role": "user", "content": text_of(m)})
            elif isinstance(m, AIMessage) and not m.tool_calls and text_of(m):
                out.append({"role": "assistant", "content": text_of(m)})
        return out

    def chat(self, message: str, *, user_id: str, thread_id: str | None = None,
             run_id: uuid.UUID | None = None, tags: list[str] | None = None) -> dict:
        thread_id = thread_id or str(uuid.uuid4())
        run_id = run_id or uuid.uuid4()
        cfg = self._cfg(thread_id)
        before = len((self.agent.get_state(cfg).values or {}).get("messages", []))
        cfg.update({
            "run_id": run_id,
            "run_name": "restaurant-agent",
            "tags": tags or ["production"],
            # thread_id in metadata makes LangSmith group turns in the Threads tab
            "metadata": {"user_id": user_id, "thread_id": thread_id, "app_version": self.version,
                         "first_turn": before == 0},
        })
        start = time.perf_counter()
        result = self.agent.invoke({"messages": [{"role": "user", "content": message}]}, config=cfg)
        latency = time.perf_counter() - start
        turn = summarize(result["messages"][before:])
        return {**turn, "thread_id": thread_id, "run_id": str(run_id), "latency_s": round(latency, 3)}
