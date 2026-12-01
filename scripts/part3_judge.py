"""PART 3 · LLM as a judge, and testing the judge before trusting it.

Builds a human-labelled calibration dataset, then runs BOTH groundedness judges over it
as LangSmith experiments ("judge-v1-no-question" and "judge-v2-with-question"). The
evaluator is agreement with the human label; summary metrics show whether a judge is
too harsh or too lenient. Only a judge that meets targets.yaml -> judge is used later.

Run:  python -m scripts.part3_judge
"""

from __future__ import annotations

from restaurant_agent import config

config.require_keys()

from langsmith import Client, evaluate  # noqa: E402

from evals.calibration import agrees_with_human, golden_cases, judge_confusion, judge_target  # noqa: E402
from evals.judges import groundedness, groundedness_v1  # noqa: E402
from evals.report import save  # noqa: E402
from evals.stats import experiment_rows  # noqa: E402
from evals.targets import check, load_targets  # noqa: E402


def ensure_calibration_dataset(client: Client):
    name = config.JUDGE_DATASET_NAME
    if client.has_dataset(dataset_name=name):
        print(f"Dataset already exists: {name}")
        return
    ds = client.create_dataset(dataset_name=name,
                               description="Human-labelled groundedness cases for testing the judge")
    client.create_examples(dataset_id=ds.id, examples=golden_cases())
    print(f"Created calibration dataset with {len(golden_cases())} cases")


def main() -> None:
    client = Client()
    ensure_calibration_dataset(client)
    judges = []
    for fn, prefix in ((groundedness_v1, "judge-v1-no-question"), (groundedness, "judge-v2-with-question")):
        res = evaluate(judge_target(fn), data=config.JUDGE_DATASET_NAME,
                       evaluators=[agrees_with_human], summary_evaluators=[judge_confusion],
                       experiment_prefix=prefix, max_concurrency=4, client=client,
                       metadata={"judge": prefix, "model": config.JUDGE_MODEL})
        rows = experiment_rows(res)
        summary = judge_confusion([r["outputs"] for r in rows], [r["reference"] for r in rows])["results"]
        metrics = {m["key"]: m["score"] for m in summary}
        print(prefix, metrics)
        judges.append({"experiment": res.experiment_name, "n": len(rows), **metrics,
                       "disagreements": [r["comments"]["agrees_with_human"] for r in rows
                                         if r["scores"].get("agrees_with_human") == 0]})
    gate = check(judges[-1], load_targets()["judge"])
    save("part3_judge", {"dataset": config.JUDGE_DATASET_NAME, "judges": judges, "gate": gate})


if __name__ == "__main__":
    main()
