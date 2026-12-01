"""Offline test doubles: no network, no API keys, deterministic."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Never trace or call real services from tests.
os.environ["RESTAURANT_AGENT_NO_DOTENV"] = "1"
os.environ["LANGSMITH_TRACING"] = "false"
for key in ("ANTHROPIC_API_KEY", "LANGSMITH_API_KEY"):
    os.environ.pop(key, None)


class ScriptedModel(BaseChatModel):
    """Returns pre-scripted AI messages in order (tool calls or final answers)."""

    script: list[AIMessage]
    seen: list[list[BaseMessage]] = []

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools, **kwargs):  # create_agent binds tools; we ignore them
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs: Any) -> ChatResult:
        self.seen.append(list(messages))
        msg = self.script.pop(0)
        return ChatResult(generations=[ChatGeneration(message=msg)])


class MemoryEchoModel(BaseChatModel):
    """Answers with how many user turns it can see and what the first one was,
    which proves whether conversation memory was restored."""

    @property
    def _llm_type(self) -> str:
        return "memory-echo"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs: Any) -> ChatResult:
        humans = [m for m in messages if isinstance(m, HumanMessage)]
        text = f"turns={len(humans)} first={humans[0].content}"
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])


def tool_call(name: str, args: dict, id_: str = "call_1") -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": id_, "type": "tool_call"}])


@pytest.fixture
def scripted():
    def make(*messages: AIMessage) -> ScriptedModel:
        return ScriptedModel(script=list(messages), seen=[])

    return make
