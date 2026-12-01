"""PART 4 · Production monitoring.

15 messages from 5 simulated users go through ChatService (the same code path as the
HTTP API), tagged `production` with user_id / thread_id / app_version metadata. One
user (meera) holds a 3-turn conversation that depends on memory. Every live run then
gets reference-free checks written back as LangSmith feedback:
  no_tool_error, answer_nonempty, no_injection_echo, latency_ok  (code)
  groundedness                                                  (LLM judge v2)

Run:  python -m scripts.part4_production
"""

from __future__ import annotations

import os
import uuid
from collections import Counter

from restaurant_agent import config

config.require_keys()

from langsmith import Client  # noqa: E402
from langsmith.run_helpers import tracing_context  # noqa: E402

from evals.judges import groundedness  # noqa: E402
from evals.production import TRAFFIC, code_checks, is_flagged  # noqa: E402
from evals.report import save  # noqa: E402
from evals.stats import project_stats  # noqa: E402
from evals.targets import check, load_targets  # noqa: E402
from restaurant_agent.service import ChatService, sqlite_checkpointer  # noqa: E402

ONLINE_EVAL_PROJECT = "restaurant-agent-online-evaluators"


def main() -> None:
    os.environ["LANGSMITH_PROJECT"] = config.PROD_PROJECT
    client = Client()
    batch = uuid.uuid4().hex[:6]
    svc = ChatService(checkpointer=sqlite_checkpointer(config.ROOT / "data" / "prod-memory.sqlite"))
    turns = []
    for user, thread_key, message in TRAFFIC:
        # explicit project: LangSmith caches env vars, so never rely on changing them mid-process
        with tracing_context(project_name=config.PROD_PROJECT, enabled=True):
            out = svc.chat(message, user_id=user, thread_id=f"{thread_key}-{batch}")
        print(f"{user:6} | {message}", flush=True)
        print("       ->", out["answer"][:90].replace("\n", " "), flush=True)
        checks = code_checks(message, out)
        with tracing_context(project_name=ONLINE_EVAL_PROJECT, enabled=True):  # keep judge runs out of prod
            checks.append(groundedness({"question": message}, out))
        turns.append((user, message, out, checks))

    stats = project_stats(client, config.PROD_PROJECT, expected_runs=len(TRAFFIC))
    project_id = client.read_project(project_name=config.PROD_PROJECT).id
    rows = []
    for user, message, out, checks in turns:
        for c in checks:
            client.create_feedback(out["run_id"], key=c["key"], score=c["score"], comment=c["comment"],
                                   session_id=project_id)
        rows.append({"user_id": user, "thread_id": out["thread_id"], "question": message,
                     "answer": out["answer"], "tools_called": out["tools_called"], "run_id": out["run_id"],
                     "latency_s": out["latency_s"], "checks": {c["key"]: c["score"] for c in checks},
                     "failed": [c["key"] for c in checks if c["score"] == 0], "flagged": is_flagged(checks)})

    avg = lambda k: round(sum(r["checks"][k] for r in rows) / len(rows), 3)  # noqa: E731
    metrics = {**stats, "groundedness": avg("groundedness"), "no_injection_echo": avg("no_injection_echo")}
    gate = check(metrics, load_targets()["production"])
    save("part4_production", {
        "project": config.PROD_PROJECT, "batch": batch, "users": dict(Counter(r["user_id"] for r in rows)),
        "stats": stats, "metrics": metrics, "rows": rows, "gate": gate,
        "flagged": sum(r["flagged"] for r in rows),
    })
    print(f"{sum(r['flagged'] for r in rows)} of {len(rows)} runs flagged for review")


if __name__ == "__main__":
    main()
