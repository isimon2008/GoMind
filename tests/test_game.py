import pytest
from fastapi.testclient import TestClient

from gomind.engine import ENGINE, EngineUnavailable, gtp_point, point_from_gtp, rank_profile, replay
from gomind.main import app, get_engine
from gomind.rules import IllegalMove


class FakeEngine:
    """Stands in for KataGo so tests are fast and don't need it installed."""

    def __init__(self, reply="D4", score="W+6.5", available=True):
        self.reply, self.score, self.is_available = reply, score, available
        self.calls = []

    def available(self):
        return self.is_available

    def choose_move(self, level, moves, size=19, avoid=None):
        if not self.is_available:
            raise EngineUnavailable("KataGo is not installed on this computer.")
        self.calls.append((level, list(moves)))
        self.avoided = avoid
        self.size = size
        return self.reply

    def count(self, level, moves, size=19):
        return self.score

    def judge(self, level, moves, size=19):
        ownership = [[0.0] * size for _ in range(size)]
        ownership[3][size - 4] = 0.9
        return {"black_lead": 3.3, "black_win_chance": 0.62, "ownership": ownership}


@pytest.fixture
def play():
    engines = []

    def make_client(engine):
        engines.append(engine)
        app.dependency_overrides[get_engine] = lambda: engine
        return TestClient(app)

    yield make_client
    app.dependency_overrides.clear()


def test_gtp_coordinates_skip_the_letter_i():
    assert gtp_point((8, 9)) == "J10"
    assert gtp_point(None) == "pass"
    assert point_from_gtp("J10") == (8, 9)
    assert point_from_gtp("pass") is None


def test_levels_map_to_human_ranks():
    # Kyu levels play like much weaker humans so beginners can win; dan levels match.
    assert rank_profile("9k") == "rank_20k"
    assert rank_profile("5k") == "rank_12k"
    assert rank_profile("1k") == "rank_4k"
    assert rank_profile("3d") == "rank_3d"


def test_replay_counts_captures():
    # Black surrounds the white stone at B18 and captures it.
    moves = [(1, 0), (1, 1), (0, 1), (18, 18), (2, 1), (18, 17), (1, 2)]
    state = replay(moves)
    assert state["board"].get(1, 1) == "."
    assert state["captures"]["B"] == 1


def test_replay_enforces_ko():
    # Builds a ko, Black takes it, and White tries to take back immediately.
    moves = [(1, 0), (2, 0), (0, 1), (3, 1), (1, 2), (2, 2), (18, 18), (1, 1), (2, 1)]
    state = replay(moves)
    assert state["ko_point"] == (1, 1)
    with pytest.raises(IllegalMove):
        replay(moves + [(1, 1)])


def test_ai_answers_a_move(play):
    engine = FakeEngine(reply="D4")
    client = play(engine)
    result = client.post("/api/game/move", json={"level": "5k", "moves": [{"x": 15, "y": 3}]}).json()
    assert result["status"] == "playing"
    assert result["ai_turn"] == "move"
    assert result["board"][15][3] == "W"
    assert engine.calls == [("5k", [(15, 3)])]


def test_illegal_move_is_refused_without_asking_the_ai(play):
    engine = FakeEngine()
    client = play(engine)
    moves = [{"x": 3, "y": 3}, {"x": 15, "y": 15}, {"x": 3, "y": 3}]
    result = client.post("/api/game/move", json={"level": "5k", "moves": moves}).json()
    assert result["status"] == "illegal"
    assert engine.calls == []


def test_two_passes_end_the_game_with_a_score(play):
    client = play(FakeEngine(score="W+6.5"))
    moves = [{"x": 3, "y": 3}, None, None]
    result = client.post("/api/game/move", json={"level": "5k", "moves": moves}).json()
    assert result["status"] == "ended"
    assert "White (the AI) wins by 6.5" in result["message"]


def test_ai_can_resign(play):
    client = play(FakeEngine(reply="resign"))
    result = client.post("/api/game/move", json={"level": "1d", "moves": [{"x": 3, "y": 3}]}).json()
    assert result["status"] == "ended"
    assert "You win" in result["message"]


def test_it_must_be_blacks_turn(play):
    client = play(FakeEngine())
    moves = [{"x": 3, "y": 3}, {"x": 15, "y": 15}]
    assert client.post("/api/game/move", json={"level": "5k", "moves": moves}).status_code == 422


def test_missing_katago_is_reported(play):
    client = play(FakeEngine(available=False))
    assert client.get("/api/game/available").json() == {"available": False}
    response = client.post("/api/game/move", json={"level": "5k", "moves": [{"x": 3, "y": 3}]})
    assert response.status_code == 503


def test_saved_game_position_is_rebuilt():
    client = TestClient(app)
    result = client.post("/api/game/position", json={"moves": [{"x": 3, "y": 3}, {"x": 15, "y": 15}]}).json()
    assert result["board"][3][3] == "B" and result["board"][15][15] == "W"


def test_judge_explains_who_is_ahead(play):
    client = play(FakeEngine())
    result = client.post("/api/game/judge", json={"level": "5k", "moves": [{"x": 15, "y": 3}, {"x": 3, "y": 15}]}).json()
    assert "You (Black) lead by about 3.5 points" in result["summary"]
    assert "62%" in result["summary"]
    assert result["ownership"][3][15] == 0.9


