import time

import pytest
from fastapi.testclient import TestClient

from gomind.accounts import Database
from gomind.engine import EngineUnavailable
from gomind.main import app, get_database, get_engine
from gomind.matches import CODE_LENGTH, new_clock, normalize_code, spend


class FakeEngine:
    """Stands in for KataGo: counting says Black wins by 3.5."""

    def judge(self, level, moves, size=19):
        return {"black_lead": 3.5, "black_win_chance": 0.7, "ownership": [[0.5] * size for _ in range(size)]}

    def count(self, level, moves, size=19):
        return "B+3.5"


class NoEngine:
    def judge(self, level, moves, size=19):
        raise EngineUnavailable("KataGo is not installed on this computer.")

    count = judge


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "test.db")
    app.dependency_overrides[get_database] = lambda: database
    app.dependency_overrides[get_engine] = lambda: FakeEngine()
    yield database
    app.dependency_overrides.clear()


def player(username):
    client = TestClient(app)  # each player has their own browser cookies
    client.post("/api/register", json={"username": username, "password": "weiqi4dan"})
    return client


@pytest.fixture
def players(database):
    return player("lingxi"), player("friend")


def start(players, **settings):
    black, white = players
    match = black.post("/api/matches", json={"size": 9, "time_control": ""} | settings).json()
    joined = white.post("/api/matches/join", json={"code": match["code"].lower()}).json()
    return match["id"], joined


def move(client, match_id, x=None, y=None):
    body = {"move": None if x is None else {"x": x, "y": y}}
    return client.post(f"/api/matches/{match_id}/move", json=body)


def test_creating_a_game_gives_an_invite_code(players):
    black, _ = players
    match = black.post("/api/matches", json={"size": 13, "time_control": "blitz"}).json()
    assert len(match["code"]) == CODE_LENGTH
    assert match["status"] == "waiting" and match["my_color"] == "B" and match["white"] is None
    assert len(match["board"]) == 13


def test_a_friend_joins_with_the_code_and_plays_white(players):
    match_id, joined = start(players)
    assert joined["status"] == "playing" and joined["my_color"] == "W"
    assert joined["black"]["name"] == "lingxi" and joined["white"]["name"] == "friend"


def test_both_players_see_each_others_moves(players):
    black, white = players
    match_id, _ = start(players)
    assert move(black, match_id, 4, 4).status_code == 200
    seen = white.get(f"/api/matches/{match_id}").json()
    assert seen["board"][4][4] == "B" and seen["turn"] == "W"


def test_players_can_only_move_on_their_turn(players):
    black, white = players
    match_id, _ = start(players)
    assert move(white, match_id, 4, 4).status_code == 409
    move(black, match_id, 4, 4)
    assert move(black, match_id, 2, 2).status_code == 409


def test_illegal_moves_are_rejected(players):
    black, white = players
    match_id, _ = start(players)
    move(black, match_id, 4, 4)
    assert move(white, match_id, 4, 4).status_code == 422
    assert move(white, match_id, 15, 3).status_code == 422  # off the 9×9 board


def test_wrong_code_and_full_games_are_refused(players, database):
    black, white = players
    assert white.post("/api/matches/join", json={"code": "ZZZZZZ"}).status_code == 404
    match_id, _ = start(players)
    code = black.get(f"/api/matches/{match_id}").json()["code"]
    third = player("stranger")
    assert third.post("/api/matches/join", json={"code": code}).status_code == 409
    assert third.get(f"/api/matches/{match_id}").status_code == 404  # outsiders cannot watch


def test_join_needs_an_account(database):
    assert TestClient(app).post("/api/matches/join", json={"code": "ABCDEF"}).status_code == 401


def test_resigning_ends_the_game_and_saves_it_for_both(players):
    black, white = players
    match_id, _ = start(players)
    move(black, match_id, 4, 4)
    result = white.post(f"/api/matches/{match_id}/resign").json()
    assert result["status"] == "ended" and result["winner"] == "B"
    assert result["result"] == "Black wins by resignation."
    assert move(black, match_id, 2, 2).status_code == 409
    for client, color, opponent in ((black, "B", "friend"), (white, "W", "lingxi")):
        game = client.get("/api/games").json()[0]
        assert game["level"] == "human" and game["color"] == color and game["opponent"] == opponent
        assert client.get(f"/api/games/{game['id']}").json()["moves"] == [[4, 4]]


