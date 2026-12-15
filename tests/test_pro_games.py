import re

import pytest
from fastapi.testclient import TestClient

from gomind.engine import replay
from gomind.main import app, get_engine
from gomind.pro_games import PRO_GAMES

client = TestClient(app)
CJK = re.compile(r"[一-鿿]")


class FakeEngine:
    def judge(self, level, moves, size=19):
        return {"black_lead": -2.5, "black_win_chance": 0.3, "ownership": [[0.0] * size for _ in range(size)]}


def test_fifty_games_are_listed_without_their_moves():
    games = client.get("/api/pro-games").json()
    assert len(games) == 50
    assert all("moves" not in game and game["move_count"] > 100 for game in games)


def test_a_game_opens_with_its_moves():
    game = client.get("/api/pro-games/alphago-leesedol-4").json()
    assert game["black"] == "AlphaGo" and game["white"] == "Lee Sedol" and game["size"] == 19
    assert game["moves"][77] == [10, 8]  # Lee Sedol's famous wedge at L11, move 78


def test_unknown_game_is_rejected():
    assert client.get("/api/pro-games/nope").status_code == 404


@pytest.mark.parametrize("game", list(PRO_GAMES.values()), ids=lambda game: game["id"])
def test_every_game_is_legal_recent_and_described(game):
    replay([tuple(move) if move else None for move in game["moves"]])
    assert int(game["date"][:4]) >= 2006
    assert game["black"] and game["white"] and game["result"]
    assert game["story"] and not CJK.search(game["story"]) and CJK.search(game["story_zh"])


def test_review_positions_can_be_judged():
    app.dependency_overrides[get_engine] = lambda: FakeEngine()
    try:
        moves = [{"x": 15, "y": 3}, {"x": 3, "y": 15}]
        result = client.post("/api/review/judge", json={"moves": moves}).json()
    finally:
        app.dependency_overrides.clear()
    assert result["summary"].startswith("White leads by about 2.5 points.")
    assert len(result["ownership"]) == 19


def test_chinese_names_and_events():
    game = client.get("/api/pro-games/samsung-17-f3").json()
    assert (game["black_zh"], game["white_zh"]) == ("李世石", "古力")
    assert game["event_zh"] == "第17届三星杯决赛" and game["black_rank_zh"] == "九段"
    assert all(CJK.search(g["black_zh"] + g["white_zh"]) or "AlphaGo" in g["black"] + g["white"]
               for g in PRO_GAMES.values())
    assert all(CJK.search(g["event_zh"]) or "DeepMind" in g["event"] for g in PRO_GAMES.values())


@pytest.fixture
def account(tmp_path):
    from gomind.accounts import Database
    from gomind.main import get_database
    database = Database(tmp_path / "test.db")
    app.dependency_overrides[get_database] = lambda: database
    player = TestClient(app)
    player.post("/api/register", json={"username": "lingxi", "password": "weiqi4dan"})
    yield player
    app.dependency_overrides.clear()


def test_progress_remembers_where_you_stopped_and_how_far_you_got(account):
    assert account.get("/api/pro-games/progress").json() == {}
    account.put("/api/pro-games/alphago-leesedol-4/progress", json={"step": 80})
    account.put("/api/pro-games/alphago-leesedol-4/progress", json={"step": 30})
    assert account.get("/api/pro-games/progress").json() == {"alphago-leesedol-4": {"step": 30, "furthest": 80}}


def test_progress_stays_inside_the_game(account):
    saved = account.put("/api/pro-games/alphago-leesedol-4/progress", json={"step": 9999}).json()
    assert saved["step"] == 180
    assert account.put("/api/pro-games/nope/progress", json={"step": 3}).status_code == 404
    assert account.put("/api/pro-games/alphago-leesedol-4/progress", json={"step": -1}).status_code == 422


def test_progress_needs_an_account():
    assert client.get("/api/pro-games/progress").status_code == 401


def test_pro_game_list_pictures_the_final_position():
    game = client.get("/api/pro-games").json()[0]
    board = replay([tuple(move) for move in PRO_GAMES[game["id"]]["moves"]])["board"]
    black = {(x, y) for y, row in enumerate(board.grid) for x, point in enumerate(row) if point == "B"}
    assert {(x, y) for x, y in game["preview"]["black"]} == black
    assert game["preview"]["view"] == {"x0": 0, "y0": 0, "x1": 18, "y1": 18}