@pytest.mark.skipif(not ENGINE.available(), reason="KataGo is not installed on this computer")
def test_real_katago_judges_a_position():
    estimate = ENGINE.judge("5k", [(15, 3), (3, 15)])
    assert len(estimate["ownership"]) == 19 and len(estimate["ownership"][0]) == 19
    assert 0 <= estimate["black_win_chance"] <= 1
    assert estimate["ownership"][3][15] > 0.5  # the area around Black's own stone looks like Black's


@pytest.mark.skipif(not ENGINE.available(), reason="KataGo is not installed on this computer")
def test_real_katago_counts_quickly():
    import time
    start = time.time()
    score = ENGINE.count("5k", [(15, 3), (3, 15), None, None])
    assert score[:2] in ("B+", "W+") and time.time() - start < 10


@pytest.mark.skipif(not ENGINE.available(), reason="KataGo is not installed on this computer")
def test_real_katago_plays_a_legal_move():
    reply = ENGINE.choose_move("5k", [(15, 3)])
    point = point_from_gtp(reply)
    assert reply == "pass" or replay([(15, 3), point])["board"].get(*point) == "W"


def test_counting_is_only_allowed_after_move_150(play):
    client = play(FakeEngine(score="B+3.5"))
    short = [{"x": 15, "y": 3}] + [None] * 100
    assert client.post("/api/game/count", json={"level": "5k", "moves": short}).status_code == 400
    long = [{"x": 15, "y": 3}] + [None] * 149
    result = client.post("/api/game/count", json={"level": "5k", "moves": long}).json()
    assert result["status"] == "ended"
    assert "Counted at move 150" in result["message"] and "Black (you) wins by 3.5" in result["message"]
    assert len(result["ownership"]) == 19


def test_beginner_moves_are_legal_and_near_the_stones():
    import random
    from gomind.engine import beginner_move
    rng = random.Random(1)
    moves = [(15, 3), (3, 15), (16, 5)]
    for _ in range(20):
        x, y = beginner_move(moves, rng)
        assert min(abs(x - sx) + abs(y - sy) for sx, sy in moves) <= 2
        replay(moves + [(x, y)])  # legal


def test_weakest_level_sometimes_plays_a_beginner_move(play):
    import random
    import gomind.main as main
    engine = FakeEngine(reply="D4")
    client = play(engine)
    main.random_source = random.Random(3)
    replies = []
    for _ in range(20):
        result = client.post("/api/game/move", json={"level": "9k", "moves": [{"x": 15, "y": 3}]}).json()
        replies.append(tuple(result["ai_move"]))
    assert (3, 15) in replies  # KataGo's move (D4)
    assert any(reply != (3, 15) for reply in replies)  # and some beginner moves
    engine.calls.clear()
    for _ in range(5):
        client.post("/api/game/move", json={"level": "3d", "moves": [{"x": 15, "y": 3}]})
    assert len(engine.calls) == 5  # dan levels always use KataGo


def test_small_boards_are_played_on_their_own_size(play):
    engine = FakeEngine(reply="C3")
    client = play(engine)
    result = client.post("/api/game/move", json={"level": "5k", "size": 9, "moves": [{"x": 4, "y": 4}]}).json()
    assert engine.size == 9
    assert len(result["board"]) == 9
    # C3 on a 9×9 board is the third line from the bottom.
    assert result["ai_move"] == [2, 6] and result["board"][6][2] == "W"


def test_moves_off_a_small_board_are_rejected(play):
    client = play(FakeEngine())
    result = client.post("/api/game/move", json={"level": "5k", "size": 9, "moves": [{"x": 15, "y": 3}]}).json()
    assert result["status"] == "illegal" and result["ai_move"] is None


def test_other_board_sizes_are_rejected(play):
    client = play(FakeEngine())
    response = client.post("/api/game/move", json={"level": "5k", "size": 15, "moves": [{"x": 3, "y": 3}]})
    assert response.status_code == 422


def test_small_boards_can_be_counted_sooner(play):
    client = play(FakeEngine(score="B+3.5"))
    moves = [{"x": 4, "y": 4}] + [None] * 29
    assert client.post("/api/game/count", json={"level": "5k", "size": 9, "moves": moves[:29]}).status_code == 400
    result = client.post("/api/game/count", json={"level": "5k", "size": 9, "moves": moves}).json()
    assert "Counted at move 30" in result["message"] and len(result["ownership"]) == 9


def test_ai_plays_the_joseki_it_knows(play, monkeypatch):
    import gomind.main
    monkeypatch.setattr(gomind.main.random_source, "random", lambda: 0.0)  # always use the book
    engine = FakeEngine(reply="C3")
    client = play(engine)
    moves = [{"x": 15, "y": 3}, {"x": 16, "y": 5}, {"x": 13, "y": 2}]  # Q16, R14, O17
    result = client.post("/api/game/move", json={"level": "3k", "moves": moves}).json()
    assert result["ai_move"] == [16, 8]  # R11, the joseki answer
    assert engine.calls == []  # KataGo was not asked


def test_weak_ai_is_told_to_avoid_joseki(play, monkeypatch):
    import gomind.main
    monkeypatch.setattr(gomind.main.random_source, "random", lambda: 0.99)  # no beginner move
    engine = FakeEngine(reply="S16")
    client = play(engine)
    moves = [{"x": 15, "y": 3}, {"x": 16, "y": 5}, {"x": 13, "y": 2}]
    client.post("/api/game/move", json={"level": "9k", "moves": moves})
    assert engine.avoided == [(16, 8)]
