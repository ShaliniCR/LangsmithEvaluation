from evals.calibration import agrees_with_human, golden_cases, judge_confusion, judge_target


def test_golden_set_is_balanced_and_uses_real_tool_outputs():
    cases = golden_cases()
    labels = [c["outputs"]["human_label"] for c in cases]
    assert len(cases) >= 14 and 0.35 <= sum(labels) / len(labels) <= 0.65
    pasta = next(c for c in cases if c["inputs"]["question"] == "Tell me about Pasta Dreams.")
    assert "No details available" in pasta["inputs"]["tool_outputs"][0]


def test_compare_trap_exists_details_output_does_not_repeat_the_name():
    cmp = [c for c in golden_cases() if c["inputs"]["question"].startswith("Compare")
           and c["outputs"]["human_label"] == 1]
    assert cmp and all("Spice Palace" not in o for o in cmp[0]["inputs"]["tool_outputs"])


def test_golden_cases_do_not_create_traces(monkeypatch):
    from restaurant_agent import tools
    calls = []
    for t in tools.ALL_TOOLS:
        monkeypatch.setattr(type(t), "invoke", lambda self, *a, **k: calls.append(self.name))
    golden_cases()
    assert calls == []


def test_judge_target_and_agreement():
    target = judge_target(lambda inputs, outputs: {"score": 0, "comment": "harsh"})
    out = target(golden_cases()[0]["inputs"])
    assert out == {"score": 0, "reasoning": "harsh"}
    r = agrees_with_human(out, {"human_label": 1, "why": "grounded"})
    assert r["score"] == 0 and "judge=0 human=1" in r["comment"]


def test_confusion_metrics():
    outs = [{"score": s} for s in (1, 0, 0, 1)]
    refs = [{"human_label": h} for h in (1, 1, 0, 0)]
    m = {x["key"]: x["score"] for x in judge_confusion(outs, refs)["results"]}
    assert m == {"agreement": 0.5, "too_harsh_rate": 0.25, "too_lenient_rate": 0.25}
