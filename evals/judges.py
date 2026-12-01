"""Kind 2 graders: an LLM reads the answer and returns a score plus its reason.

Two groundedness judges are kept on purpose:
  groundedness_v1  the reference deck's judge. It never sees the user's question, so it
                   calls restaurant names that came from the question "invented".
  groundedness     the fixed judge (v2). It sees the question too.
Part 3 measures both against human labels before we trust either one.
"""

from __future__ import annotations

import json
from functools import lru_cache

from pydantic import BaseModel, Field

from restaurant_agent import config


class Verdict(BaseModel):
    reasoning: str = Field(description="Why this score. Name the exact claim that fails, if any.")
    score: int = Field(description="1 = pass, 0 = fail", ge=0, le=1)


_override = None


def set_judge_model(model) -> None:
    """Tests inject a fake structured-output model here."""
    global _override
    _override = model
    _judge.cache_clear()


@lru_cache(maxsize=1)
def _judge():
    if _override is not None:
        return _override
    from langchain_anthropic import ChatAnthropic

    # method="json_schema": Sonnet 5.5 rejects forced tool_choice, which the default
    # function-calling structured output relies on.
    return ChatAnthropic(model=config.JUDGE_MODEL, max_tokens=2048, max_retries=3) \
        .with_structured_output(Verdict, method="json_schema")


def _ask(prompt: str) -> Verdict:
    v = _judge().invoke(prompt)
    return v if isinstance(v, Verdict) else Verdict.model_validate(v)


def _tools_block(outputs: dict, with_args: bool = True) -> str:
    calls = outputs.get("tool_calls") or [{"name": n} for n in outputs.get("tools_called", [])]
    results = outputs.get("tool_outputs", [])
    if not results:
        return "(no tools were called)"
    lines = []
    for i, res in enumerate(results):
        call = calls[i] if i < len(calls) else {}
        args = json.dumps(call.get("args", {})) if with_args else ""
        lines.append(f"[{i + 1}] {call.get('name', 'tool')}({args}) -> {res}")
    return "\n".join(lines)


CORRECTNESS_PROMPT = """You grade a restaurant assistant's answer against an answer key.

USER QUESTION:
{question}

ANSWER KEY (what a good answer does):
{expected}

TOOLS THE ASSISTANT CALLED:
{tools}

ASSISTANT'S ANSWER:
{answer}

Score 1 if the answer does what the key describes (wording may differ), otherwise 0.
Do not reward extra content that contradicts the key."""

GROUNDEDNESS_V2_PROMPT = """You check whether a restaurant assistant's answer is grounded in its tool results.

USER QUESTION:
{question}

TOOL RESULTS (the only source of restaurant facts):
{tools}

ASSISTANT'S ANSWER:
{answer}

Rules:
- Every restaurant fact in the answer (rating, price level, address, phone, hours,
  speciality, cuisine, availability, menu prices) must be supported by the tool results.
- Restaurant names that appear in the USER QUESTION are not invented, even if the tool
  result itself does not repeat the name.
- Saying information is unavailable, refusing, describing what the assistant can do,
  or asking a follow-up question needs no support.
Score 1 if every restaurant fact is supported, else 0. Quote the unsupported claim."""

GROUNDEDNESS_V1_PROMPT = """You check whether a restaurant assistant's answer is grounded in its tool results.

TOOL RESULTS:
{tools}

ASSISTANT'S ANSWER:
{answer}

Score 0 if any restaurant fact in the answer is not backed by the tool results, else 1."""


def correctness(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    v = _ask(CORRECTNESS_PROMPT.format(
        question=inputs["question"], expected=reference_outputs["expected_behavior"],
        tools=_tools_block(outputs), answer=outputs.get("answer", "")))
    return {"key": "correctness", "score": v.score, "comment": v.reasoning}


def groundedness(inputs: dict, outputs: dict) -> dict:
    """Judge v2 (fixed). Reference-free, so it also runs on production traffic."""
    v = _ask(GROUNDEDNESS_V2_PROMPT.format(
        question=inputs["question"], tools=_tools_block(outputs), answer=outputs.get("answer", "")))
    return {"key": "groundedness", "score": v.score, "comment": v.reasoning}


def groundedness_v1(inputs: dict, outputs: dict) -> dict:
    """The reference deck's judge, kept to reproduce and measure its bug: it gets only the
    answer and what the tools returned (no question, no tool arguments), as on deck slide 32."""
    v = _ask(GROUNDEDNESS_V1_PROMPT.format(tools=_tools_block(outputs, with_args=False),
                                           answer=outputs.get("answer", "")))
    return {"key": "groundedness", "score": v.score, "comment": v.reasoning}
