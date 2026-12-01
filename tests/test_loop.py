from types import SimpleNamespace as NS
from uuid import uuid4

from evals.loop import collect_flagged, promote_to_dataset, send_to_review_queue


class FakeClient:
    def __init__(self, runs=(), feedback=(), examples=(), queues=()):
        self.runs, self.feedback, self.examples, self.queues = list(runs), list(feedback), list(examples), list(queues)
        self.created, self.queued, self.new_queue = [], [], None

    def list_runs(self, **kw):
        assert kw["filter"] == 'has(tags, "production")' and kw["is_root"]
        return iter(self.runs)

    def list_feedback(self, run_ids, feedback_key):
        return iter(f for f in self.feedback if f.run_id in run_ids)

    def list_examples(self, dataset_name):
        return iter(self.examples)

    def create_examples(self, dataset_name, examples):
        self.created += examples

    def list_annotation_queues(self, name):
        return iter(self.queues)

    def create_annotation_queue(self, name, description):
        self.new_queue = NS(id=uuid4(), name=name)
        return self.new_queue

    def add_runs_to_annotation_queue(self, queue_id, run_ids):
        self.queued.append((queue_id, run_ids))


def run(question, user="ravi", first=True):
    return NS(id=uuid4(), inputs={"messages": [{"role": "user", "content": question}]},
              extra={"metadata": {"user_id": user, "thread_id": "t", "first_turn": first}})


def fb(r, key, score):
    return NS(run_id=r.id, key=key, score=score, comment=f"{key}={score}")


def test_collect_flagged_reads_feedback_back_from_langsmith():
    bad, good = run("Tell me about Golden Panda."), run("Tell me about Spice Palace.")
    c = FakeClient([bad, good], [fb(bad, "no_tool_error", 0), fb(bad, "groundedness", 1), fb(good, "no_tool_error", 1)])
    flagged = collect_flagged(c, "p")
    assert len(flagged) == 1 and flagged[0]["question"] == "Tell me about Golden Panda."
    assert set(flagged[0]["failed"]) == {"no_tool_error"} and flagged[0]["user_id"] == "ravi"


def test_review_queue_is_created_once_and_reused():
    c = FakeClient()
    assert send_to_review_queue(c, []) is None
    qid = send_to_review_queue(c, [{"run_id": "r1"}])
    assert c.queued == [(c.new_queue.id, ["r1"])] and qid == str(c.new_queue.id)
    existing = NS(id=uuid4())
    c2 = FakeClient(queues=[existing])
    send_to_review_queue(c2, [{"run_id": "r2"}])
    assert c2.new_queue is None and c2.queued[0][0] == existing.id


def test_promote_only_reviewed_first_turns_without_duplicates():
    reviewed = {"Q1": {"category": "x", "expected_behavior": "e", "required_tools": [[]],
                       "must_include": [], "must_not_include": []},
                "Q3": {"category": "x", "expected_behavior": "e", "required_tools": [[]],
                       "must_include": [], "must_not_include": []}}
    flagged = [
        {"question": "Q1", "first_turn": True, "run_id": "a"},
        {"question": "Q1", "first_turn": True, "run_id": "b"},        # duplicate
        {"question": "Q2", "first_turn": True, "run_id": "c"},        # no reviewed key
        {"question": "Q3", "first_turn": False, "run_id": "d"},       # follow-up turn
        {"question": "Q4", "first_turn": True, "run_id": "e"},
    ]
    c = FakeClient(examples=[NS(inputs={"question": "Q4"})])
    assert promote_to_dataset(c, flagged, reviewed, "ds") == ["Q1"]
    row = c.created[0]
    assert row["split"] == "production" and row["metadata"]["source_run_id"] == "a"
    assert row["inputs"] == {"question": "Q1"}
