from fastapi.testclient import TestClient

from gomind.intro import INVADER, intro_frames
from gomind.main import app

client = TestClient(app)


def test_intro_shows_the_invading_stone_losing_its_liberties_until_it_is_captured():
    frames = intro_frames()
    liberty_counts = [len(frame["liberties"]) for frame in frames if frame["liberties"]]
    assert liberty_counts[0] == 4 and liberty_counts[-1] == 1
    capture = next(frame for frame in frames if frame["captured"])
    assert capture["captured"] == [list(INVADER)]
    assert capture["board"][INVADER[1]][INVADER[0]] == "."


def test_intro_ends_with_the_score_and_black_winning():
    last = intro_frames()[-1]
    score = last["score"]
    assert score["black"] > score["white"] + score["komi"]
    assert "Black wins by 1.5 points" in last["caption"]
    assert len(last["territory"]["B"]) + len(last["territory"]["W"]) > 0


def test_every_intro_frame_has_a_caption():
    assert all(frame["caption"] for frame in intro_frames())


def test_intro_route_in_chinese():
    intro = client.get("/api/intro", headers={"X-GoMind-Language": "zh"}).json()
    assert intro["size"] == 9
    assert intro["goal"].startswith("围棋的目标")
    assert "黑棋赢 1.5 目" in intro["frames"][-1]["caption"]


def test_every_rule_lesson_has_an_animation():
    lessons = client.get("/api/lessons").json()
    for lesson in lessons:
        assert client.get(f"/api/lessons/{lesson['id']}").json()["has_demo"]
        demo = client.get(f"/api/lessons/{lesson['id']}/demo").json()
        assert demo["frames"] and all(frame["caption"] for frame in demo["frames"])


def test_capture_animation_removes_the_white_stone():
    frames = client.get("/api/lessons/7/demo").json()["frames"]
    assert [len(frame["liberties"]) for frame in frames] == [4, 3, 2, 1, 0]
    assert frames[-1]["captured"] == [[9, 9]]


def test_ko_animation_forbids_taking_back_until_after_a_ko_threat():
    frames = client.get("/api/lessons/13/demo").json()["frames"]
    tried = [frame["tried"]["point"] for frame in frames if frame["tried"]]
    assert tried == [[9, 9], [10, 9]]  # K10 for White, then L10 for Black
    assert frames[5]["captured"] == [[10, 9]]  # after the threat, White may take back


def test_lesson_without_animation_is_not_found():
    assert client.get("/api/lessons/101/demo").status_code == 404
