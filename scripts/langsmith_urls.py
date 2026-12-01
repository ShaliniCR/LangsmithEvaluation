"""Print the LangSmith URLs used in docs/SCREENSHOTS.md, for the experiments in reports/*.json.
Run: python -m scripts.langsmith_urls"""

from __future__ import annotations

import json
import warnings

from restaurant_agent import config

warnings.filterwarnings("ignore")
config.require_keys()

from langsmith import Client  # noqa: E402

from evals.report import load  # noqa: E402


def main() -> dict:
    c = Client()
    urls: dict[str, str] = {}

    def proj(name):
        try:
            return c.read_project(project_name=name)
        except Exception:
            return None

    for key, name in (("traces", config.TRACE_PROJECT), ("prod", config.PROD_PROJECT)):
        p = proj(name)
        if p:
            urls[key] = p.url
    for key, name in (("dataset", config.DATASET_NAME), ("judge_dataset", config.JUDGE_DATASET_NAME)):
        if c.has_dataset(dataset_name=name):
            ds = c.read_dataset(dataset_name=name)
            urls[key] = ds.url
            urls[key + "_id"] = str(ds.id)
    for part, key in (("part2_dataset", "experiments"), ("part3_judge", "judges"), ("loop", "experiments")):
        data = load(part) or {}
        for e in data.get(key, []):
            p = proj(e["experiment"])
            if p:
                urls[e["experiment"]] = p.url
                urls[e["experiment"] + "_id"] = str(p.id)
    queues = list(c.list_annotation_queues(name=config.REVIEW_QUEUE_NAME))
    if queues:
        urls["queue_id"] = str(queues[0].id)
    urls["host"] = c._host_url
    print(json.dumps(urls, indent=2))
    return urls


if __name__ == "__main__":
    main()
