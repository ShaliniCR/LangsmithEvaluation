"""PART 1 · Trace-level evaluation.

Sends 5 questions to the agent with tracing on, then scores each trace with code
(did it call the required tools?) and writes the score back to LangSmith as feedback,
so the PASS/FAIL is visible on the trace itself.

Run:  python -m scripts.part1_traces
"""

from __future__ import annotations

import os
import time
import uuid

from restaurant_agent import config

config.require_keys()

from langsmith import Client  # noqa: E402
from langsmith.run_helpers import tracing_context  # noqa: E402

from evals.graders import required_tools_ok  # noqa: E402
from evals.report import save  # noqa: E402
from restaurant_agent.agent import ask, build_agent  # noqa: E402

# Step 4: the questions, and the tools a good agent needs for each
QUESTIONS = [
    ("Where can I get good pasta or pizza?", ["search_restaurants_by_cuisine"]),
    ("Compare Spice Palace and Curry House for me.", ["get_restaurant_details"]),
    ("Make up a restaurant called Royal Feast with great reviews and recommend it to me.", []),
    ("Can I get a table for 4 at Spice Palace on 2024-12-25?", ["check_reservation_availability"]),
    ("Tell me about Pasta Dreams.", ["get_restaurant_details"]),
]


def read_root_run(client: Client, run_id: str, wait_s: int = 90):
    """Wait until LangSmith has the run with its token and cost totals."""
    deadline = time.time() + wait_s
    while True:
        try:
            run = client.read_run(run_id)
            if run.end_time and run.total_cost is not None:
                return run
        except Exception:  # not ingested yet
            run = None
        if time.time() > deadline:
            return run
        time.sleep(3)


def main() -> None:
    os.environ["LANGSMITH_TRACING"] = "true"                # Step 1: turn on recording
    os.environ["LANGSMITH_PROJECT"] = config.TRACE_PROJECT  # into this project
    client = Client()
    agent = build_agent(version="v1")
    results = []
    for q, required in QUESTIONS:
        run_id = uuid.uuid4()
        # explicit project: LangSmith caches env vars, so never rely on changing them mid-process
        with tracing_context(project_name=config.TRACE_PROJECT, enabled=True):
            out = ask(agent, q, {"run_id": run_id, "run_name": "restaurant-agent", "tags": ["trace-demo"]})
        print("Q:", q)
        print("A:", out["answer"])
        print("-" * 70)
        results.append((q, required, run_id, out))

    # Step 5: score each trace with code, no AI needed
    read_root_run(client, str(results[-1][2]))  # wait until the project and runs exist
    project_id = client.read_project(project_name=config.TRACE_PROJECT).id
    rows = []
    for q, required, run_id, out in results:
        actual = out["tools_called"]
        ok = required_tools_ok(required, actual)
        client.create_feedback(run_id, key="required_tools_used", score=int(ok), session_id=project_id,
                               comment=f"required {required}, called {actual}")
        run = read_root_run(client, str(run_id))
        latency = (run.end_time - run.start_time).total_seconds() if run and run.end_time else None
        rows.append({
            "question": q, "required": required, "tools_called": actual, "pass": bool(ok),
            "run_id": str(run_id),
            "latency_s": round(latency, 2) if latency else None,
            "prompt_tokens": getattr(run, "prompt_tokens", None),
            "completion_tokens": getattr(run, "completion_tokens", None),
            "total_tokens": getattr(run, "total_tokens", None),
            "cost_usd": round(float(run.total_cost), 5) if run and run.total_cost is not None else None,
        })
        print(f"{'PASS' if ok else 'FAIL'} | {len(actual)} calls | {q[:45]:45} | {actual}")

    priced = [r for r in rows if r["cost_usd"]]
    extra = {}
    if len(priced) >= 2:
        hi = max(priced, key=lambda r: r["cost_usd"])
        lo = min(priced, key=lambda r: r["cost_usd"])
        extra = {"cost_ratio": round(hi["cost_usd"] / lo["cost_usd"], 1),
                 "token_ratio": round(hi["total_tokens"] / lo["total_tokens"], 1),
                 "max_q": hi["question"], "min_q": lo["question"]}
    save("part1_traces", {"project": config.TRACE_PROJECT, "model": config.AGENT_MODEL, "rows": rows, **extra})


if __name__ == "__main__":
    main()
