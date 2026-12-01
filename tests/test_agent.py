from langchain_core.messages import AIMessage, SystemMessage

from conftest import tool_call
from restaurant_agent.agent import ask, build_agent, make_target
from restaurant_agent.prompts import (PROMPTS, SYSTEM_PROMPT_V1, SYSTEM_PROMPT_V2, SYSTEM_PROMPT_V3,
                                      SYSTEM_PROMPT_V4)


def test_agent_calls_tool_and_reports_calls_args_and_outputs(scripted):
    model = scripted(tool_call("search_restaurants_by_cuisine", {"cuisine": "Italian"}),
                     AIMessage(content="Try Pasta Dreams."))
    out = ask(build_agent(version="v1", model=model), "pasta?")
    assert out["answer"] == "Try Pasta Dreams."
    assert out["tools_called"] == ["search_restaurants_by_cuisine"]
    assert out["tool_calls"][0]["args"] == {"cuisine": "Italian"}
    assert "Pizza Bella" in out["tool_outputs"][0]


def test_system_prompt_version_is_what_the_model_sees(scripted):
    model = scripted(AIMessage(content="ok"))
    ask(build_agent(version="v3", model=model), "hi")
    system = [m for m in model.seen[0] if isinstance(m, SystemMessage)][0]
    assert system.content == SYSTEM_PROMPT_V3


def test_make_target_returns_grader_friendly_dict(scripted):
    model = scripted(AIMessage(content=[{"type": "text", "text": "I can't make that up."}]))
    out = make_target(build_agent(model=model))({"question": "Make up Royal Feast"})
    assert out == {"answer": "I can't make that up.", "tools_called": [], "tool_calls": [], "tool_outputs": []}


def test_prompt_versions_only_append_rules():
    assert SYSTEM_PROMPT_V2.startswith(SYSTEM_PROMPT_V1) and SYSTEM_PROMPT_V3.startswith(SYSTEM_PROMPT_V2)
    assert SYSTEM_PROMPT_V2.count("\n- ") == 3 and SYSTEM_PROMPT_V3.count("\n- ") == 4
    # v4 replaces v3's rule: v2 + exactly one rule, and it excludes invented restaurants
    assert SYSTEM_PROMPT_V4.startswith(SYSTEM_PROMPT_V2) and SYSTEM_PROMPT_V4.count("\n- ") == 4
    assert "invent" in SYSTEM_PROMPT_V4.split(SYSTEM_PROMPT_V2)[1]
    assert set(PROMPTS) == {"v1", "v2", "v3", "v4"}
