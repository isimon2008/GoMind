from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from gomind.accounts import Database
from gomind.joseki import JOSEKI
from gomind.main import app, get_database
from gomind.rules import BLACK, WHITE, Board


@pytest.fixture
def client(tmp_path):
    database = Database(tmp_path / "test.db")  # never the real accounts
    app.dependency_overrides[get_database] = lambda: database
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_joseki_quiz_asks_ten_next_moves_from_real_joseki():
    questions = TestClient(app).get("/api/joseki-quiz").json()["questions"]
    assert len(questions) == 10
    for question in questions:
        moves = [tuple(step["move"]) for step in JOSEKI[question["joseki"]].moves]
        step = moves.index(tuple(question["answer"]))
        assert step >= 1
        # Every earlier move is played with the real rules: some joseki (the small avalanche) capture
        # stones, so the board can hold fewer stones than moves.
        board = Board(19)
        for index, move in enumerate(moves[:step]):
            board.play(*move, BLACK if index % 2 == 0 else WHITE)
        assert question["board"] == board.grid
        assert question["board"][question["answer"][1]][question["answer"][0]] == "."
        assert question["color"] == ("B" if step % 2 == 0 else "W")


def test_joseki_quiz_can_ask_a_move_after_a_capture():
    # Moves 15 and later in the small avalanche come after a capture.
    avalanche = JOSEKI["small_avalanche"]
    with patch("gomind.main.random.sample", return_value=[avalanche] * 10), \
         patch("gomind.main.random.randrange", side_effect=[15, 16, 17, 18, 19] * 2):
        questions = TestClient(app).get("/api/joseki-quiz").json()["questions"]
    for question in questions:
        stones = sum(point != "." for row in question["board"] for point in row)
        step = [tuple(move["move"]) for move in avalanche.moves].index(tuple(question["answer"]))
        assert stones < step  # captured stones are off the board
        assert question["board"][question["answer"][1]][question["answer"][0]] == "."


def test_joseki_quiz_never_asks_the_same_joseki_twice_in_one_round():
    # Before this fix, one round asked "Small point, high approach, one-space jump" three times.
    for _ in range(50):
        questions = TestClient(app).get("/api/joseki-quiz").json()["questions"]
        names = [question["joseki"] for question in questions]
        assert len(set(names)) == len(names)


def test_chinese_calls_joseki_speed_mode_by_the_same_name_as_its_tab():
    script = TestClient(app).get("/static/i18n.js").text
    assert '"Speed mode": "限时模式"' in script
    assert '"Joseki speed mode": "定式限时模式"' in script
    assert "速度模式" not in script


def test_joseki_mistake_list_is_kept_in_the_account_until_taken_off(client):
    client.post("/api/register", json={"username": "josekifan", "password": "corner33", "display_name": "Fan"})
    first, second = list(JOSEKI)[:2]
    client.post("/api/progress", json={"joseki_missed": [first, "not-a-joseki"]})
    progress = client.post("/api/progress", json={"joseki_missed": [second]}).json()
    assert progress["joseki_missed"] == [second, first]
    progress = client.post("/api/progress", json={"joseki_unmissed": [second]}).json()
    assert progress["joseki_missed"] == [first]
