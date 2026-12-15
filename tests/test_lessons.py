import pytest
from fastapi.testclient import TestClient

from gomind.lessons import LESSONS, LESSONS_LIST, check_lesson_answer, check_lesson_move, point_from_name
from gomind.main import app

client = TestClient(app)

# The move that completes each board task.
SOLUTIONS = {7: "D15", 8: "D15", 9: "D15", 10: "C17", 11: "C18", 12: "C18", 13: "C18", 15: "C19"}


def test_home_page_asks_if_player_is_new():
    response = client.get("/")
    assert response.status_code == 200
    assert "Are you new to Go?" in response.text
    assert "Rules of Go" in response.text


def test_course_covers_all_fifteen_rules():
    assert {lesson.rule for lesson in LESSONS_LIST} == set(range(1, 16))


@pytest.mark.parametrize("lesson", [lesson for lesson in LESSONS_LIST if lesson.task == "quiz"], ids=lambda l: l.title)
def test_quiz_accepts_only_the_right_answer(lesson):
    assert check_lesson_answer(lesson, lesson.answer)["correct"]
    wrong = next(choice for choice in range(len(lesson.options)) if choice != lesson.answer)
    assert not check_lesson_answer(lesson, wrong)["correct"]


@pytest.mark.parametrize("lesson_id, move", SOLUTIONS.items())
def test_board_task_is_solved_by_its_answer(lesson_id, move):
    lesson = LESSONS[lesson_id]
    assert check_lesson_move(lesson, *point_from_name(move, lesson.size))["correct"]


@pytest.mark.parametrize("lesson", [lesson for lesson in LESSONS_LIST if lesson.task == "click_points"], ids=lambda l: l.title)
def test_every_liberty_is_accepted(lesson):
    for point in lesson.points(lesson.targets):
        assert check_lesson_move(lesson, *point)["correct"]


def test_diagonal_point_is_not_a_liberty():
    lesson = LESSONS[4]
    assert not check_lesson_move(lesson, *point_from_name("L11", 19))["correct"]


def test_wrong_capture_move_gives_a_hint():
    result = check_lesson_move(LESSONS[7], *point_from_name("K10", 19))
    assert not result["correct"]
    assert "Try again" in result["message"]


def test_ko_lesson_blocks_immediate_retake():
    result = check_lesson_move(LESSONS[13], *point_from_name("C18", 19))
    assert result["correct"]
    assert "Not allowed" in result["message"]


def test_first_stone_gets_a_white_reply():
    result = check_lesson_move(LESSONS[2], 9, 9)
    assert result["correct"]
    assert result["board"][9][9] == "B"
    x, y = result["reply"]
    assert result["board"][y][x] == "W"


def test_scoring_lessons_use_a_nine_by_nine_board():
    lesson = client.get("/api/lessons/18").json()
    assert len(lesson["board"]) == 9


def test_quiz_api_checks_answers():
    assert client.post("/api/lessons/1/answer", json={"choice": 1}).json()["correct"]
    assert not client.post("/api/lessons/1/answer", json={"choice": 0}).json()["correct"]


def test_off_board_move_is_rejected():
    assert client.post("/api/lessons/18/move", json={"x": 9, "y": 0}).status_code == 422
    assert client.post("/api/lessons/7/move", json={"x": 19, "y": 0}).status_code == 422


def test_rules_page_lists_all_fifteen_rules():
    rules = client.get("/api/rules").json()
    assert [rule["number"] for rule in rules] == list(range(1, 16))
    # How to win is taught right after capturing and atari.
    assert [rule["title"] for rule in rules[6:11]] == ["Atari", "Territory", "Passing", "Chinese scoring", "Komi"]


def test_course_teaches_territory_before_ko_and_life_and_death():
    titles = [lesson["title"] for lesson in client.get("/api/lessons").json()]
    assert titles.index("Territory") < titles.index("The ko rule") < titles.index("Living groups")


def test_page_files_are_rechecked_so_updates_show_up():
    assert client.get("/").headers["cache-control"] == "no-cache"
    assert client.get("/static/style.css").headers["cache-control"] == "no-cache"


def test_every_rule_lesson_says_why_it_matters():
    for lesson in client.get("/api/lessons").json():
        assert client.get(f"/api/lessons/{lesson['id']}").json()["why"]
