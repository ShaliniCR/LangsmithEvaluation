"""Builds the agent and offers helpers to read what it did."""

from __future__ import annotations

from typing import Any

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage

from . import config
from .prompts import PROMPTS
from .tools import ALL_TOOLS


def default_model() -> BaseChatModel:
    from langchain_anthropic import ChatAnthropic

    return ChatAnthropic(model=config.AGENT_MODEL, max_tokens=4096, max_retries=3)


def build_agent(system_prompt: str | None = None, *, version: str = "v1",
                model: BaseChatModel | None = None, checkpointer: Any = None):
    """Create the tool-calling agent. `version` picks a prompt from PROMPTS unless an
    explicit `system_prompt` is given."""
    prompt = system_prompt if system_prompt is not None else PROMPTS[version]
    return create_agent(
        model or default_model(),
        tools=ALL_TOOLS,
        system_prompt=prompt,
        checkpointer=checkpointer,
        name="restaurant-agent",
    )


def text_of(message: BaseMessage) -> str:
    """Claude can return content blocks; join the text parts."""
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")


def tool_calls(messages: list[BaseMessage]) -> list[dict]:
    """Every tool call (name + arguments) in order."""
    return [{"name": tc["name"], "args": tc["args"]}
            for m in messages if isinstance(m, AIMessage) for tc in m.tool_calls]


def tool_names(result: dict) -> list[str]:
    """Names of every tool the agent called, in order."""
    return [c["name"] for c in tool_calls(result["messages"])]


def tool_outputs(messages: list[BaseMessage]) -> list[str]:
    return [str(m.content) for m in messages if isinstance(m, ToolMessage)]


def summarize(messages: list[BaseMessage]) -> dict:
    """Flat, grader-friendly view of one turn's messages."""
    calls = tool_calls(messages)
    return {
        "answer": text_of(messages[-1]),
        "tools_called": [c["name"] for c in calls],
        "tool_calls": calls,
        "tool_outputs": tool_outputs(messages),
    }


def ask(agent, question: str, config_: dict | None = None) -> dict:
    """Run one question and return a flat, grader-friendly dict."""
    result = agent.invoke({"messages": [{"role": "user", "content": question}]}, config=config_ or {})
    return summarize(result["messages"])


def make_target(agent):
    """Wrap the agent as a LangSmith `evaluate()` target."""

    def target(inputs: dict) -> dict:
        return ask(agent, inputs["question"])

    return target
