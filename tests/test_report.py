from evals import report
from restaurant_agent import config


def exp(name, score):
    return {"experiment": name, "scores": {"correctness": 1.0, "groundedness": score},
            "stats": {"latency_p50_s": 2.9, "latency_p99_s": 4.1, "cost_per_question_usd": 0.0061},
            "rows": [{"question": "Q9", "scores": {"groundedness": 0}, "comments": {"groundedness": "made up price"}}],
            "gate": [{"metric": "groundedness", "value": score, "target": ">= 0.9", "pass": score >= 0.9}],
            "gate_pass": score >= 0.9}


def test_report_is_rendered_only_from_saved_json(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path)
    report.save("part2_dataset", {"experiments": [exp("baseline-1", 0.8), exp("v2-2", 0.9)]})
    report.save("loop", {"queue": "q", "flagged_count": 3, "added": ["Tell me about Golden Panda."],
                         "experiments": [exp("loop-v3", 0.95)]})
    report.write_markdown()
    md = (tmp_path / "RESULTS.md").read_text(encoding="utf-8")
    assert "baseline-1" in md and "v2-2" in md and "0.80" in md
    assert "made up price" in md and "Golden Panda" in md and "PASS" in md
    assert "Part 1" not in md  # sections without data are omitted, not invented


def test_number_formatting():
    assert report._fmt(None) == "–" and report._fmt(0.0061) == "0.0061" and report._fmt(0.8) == "0.80"
    # same precision as the LangSmith UI, so tables match screenshots digit for digit
    assert report._fmt(0.013771) == "0.01377" and report._fmt(0.0060461) == "0.006046"
    assert report._fmt(0.0) == "0.00"
