"""PART 2 · Dataset-based evaluation (the reference deck's flow, unchanged).

Step 4  save the question paper (10 questions + answer key) as a LangSmith dataset
Step 8  baseline exam: prompt v1, 5 graders
Step 9  same exam for prompt v2 (3 extra rules)
The groundedness judge here is the deck's judge (v1). Part 3 tests that judge.

Run:  python -m scripts.part2_dataset
"""

from __future__ import annotations

from restaurant_agent import config

config.require_keys()

from langsmith import Client  # noqa: E402

from evals.dataset import ensure_dataset  # noqa: E402
from evals.experiment import examples, run_experiment  # noqa: E402
from evals.graders import must_include, must_not_include, tool_selection  # noqa: E402
from evals.judges import correctness, groundedness_v1  # noqa: E402
from evals.report import save  # noqa: E402

EVALUATORS = [tool_selection, must_include, must_not_include, correctness, groundedness_v1]


def main() -> None:
    client = Client()
    ensure_dataset(client, config.DATASET_NAME)
    base = examples(client, splits=["base"])  # the original 10, even after the loop adds more
    exps = []
    for version, prefix in (("v1", "baseline"), ("v2", "v2-stricter-prompt")):
        e = run_experiment(client, version=version, prefix=prefix, evaluators=EVALUATORS,
                           data=base, judge="v1-no-question")
        print(e["experiment"], e["scores"], e["stats"])
        exps.append(e)
    save("part2_dataset", {"dataset": config.DATASET_NAME, "experiments": exps})


if __name__ == "__main__":
    main()
