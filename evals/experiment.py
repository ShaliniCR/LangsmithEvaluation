"""One helper to run an experiment and collect everything the report needs."""

from __future__ import annotations

from langsmith import Client, evaluate

from restaurant_agent import config
from restaurant_agent.agent import build_agent, make_target

from .stats import averages, experiment_rows, project_stats
from .targets import check, load_targets


def examples(client: Client, splits: list[str] | None = None) -> list:
    return list(client.list_examples(dataset_name=config.DATASET_NAME, splits=splits))


def run_experiment(client: Client, *, version: str, prefix: str, evaluators: list,
                   data: list, judge: str, description: str = "") -> dict:
    agent = build_agent(version=version)
    results = evaluate(
        make_target(agent),
        data=data,
        evaluators=evaluators,
        experiment_prefix=prefix,
        description=description or f"prompt {version}, judge {judge}",
        metadata={"prompt_version": version, "judge": judge, "model": config.AGENT_MODEL},
        max_concurrency=2,
        client=client,
    )
    rows = experiment_rows(results)
    scores = averages(rows)
    stats = project_stats(client, results.experiment_name, expected_runs=len(rows))
    gate = check({**scores, **stats}, load_targets()["offline"])
    return {
        "experiment": results.experiment_name, "prompt_version": version, "judge": judge,
        "n": len(rows), "scores": scores, "stats": stats, "rows": rows,
        "gate": gate, "gate_pass": all(r["pass"] for r in gate),
    }
