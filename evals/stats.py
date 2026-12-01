"""Read numbers back from LangSmith so reports always match what the UI shows.

Tokens, cost and latency are never estimated locally: they come from LangSmith's own
project statistics (the same source as the screenshots).
"""

from __future__ import annotations

import time
from collections import defaultdict
from datetime import timedelta


def _seconds(v) -> float | None:
    if v is None:
        return None
    if isinstance(v, timedelta):
        return round(v.total_seconds(), 2)
    return round(float(v), 2)


def project_stats(client, project_name: str, expected_runs: int, wait_s: int = 120) -> dict:
    """Poll until LangSmith has ingested every run and priced it, then return stats."""
    deadline = time.time() + wait_s
    while True:
        p = client.read_project(project_name=project_name, include_stats=True)
        ready = (p.run_count or 0) >= expected_runs and p.total_cost is not None
        if ready or time.time() > deadline:
            break
        time.sleep(5)
    n = p.run_count or 0
    cost = float(p.total_cost) if p.total_cost is not None else None
    return {
        "project": project_name,
        "url": getattr(p, "url", None),
        "run_count": n,
        "latency_p50_s": _seconds(p.latency_p50),
        "latency_p99_s": _seconds(p.latency_p99),
        "prompt_tokens": p.prompt_tokens,
        "completion_tokens": p.completion_tokens,
        "total_tokens": p.total_tokens,
        "total_cost_usd": round(cost, 5) if cost is not None else None,
        "cost_per_question_usd": round(cost / n, 5) if cost is not None and n else None,
        "error_rate": round(float(p.error_rate), 3) if p.error_rate is not None else None,
    }


def experiment_rows(results) -> list[dict]:
    """One dict per example: question, answer, tools and every grader's score/comment."""
    rows = []
    for r in results:
        ex, run = r["example"], r["run"]
        scores = {e.key: e.score for e in r["evaluation_results"]["results"]}
        comments = {e.key: e.comment for e in r["evaluation_results"]["results"]}
        out = run.outputs or {}
        rows.append({
            "question": ex.inputs.get("question"),
            "split": (ex.metadata or {}).get("dataset_split", None),
            "answer": out.get("answer", out.get("reasoning")),
            "tools_called": out.get("tools_called"),
            "scores": scores,
            "comments": comments,
            "error": run.error,
            "outputs": out,
            "reference": ex.outputs or {},
        })
    return rows


def averages(rows: list[dict]) -> dict:
    sums, counts = defaultdict(float), defaultdict(int)
    for row in rows:
        for k, v in row["scores"].items():
            if v is not None:
                sums[k] += float(v)
                counts[k] += 1
    return {k: round(sums[k] / counts[k], 3) for k in sums}