def test_two_passes_count_the_game(players):
    black, white = players
    match_id, _ = start(players)
    move(black, match_id, 4, 4)
    move(white, match_id)
    result = move(black, match_id).json()
    assert result["status"] == "ended" and result["reason"] == "count"
    assert result["result"] == "Black wins by 3.5 points."


def test_two_passes_count_stones_without_katago(players):
    black, white = players
    app.dependency_overrides[get_engine] = lambda: NoEngine()
    match_id, _ = start(players)
    move(black, match_id, 4, 4)
    move(white, match_id)
    result = move(black, match_id).json()
    # Black's one stone owns the whole 9×9 board: 81 - 7.5 komi.
    assert result["winner"] == "B" and result["margin"] == 73.5


def test_counting_early_is_not_allowed(players):
    black, _ = players
    match_id, _ = start(players)
    assert black.post(f"/api/matches/{match_id}/count").status_code == 400


def test_judging_does_not_change_the_game(players):
    black, white = players
    match_id, _ = start(players)
    judged = white.post(f"/api/matches/{match_id}/judge").json()
    assert "Black leads by about 3.5 points." in judged["summary"]
    assert black.get(f"/api/matches/{match_id}").json()["status"] == "playing"


def test_there_is_no_take_back(players):
    black, _ = players
    match_id, _ = start(players)
    move(black, match_id, 4, 4)
    assert black.delete(f"/api/matches/{match_id}/move").status_code in (404, 405)


def test_running_out_of_time_loses(players, database):
    black, white = players
    match_id, _ = start(players, time_control="blitz")
    # Pretend Black's turn started long ago: 10 minutes of main time and 3 periods are gone.
    database.run("UPDATE matches SET turn_started_at = ? WHERE id = ?", (time.time() - 10 * 60 - 31 * 3, match_id))
    result = white.get(f"/api/matches/{match_id}").json()
    assert result["status"] == "ended" and result["result"] == "White wins on time."


def test_moves_take_time_off_the_clock(players, database):
    black, _ = players
    match_id, _ = start(players, time_control="blitz")
    database.run("UPDATE matches SET turn_started_at = ? WHERE id = ?", (time.time() - 60, match_id))
    result = move(black, match_id, 4, 4).json()
    assert 538 < result["clock"]["black"]["main"] < 541 and result["clock"]["white"]["main"] == 600


def test_open_games_are_listed_so_players_can_return(players):
    black, white = players
    match_id, _ = start(players)
    assert [match["id"] for match in white.get("/api/matches").json()] == [match_id]
    white.post(f"/api/matches/{match_id}/resign")
    assert white.get("/api/matches").json() == []


def test_unused_invitations_can_be_cancelled(players):
    black, white = players
    match = black.post("/api/matches", json={"size": 19, "time_control": ""}).json()
    assert black.post(f"/api/matches/{match['id']}/cancel").json() == {"cancelled": True}
    assert white.post("/api/matches/join", json={"code": match["code"]}).status_code == 409
    assert black.get("/api/games").json() == []  # a cancelled invitation is not a game


def test_byoyomi_periods_are_used_up_one_at_a_time():
    clock = new_clock("blitz")["black"]
    after_main, lost = spend(clock, 600 + 45, "blitz")  # 15 s into the second period
    assert after_main == {"main": 0.0, "periods": 2} and not lost
    after_period, lost = spend(after_main, 29, "blitz")  # inside one period: none used up
    assert after_period["periods"] == 2 and not lost
    assert spend(after_period, 61, "blitz")[1]  # two more periods gone: out of time


def test_codes_are_forgiving_about_case_and_spaces():
    assert normalize_code(" k7q d2m ") == "K7QD2M"
