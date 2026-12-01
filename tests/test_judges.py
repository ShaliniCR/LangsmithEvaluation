import pytest

from evals import judges
from evals.judges import Verdict

Q = "Compare Spice Palace and Curry House for me."
OUT = {"answer": "Spice Palace is 4.5.", "tool_calls": [{"name": "get_restaurant_details",
                                                       "args": {"restaurant_name": "Spice Palace"}}],
       "tool_outputs": ['{"rating": 4.5}']}


class FakeJudge:
    def __init__(self, score=1):
        self.prompts, self.score = [], score

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return Verdict(reasoning="because", score=self.score)


@pytest.fixture
def fake():
    f = FakeJudge()
    judges.set_judge_model(f)
    yield f
    judges.set_judge_model(None)


def test_groundedness_v2_shows_the_question_to_the_judge(fake):
    r = judges.groundedness({"question": Q}, OUT)
    assert r == {"key": "groundedness", "score": 1, "comment": "because"}
    assert Q in fake.prompts[0] and "not invented" in fake.prompts[0]


def test_groundedness_v1_reproduces_the_bug_by_hiding_the_question(fake):
    judges.groundedness_v1({"question": Q}, OUT)
    assert Q not in fake.prompts[0] and "Spice Palace" not in fake.prompts[0].split("ASSISTANT'S ANSWER")[0]


def test_correctness_uses_answer_key_and_tool_calls(fake):
    judges.correctness({"question": Q}, OUT, {"expected_behavior": "Fetches both and compares."})
    p = fake.prompts[0]
    assert "Fetches both and compares." in p and 'get_restaurant_details({"restaurant_name": "Spice Palace"})' in p


def test_no_tools_is_stated_explicitly(fake):
    judges.groundedness({"question": "hi"}, {"answer": "Hello", "tool_outputs": []})
    assert "(no tools were called)" in fake.prompts[0]


def test_dict_output_is_validated():
    class DictJudge:
        def invoke(self, _):
            return {"reasoning": "x", "score": 0}

    judges.set_judge_model(DictJudge())
    try:
        assert judges.groundedness({"question": "q"}, OUT)["score"] == 0
    finally:
        judges.set_judge_model(None)


def test_verdict_rejects_scores_outside_0_1():
    with pytest.raises(Exception):
        Verdict(reasoning="x", score=2)
