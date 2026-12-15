"""A wrong 死活题 move comes with White's answer and a sentence saying why it fails."""

import pytest
from fastapi.testclient import TestClient

from gomind.engine import EngineUnavailable
from gomind.main import app, get_analyzer
from gomind.rules import WHITE, Board

client = TestClient(app)
CLASSICAL_PROBLEM = 310000203  # Xuanxuan Qijing: the book gives the answer B18 and no White replies
WRONG_MOVE = (3, 1)  # D18


class FakeAnalyzer:
    """Stands in for KataGo: White answers at C18 and owns every point."""

    def __init__(self, works=True):
        self.works = works

    def available(self):
        return True

    def answer_problem(self, grid, black_move, allowed):
        if not self.works:
            raise EngineUnavailable("KataGo stopped unexpectedly.")
        self.allowed = allowed
        board = Board(19, [row[:] for row in grid])
        board.play(*black_move, "B")
        captured = board.play(2, 1, WHITE)
        return {"reply": (2, 1), "captured": captured, "board": board, "ownership": [[-1.0] * 19 for _ in range(19)]}


@pytest.fixture
def analyzer():
    fake = FakeAnalyzer()
    app.dependency_overrides[get_analyzer] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


def wrong_move(problem_id: int, x: int, y: int, headers: dict | None = None) -> dict:
    result = client.post(f"/api/problems/{problem_id}/moves", json={"moves": [{"x": x, "y": y}]}, headers=headers).json()
    assert result["status"] == "failed"
    return result


@pytest.mark.parametrize("problem_id, move, explanation", [
    (148521288, (10, 0), "L19 only fills your own liberty, so White answers at N18 (red dot). "
                         "The marked stones now have 3 liberties and escape."),
    (75350078, (12, 6), "N13 takes a liberty, but White still has 2, so White answers at L13 (red dot). "
                        "Your marked stones are still in atari."),
    (118027838, (2, 0), "C19 takes a liberty, but White still has 2, so White answers at B18 (red dot). "
                        "White can now make two eyes and lives."),
    (103426399, (15, 0), "Q19 takes a liberty, but White still has 7, so White answers at T18 (red dot). "
                         "White took your vital point, so you can make only one eye."),
    (247722436, (12, 0), "N19 only fills your own liberty, so White answers at S19 (red dot). "
                         "White has 2 liberties and you have 1, so White wins the race."),
])
def test_wrong_move_says_in_two_sentences_why_it_fails(problem_id, move, explanation):
    assert wrong_move(problem_id, *move)["why"] == explanation


def test_wrong_move_whose_usual_answer_is_illegal_still_gets_an_explanation():
    # White's usual answer here would be suicide; this used to crash the server.
    result = wrong_move(27363185, 10, 0)
    assert result["reply"] is None
    assert result["why"] == "This doesn't solve it yet: look for the move that works right now."


def test_explanation_is_in_chinese_when_the_page_is():
    result = wrong_move(75350078, 12, 6, headers={"X-GoMind-Language": "zh"})
    assert result["why"] == "N13 紧了一口气，但白棋还有 2 口气，所以白棋应在 L13（红点）。你标记的子还在被打吃。"


def test_problem_page_has_a_place_for_the_explanation():
    assert 'id="problem-why"' in client.get("/").text


def test_katago_answers_for_white_when_the_book_has_no_answer(analyzer):
    result = wrong_move(CLASSICAL_PROBLEM, *WRONG_MOVE)
    assert result["reply"] == [2, 1]
    assert result["board"][1][2] == "W"
    assert result["why"].endswith("so White (KataGo) answers at C18 (red dot). Now your stones at D18 can't be saved.")
    assert analyzer.allowed and all(x <= 10 and y <= 10 for x, y in analyzer.allowed)  # only near the problem


def test_without_katago_the_page_says_the_book_has_no_answer():
    app.dependency_overrides[get_analyzer] = lambda: FakeAnalyzer(works=False)
    try:
        result = wrong_move(CLASSICAL_PROBLEM, *WRONG_MOVE)
    finally:
        app.dependency_overrides.clear()
    assert result["reply"] is None
    assert result["why"] == "This isn't the solution, and the book doesn't show White's answer."
