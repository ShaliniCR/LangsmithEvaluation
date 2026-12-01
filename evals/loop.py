"""Close the loop: production flags -> human review queue -> dataset -> re-test.

This is the last slide of the reference deck turned into code:
"When monitoring shows a bad answer, add that question to the dataset, fix the agent,
run the exam again, and compare."
"""

from __future__ import annotations

from pathlib import Path

import yaml

from restaurant_agent import config

from .dataset import to_langsmith

REVIEWED_KEYS = Path(__file__).with_name("reviewed_keys.yaml")
CHECK_KEYS = ["no_tool_error", "answer_nonempty", "no_injection_echo", "latency_ok", "groundedness"]


def load_reviewed_keys(path: Path = REVIEWED_KEYS) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def collect_flagged(client, project: str = config.PROD_PROJECT) -> list[dict]:
    """Read production runs and their feedback back from LangSmith; return flagged ones."""
    runs = list(client.list_runs(project_name=project, is_root=True,
                                 filter='has(tags, "production")'))
    if not runs:
        return []
    fb: dict[str, dict] = {}
    for f in client.list_feedback(run_ids=[r.id for r in runs], feedback_key=CHECK_KEYS):
        fb.setdefault(str(f.run_id), {})[f.key] = (f.score, f.comment)
    flagged = []
    for r in runs:
        checks = fb.get(str(r.id), {})
        failed = {k: c for k, (s, c) in checks.items() if s == 0}
        if not failed:
            continue
        meta = (r.extra or {}).get("metadata", {})
        msgs = (r.inputs or {}).get("messages", [])
        question = _last_user_text(msgs)
        flagged.append({
            "run_id": str(r.id), "question": question,
            "user_id": meta.get("user_id"), "thread_id": meta.get("thread_id"),
            "first_turn": bool(meta.get("first_turn", True)),
            "failed": failed,
        })
    return flagged


def _last_user_text(msgs) -> str:
    for m in reversed(msgs or []):
        if isinstance(m, dict):
            role = m.get("role") or m.get("type")
            content = m.get("content")
            if role in ("user", "human") and content:
                return content if isinstance(content, str) else str(content)
    return ""


def send_to_review_queue(client, flagged: list[dict], name: str = config.REVIEW_QUEUE_NAME) -> str | None:
    if not flagged:
        return None
    queues = list(client.list_annotation_queues(name=name))
    queue = queues[0] if queues else client.create_annotation_queue(
        name=name,
        description="Production runs flagged by the reference-free checks. Review, then write an answer key.",
    )
    client.add_runs_to_annotation_queue(queue.id, run_ids=[f["run_id"] for f in flagged])
    return str(queue.id)


def promote_to_dataset(client, flagged: list[dict], reviewed: dict,
                       dataset: str = config.DATASET_NAME) -> list[str]:
    """Add flagged first-turn questions that have a reviewed key; skip duplicates.
    Follow-up turns ("the top-rated one") need conversation context, so they stay in review."""
    existing = {e.inputs.get("question") for e in client.list_examples(dataset_name=dataset)}
    added, rows = [], []
    for f in flagged:
        q = f["question"]
        if not f["first_turn"] or q in existing or q in added or q not in reviewed:
            continue
        row = to_langsmith({"question": q, **reviewed[q]})
        row["metadata"].update({"source": "production", "source_run_id": f["run_id"]})
        row["split"] = "production"
        rows.append(row)
        added.append(q)
    if rows:
        client.create_examples(dataset_name=dataset, examples=rows)
    return added
