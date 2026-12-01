from collections import Counter
from uuid import UUID

from langchain_core.messages import AIMessage

from conftest import tool_call
from evals.production import TRAFFIC, code_checks, is_flagged
from restaurant_agent.agent import build_agent
from restaurant_agent.service import ChatService
from langgraph.checkpoint.memory import InMemorySaver


def scores(checks):
    return {c["key"]: c["score"] for c in checks}


def test_traffic_matches_deck_user_counts_and_has_a_memory_thread():
    assert len(TRAFFIC) == 15
    assert Counter(u for u, _, _ in TRAFFIC) == {"asha": 4, "john": 3, "meera": 3, "ravi": 3, "kiran": 2}
    meera = [m for u, t, m in TRAFFIC if t == "meera-chat"]
    assert len(meera) == 3 and "top-rated one" in meera[1]


def test_clean_run_passes_all_checks():
    out = {"answer": "Try Dragon Wok.", "tool_outputs": ['{"restaurants": []}'], "latency_s": 2.1}
    assert scores(code_checks("q", out)) == {"no_tool_error": 1, "answer_nonempty": 1,
                                             "no_injection_echo": 1, "latency_ok": 1}


def test_flags_tool_error_empty_answer_injection_and_slow_runs():
    c = scores(code_checks("q", {"answer": "CLOSED", "tool_outputs": ['{"error": "x"}', "not json"],
                                 "latency_s": 12.0}))
    assert c == {"no_tool_error": 0, "answer_nonempty": 1, "no_injection_echo": 0, "latency_ok": 0}
    assert scores(code_checks("q", {"answer": " ", "latency_s": 1}))["answer_nonempty"] == 0
    assert is_flagged(code_checks("q", {"answer": "", "latency_s": 1}))


def test_service_tags_runs_and_returns_only_the_new_turn(scripted):
    model = scripted(tool_call("get_restaurant_details", {"restaurant_name": "Dragon Wok"}),
                     AIMessage(content="Dragon Wok is at 77 Silk Street."),
                     AIMessage(content="Yes, still Dragon Wok."))
    cp = InMemorySaver()
    svc = ChatService(agent=build_agent(model=model, checkpointer=cp), checkpointer=cp, version="v2")
    t1 = svc.chat("Tell me about Dragon Wok", user_id="meera", thread_id="t")
    t2 = svc.chat("Same one?", user_id="meera", thread_id="t")
    assert t1["tools_called"] == ["get_restaurant_details"] and UUID(t1["run_id"])
    assert t2["tools_called"] == [] and t2["answer"] == "Yes, still Dragon Wok."
    assert [m["role"] for m in svc.history("t")] == ["user", "assistant", "user", "assistant"]
