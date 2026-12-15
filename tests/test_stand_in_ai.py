"""The quick stand-in for KataGo that only the browser tests use (GOMIND_STAND_IN_AI=1)."""

from fastapi.testclient import TestClient

from gomind.engine import StandInEngine, replay
from gomind.main import app, get_engine


def test_stand_in_answers_with_a_legal_move_and_passes_after_a_pass():
    engine = StandInEngine()
    assert engine.choose_move("9k", [(2, 2)], 9) == "J1"  # the far corner of a 9×9 board
    assert engine.choose_move("9k", [(2, 2), (8, 8), None], 9) == "pass"
    moves = [(x, y) for y in range(9) for x in range(9) if (x + y) % 3]  # a crowded board
    move = engine.choose_move("9k", moves[:41], 9)
    assert move != "pass"


def test_the_real_site_uses_katago_unless_the_tests_ask(monkeypatch):
    monkeypatch.delenv("GOMIND_STAND_IN_AI", raising=False)
    assert not isinstance(get_engine(), StandInEngine)
    monkeypatch.setenv("GOMIND_STAND_IN_AI", "1")
    assert isinstance(get_engine(), StandInEngine)
    reply = TestClient(app).post("/api/game/move", json={"level": "1d", "size": 9, "moves": [{"x": 4, "y": 4}]}).json()
    assert reply["status"] == "playing"
    replay([(4, 4), tuple(reply["ai_move"])], 9)  # a legal answer
