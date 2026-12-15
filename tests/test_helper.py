"""The question robot answers Go questions through Claude; these tests stand in a fake Claude."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from gomind.helper import QUESTIONS_PER_HOUR, SYSTEM_PROMPT, Helper
from gomind.main import app, get_helper

client = TestClient(app)


class FakeClaude:
    """Records what was sent and answers like Claude would."""

    def __init__(self, answer="Ko is when a capture could be repeated forever, so you must play elsewhere first."):
        self.sent = []
        self.answer = answer
        self.messages = SimpleNamespace(create=self.create)

    def create(self, **request):
        self.sent.append(request)
        return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=self.answer)])


@pytest.fixture
def claude():
    fake = FakeClaude()
    app.dependency_overrides[get_helper] = lambda: Helper(fake)
    yield fake
    app.dependency_overrides.clear()


def ask(*turns, headers=None):
    roles = ["user", "assistant"]
    conversation = [{"role": roles[index % 2], "content": text} for index, text in enumerate(turns)]
    return client.post("/api/helper", json={"conversation": conversation}, headers=headers)


def test_robot_answers_a_go_question(claude):
    response = ask("What is ko?")
    assert response.status_code == 200
    assert response.json()["answer"].startswith("Ko is when")
    assert claude.sent[0]["messages"] == [{"role": "user", "content": "What is ko?"}]
    assert claude.sent[0]["system"] == SYSTEM_PROMPT


def test_robot_is_told_to_answer_only_go_questions():
    assert "Answer only questions about Go" in SYSTEM_PROMPT
    assert "Do not answer the other question" in SYSTEM_PROMPT


def test_follow_up_question_includes_the_earlier_answer(claude):
    ask("What is ko?", "Ko is a repeating capture.", "Can I take it back right away?")
    assert [turn["role"] for turn in claude.sent[0]["messages"]] == ["user", "assistant", "user"]


def test_empty_or_too_long_questions_are_rejected(claude):
    assert ask("   ").status_code == 422
    assert ask("x" * 501).status_code == 422
    assert claude.sent == []


def test_rejection_is_in_chinese_when_the_page_is(claude):
    assert ask("   ", headers={"X-GoMind-Language": "zh"}).json()["detail"] == "请输入一个问题。"


def test_too_many_questions_in_an_hour_are_refused(claude):
    app.dependency_overrides[get_helper] = lambda: helper
    helper = Helper(claude)
    for _ in range(QUESTIONS_PER_HOUR):
        assert ask("What is an eye?").status_code == 200
    assert ask("What is an eye?").status_code == 429


def test_without_a_key_the_robot_says_it_isnt_set_up(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    app.dependency_overrides[get_helper] = lambda: Helper()
    try:
        response = ask("What is ko?")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert response.json()["detail"] == "The helper robot isn't set up yet."


def test_robot_button_is_on_the_page():
    page = client.get("/").text
    assert 'id="helper-button"' in page and "/static/helper.js" in page
