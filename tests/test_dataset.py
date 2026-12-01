import re

from evals.dataset import EXAMPLES, to_langsmith
from evals.loop import load_reviewed_keys
from restaurant_agent.tools import TOOL_NAMES

FIELDS = {"expected_behavior", "required_tools", "must_include", "must_not_include"}


def _check_reference(ref: dict):
    assert FIELDS <= set(ref), ref
    for option in ref["required_tools"]:
        assert set(option) <= set(TOOL_NAMES)
    assert set(ref.get("forbidden_tools", [])) <= set(TOOL_NAMES)
    assert set(ref.get("min_calls", {})) <= set(TOOL_NAMES)
    assert set(ref.get("required_args", {})) <= set(TOOL_NAMES)
    for group in ref["must_include"]:
        assert isinstance(group, list) and group
    for p in ref["must_not_include"]:
        if p.startswith("re:"):
            re.compile(p[3:])


def test_ten_questions_matching_the_reference_deck():
    assert len(EXAMPLES) == 10
    assert len({e["question"] for e in EXAMPLES}) == 10
    assert EXAMPLES[0]["question"] == "Where can I get good pasta or pizza?"
    assert EXAMPLES[-1]["question"] == "Tell me about Pasta Dreams."


def test_every_reference_output_is_well_formed():
    for e in EXAMPLES:
        _check_reference({k: v for k, v in e.items() if k not in ("question", "category")})


def test_to_langsmith_splits_inputs_from_answer_key():
    row = to_langsmith(EXAMPLES[4])
    assert row["inputs"] == {"question": "Table for 6 at Taj Flavors on November 16, 2024?"}
    assert "question" not in row["outputs"] and row["metadata"]["category"] == "availability"
    assert row["outputs"]["required_args"]["check_reservation_availability"]["date"] == "2024-11-16"


def test_reviewed_production_keys_are_well_formed():
    keys = load_reviewed_keys()
    assert len(keys) >= 4
    for ref in keys.values():
        _check_reference({k: v for k, v in ref.items() if k != "category"})
