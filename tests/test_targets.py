from evals.graders import CODE_GRADERS
from evals.targets import all_pass, check, load_targets


def test_min_max_and_missing():
    rows = check({"a": 0.95, "b": 7.0}, {"a": {"min": 0.9}, "b": {"max": 6.0}, "c": {"min": 1}})
    assert [r["pass"] for r in rows] == [True, False, False]
    assert rows[0]["target"] == ">= 0.9" and rows[1]["target"] == "<= 6.0"
    assert not all_pass(rows)


def test_targets_file_covers_every_grader_and_section():
    t = load_targets()
    assert {"offline", "judge", "production"} <= set(t)
    grader_keys = {"tool_selection", "must_include", "must_not_include", "correctness", "groundedness"}
    assert grader_keys <= set(t["offline"])
    assert {g.__name__ for g in CODE_GRADERS} <= grader_keys
    assert {"latency_p50_s", "cost_per_question_usd"} <= set(t["offline"])
