"""Re-read latency / tokens / cost from LangSmith for runs and experiments already in
reports/*.json, without re-running any agent, then re-render RESULTS.md.
Useful because LangSmith prices runs asynchronously.

Run:  python -m scripts.refresh_stats
"""

from __future__ import annotations

import json

from restaurant_agent import config

config.require_keys()

from langsmith import Client  # noqa: E402

from evals.report import load, write_markdown  # noqa: E402
from evals.stats import project_stats  # noqa: E402
from evals.targets import check, load_targets  # noqa: E402


def _save_raw(part: str, data: dict) -> None:
    (config.REPORTS_DIR / f"{part}.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def main() -> None:
    c = Client()
    targets = load_targets()

    p1 = load("part1_traces")
    if p1:
        for row in p1["rows"]:
            run = c.read_run(row["run_id"])
            row.update({
                "latency_s": round((run.end_time - run.start_time).total_seconds(), 2),
                "prompt_tokens": run.prompt_tokens, "completion_tokens": run.completion_tokens,
                "total_tokens": run.total_tokens,
                "cost_usd": round(float(run.total_cost), 6) if run.total_cost is not None else None,
            })
        priced = [r for r in p1["rows"] if r["cost_usd"]]
        hi, lo = max(priced, key=lambda r: r["cost_usd"]), min(priced, key=lambda r: r["cost_usd"])
        p1.update({"cost_ratio": round(hi["cost_usd"] / lo["cost_usd"], 1),
                   "token_ratio": round(hi["total_tokens"] / lo["total_tokens"], 1),
                   "max_q": hi["question"], "min_q": lo["question"]})
        _save_raw("part1_traces", p1)

    for part in ("part2_dataset", "loop"):
        data = load(part)
        if not data:
            continue
        for e in data["experiments"]:
            e["stats"] = project_stats(c, e["experiment"], expected_runs=e["n"], wait_s=10)
            e["gate"] = check({**e["scores"], **e["stats"]}, targets["offline"])
            e["gate_pass"] = all(r["pass"] for r in e["gate"])
        _save_raw(part, data)

    p4 = load("part4_production")
    if p4:
        p4["stats"] = project_stats(c, config.PROD_PROJECT, expected_runs=len(p4["rows"]), wait_s=10)
        p4["metrics"].update(p4["stats"])
        p4["gate"] = check(p4["metrics"], targets["production"])
        _save_raw("part4_production", p4)

    write_markdown()


if __name__ == "__main__":
    main()
