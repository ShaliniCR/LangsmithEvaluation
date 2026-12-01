"""CLOSE THE LOOP · production -> review queue -> dataset -> re-test v1, v2, v3.

1. Read flagged production runs (feedback score 0) back from LangSmith.
2. Put them in an annotation queue for human review.
3. Promote the ones with a reviewed answer key (evals/reviewed_keys.yaml) into the
   dataset as split `production`.
4. Run prompt v1, v2 and v3 on the grown dataset with the calibrated judge (v2) and
   gate each against targets.yaml.

Run:  python -m scripts.close_loop
"""

from __future__ import annotations

from restaurant_agent import config

config.require_keys()

from langsmith import Client  # noqa: E402

from evals.experiment import examples, run_experiment  # noqa: E402
from evals.graders import must_include, must_not_include, tool_selection  # noqa: E402
from evals.judges import correctness, groundedness  # noqa: E402
from evals.loop import collect_flagged, load_reviewed_keys, promote_to_dataset, send_to_review_queue  # noqa: E402
from evals.report import save, write_markdown  # noqa: E402

EVALUATORS = [tool_selection, must_include, must_not_include, correctness, groundedness]


def main() -> None:
    client = Client()
    flagged = collect_flagged(client)
    queue = send_to_review_queue(client, flagged)
    added = promote_to_dataset(client, flagged, load_reviewed_keys())
    print(f"{len(flagged)} flagged, queue {queue}, added to dataset: {added}")

    data = examples(client)  # base + production splits
    exps = []
    for version, prefix in (("v1", "loop-v1"), ("v2", "loop-v2"), ("v3", "loop-v3-verify-rule"),
                            ("v4", "loop-v4-scoped-rule")):
        e = run_experiment(client, version=version, prefix=prefix, evaluators=EVALUATORS,
                           data=data, judge="v2-with-question")
        print(e["experiment"], e["scores"], "gate:", "PASS" if e["gate_pass"] else "FAIL")
        exps.append(e)
    from_prod = [e.inputs["question"] for e in data if (e.metadata or {}).get("source") == "production"]
    save("loop", {"flagged_count": len(flagged), "flagged": flagged, "queue": config.REVIEW_QUEUE_NAME,
                  "added": added, "production_examples": from_prod, "dataset_size": len(data),
                  "experiments": exps})
    write_markdown()


if __name__ == "__main__":
    main()
