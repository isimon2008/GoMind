from fastapi.testclient import TestClient

from gomind.main import app
from gomind.tutorials import ATARI, CAPTURE, CAPTURING_POINT, SUICIDE, SUICIDE_POINT, YOUR_STONE, tutorial_frames

client = TestClient(app)
WHITE_STONE = (4, 4)  # E5 in the capture tutorial
LAST_LIBERTY = CAPTURE.answer  # D5
ESCAPE = ATARI.answer  # E4


def click(x, y, name="capture", headers=None):
    return client.post(f"/api/tutorials/{name}/move", json={"x": x, "y": y}, headers=headers or {})


# ---------- Lesson 1: liberties and capturing ----------

def test_animation_takes_away_the_white_stones_liberties_one_at_a_time():
    frames = tutorial_frames(CAPTURE)
    assert [len(frame["liberties"]) for frame in frames[:4]] == [4, 3, 2, 1]
    assert frames[3]["liberties"] == [list(LAST_LIBERTY)]
    assert all(frame["caption"] for frame in frames)


def test_animation_stops_before_the_capture_so_the_beginner_makes_it():
    frames = tutorial_frames(CAPTURE)
    assert not any(frame["captured"] for frame in frames)
    x, y = WHITE_STONE
    assert frames[-1]["board"][y][x] == "W"
    assert frames[-1]["caption"].startswith("Your turn")


def test_playing_the_last_liberty_captures_the_stone():
    result = click(*LAST_LIBERTY).json()
    x, y = WHITE_STONE
    assert result["correct"] is True
    assert result["captured"] == [list(WHITE_STONE)]
    assert result["board"][y][x] == "."
    assert "surrounded more of the board wins" in result["message"]


def test_a_diagonal_click_captures_nothing_and_shows_the_last_liberty():
    x, y = WHITE_STONE
    result = click(x - 1, y - 1).json()
    assert result["correct"] is False
    assert result["message"].startswith("Try again.")
    assert result["liberties"] == [list(LAST_LIBERTY)]
    assert "board" not in result


def test_clicking_a_stone_says_the_point_is_taken():
    result = click(*WHITE_STONE).json()
    assert result["correct"] is False
    assert "already has a stone" in result["message"]
    assert result["liberties"] == [list(LAST_LIBERTY)]


def test_a_point_off_the_small_board_is_refused():
    assert click(9, 0).status_code == 422


def test_tutorial_route_gives_the_title_goal_and_small_board():
    tutorial = client.get("/api/tutorials/capture").json()
    assert tutorial["title"] == "Liberties and capturing"
    assert tutorial["goal"].startswith("The goal of Go")
    assert len(tutorial["frames"]) == len(CAPTURE.steps)
    assert len(tutorial["frames"][0]["board"]) == 9


def test_tutorial_speaks_chinese():
    headers = {"X-GoMind-Language": "zh"}
    assert "气" in client.get("/api/tutorials/capture", headers=headers).json()["frames"][0]["caption"]
    assert click(*LAST_LIBERTY, headers=headers).json()["message"].startswith("吃掉了")
    assert click(*WHITE_STONE, headers=headers).json()["message"].startswith("这个点")


def test_unknown_tutorial_is_not_found():
    assert client.get("/api/tutorials/ko").status_code == 422


# ---------- Lesson 2: atari ----------

def test_atari_animation_leaves_your_stone_with_one_liberty():
    frames = tutorial_frames(ATARI)
    assert [len(frame["liberties"]) for frame in frames[:4]] == [4, 3, 2, 1]
    assert frames[3]["liberties"] == [list(ESCAPE)]
    assert "atari" in frames[3]["caption"]
    x, y = YOUR_STONE
    assert frames[-1]["board"][y][x] == "B"
    assert frames[-1]["caption"].startswith("Your turn")


def test_running_away_on_the_last_liberty_saves_the_stone():
    result = click(*ESCAPE, name="atari").json()
    assert result["correct"] is True
    assert result["message"].startswith("Saved!")
    assert len(result["liberties"]) == 3  # the green dots show the new liberties
    assert result["captured"] == []


def test_playing_somewhere_else_leaves_the_stone_in_atari():
    x, y = YOUR_STONE
    result = click(x + 1, y + 1, name="atari").json()  # diagonal: adds no liberty
    assert result["correct"] is False
    assert "captures it" in result["message"]
    assert result["liberties"] == [list(ESCAPE)]


def test_clicking_a_white_stone_in_atari_says_the_point_is_taken():
    result = click(5, 4, name="atari").json()  # F5
    assert result["correct"] is False
    assert "your stone's last liberty" in result["message"]


def test_atari_tutorial_speaks_chinese():
    headers = {"X-GoMind-Language": "zh"}
    tutorial = client.get("/api/tutorials/atari", headers=headers).json()
    assert tutorial["title"] == "打吃：救出你的棋子"
    assert click(*ESCAPE, name="atari", headers=headers).json()["message"].startswith("救出来了")


# ---------- Lesson 3: no suicide ----------

def test_suicide_animation_shows_the_forbidden_move_without_playing_it():
    frames = tutorial_frames(SUICIDE)
    assert frames[1]["tried"] == {"point": list(SUICIDE_POINT), "color": "B"}
    x, y = SUICIDE_POINT
    assert frames[-1]["board"][y][x] == "."
    assert frames[2]["liberties"] == [list(CAPTURING_POINT)]  # the corner stones' last liberty
    assert frames[-1]["caption"].startswith("Your turn")


def test_the_capturing_point_is_allowed_and_takes_the_corner_stones():
    result = click(*CAPTURING_POINT, name="suicide").json()
    assert result["correct"] is True
    assert len(result["captured"]) == 3
    assert "never suicide" in result["message"]


def test_the_suicide_point_is_refused_with_an_explanation():
    result = click(*SUICIDE_POINT, name="suicide").json()
    assert result["correct"] is False
    assert result["message"].startswith("Not allowed: that's suicide.")
    assert result["liberties"] == [list(CAPTURING_POINT)]


def test_an_ordinary_point_elsewhere_says_to_look_inside_whites_stones():
    result = click(4, 4, name="suicide").json()
    assert result["correct"] is False
    assert result["message"].startswith("Try again.")


def test_suicide_tutorial_speaks_chinese():
    headers = {"X-GoMind-Language": "zh"}
    assert client.get("/api/tutorials/suicide", headers=headers).json()["title"] == "禁止自杀"
    assert click(*SUICIDE_POINT, name="suicide", headers=headers).json()["message"].startswith("不行：这是自杀")


# ---------- On the page ----------

def test_beginner_list_offers_both_tutorials():
    script = client.get("/static/app.js").text
    assert 't("▶ Liberties and capturing (1 minute)")' in script
    assert 't("▶ Atari: save your stone (1 minute)")' in script
    assert 't("▶ No suicide (1 minute)")' in script
    page = client.get("/").text
    assert 'id="tutorial-screen"' in page
    assert 'id="tutorial-next-lesson"' in page
