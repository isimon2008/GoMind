import pytest
from fastapi.testclient import TestClient

from gomind.accounts import Database
from gomind.engine import ANALYZER
from gomind.main import app, get_analyzer, get_database


class FakeAnalyzer:
    """Stands in for KataGo's standard network: Black's win rate drops by 1% per move."""

    def __init__(self):
        self.calls = 0
        self.model = type("Model", (), {"name": "fake-model"})()

    def available(self):
        return True

    def evaluate(self, moves, size=19):
        self.calls += 1
        return {"black_win_rate": 0.5 - 0.01 * len(moves), "black_lead": -0.5, "best_move": (16, 3)}


@pytest.fixture
def client(tmp_path):
    analyzer = FakeAnalyzer()
    database = Database(tmp_path / "test.db")
    app.dependency_overrides[get_analyzer] = lambda: analyzer
    app.dependency_overrides[get_database] = lambda: database
    yield TestClient(app), analyzer
    app.dependency_overrides.clear()


def test_analysis_gives_win_rate_and_best_move(client):
    test_client, _ = client
    result = test_client.post("/api/analyze", json={"moves": [{"x": 15, "y": 3}]}).json()
    assert result["black_win_rate"] == 0.49
    assert result["to_move"] == "W"
    assert result["best_move"] == [16, 3]
    assert result["best_move_black_win_rate"] == 0.48  # the position after the best move


def test_analysis_of_the_empty_board(client):
    test_client, _ = client
    result = test_client.post("/api/analyze", json={"moves": []}).json()
    assert result["to_move"] == "B"


def test_analysis_is_cached(client):
    test_client, analyzer = client
    body = {"moves": [{"x": 15, "y": 3}]}
    test_client.post("/api/analyze", json=body)
    calls = analyzer.calls
    test_client.post("/api/analyze", json=body)
    assert analyzer.calls == calls


def test_illegal_research_position_is_rejected(client):
    test_client, _ = client
    body = {"moves": [{"x": 3, "y": 3}, {"x": 3, "y": 3}]}
    assert test_client.post("/api/analyze", json=body).status_code == 422


@pytest.mark.skipif(not ANALYZER.available(), reason="KataGo's standard network is not installed on this computer")
def test_real_analysis_suggests_a_legal_move():
    result = ANALYZER.evaluate([(15, 3), (3, 15)])
    assert 0 <= result["black_win_rate"] <= 1
    x, y = result["best_move"]
    assert (x, y) not in [(15, 3), (3, 15)]
