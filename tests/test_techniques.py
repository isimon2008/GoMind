import pytest
from fastapi.testclient import TestClient

from gomind.lessons import COURSES, LESSONS, check_lesson_answer, check_lesson_move, lesson_problem_id, point_from_name
from gomind.main import app
from gomind.problems import PROBLEMS_BY_ID, check_problem_moves
from gomind.solver import main_line
from gomind.techniques import TECHNIQUE_PROBLEMS, life_status, shape_name

client = TestClient(app)
TECHNIQUE_LESSONS = COURSES["techniques"]
# The move that completes each single-move step.
ANSWERS = {102: "A19", 103: "B19", 107: "C19"}


@pytest.mark.parametrize("lesson", [l for l in TECHNIQUE_LESSONS if l.task == "problem"], ids=lambda l: l.title)
def test_problem_steps_are_solved_by_their_main_line(lesson):
    problem = PROBLEMS_BY_ID[lesson_problem_id(lesson)]
    black_moves = [tuple(move) for move in main_line(problem.tree)[0::2]]
    assert check_problem_moves(problem, black_moves)["status"] == "solved"


@pytest.mark.parametrize("lesson_id, move", ANSWERS.items())
def test_single_move_steps_accept_their_answer(lesson_id, move):
    lesson = LESSONS[lesson_id]
    assert check_lesson_move(lesson, *point_from_name(move, 19))["correct"]


@pytest.mark.parametrize("lesson", [l for l in TECHNIQUE_LESSONS if l.task == "click_points"], ids=lambda l: l.title)
def test_click_steps_accept_every_target(lesson):
    for point in lesson.points(lesson.targets):
        result = check_lesson_move(lesson, *point)
        assert result["correct"] and result["message"] == lesson.click_message


@pytest.mark.parametrize("lesson", [l for l in TECHNIQUE_LESSONS if l.task == "quiz"], ids=lambda l: l.title)
def test_quiz_steps(lesson):
    assert check_lesson_answer(lesson, lesson.answer)["correct"]


def test_straight_three_status_changes_with_the_vital_point():
    problem = TECHNIQUE_PROBLEMS["straight_three_live"]
    grid = [list(row) for row in problem.rows]
    assert life_status(problem.problem_id, grid)["status"] == "unsettled"
    grid[0][2] = "B"
    assert life_status(problem.problem_id, grid)["status"] == "alive"
    grid[0][2] = "W"
    assert life_status(problem.problem_id, grid)["status"] == "dead"


def test_eye_shape_names():
    assert shape_name({(1, 0), (2, 0), (3, 0)}) == "straight three"
    assert shape_name({(0, 0), (1, 0), (0, 1)}) == "bent three"
    assert shape_name({(0, 0), (1, 0), (0, 1), (1, 1)}) == "square four"
    assert shape_name({(1, 0), (2, 0), (3, 0), (2, 1)}) == "pyramid four"
    assert shape_name({(1, 0), (2, 0), (3, 0), (1, 1), (2, 1)}) == "bulky five"
    assert shape_name({(1, 0), (3, 0)}) == "{count} separate areas"


def test_course_lists_and_status_line_in_the_api():
    assert len(client.get("/api/lessons", params={"course": "techniques"}).json()) == len(TECHNIQUE_LESSONS)
    assert client.get("/api/lessons", params={"course": "nope"}).status_code == 404
    lesson = client.get("/api/lessons/104").json()
    assert lesson["problem_id"] and lesson["life"]["status"] == "unsettled"
    assert "straight three" in lesson["life"]["space_text"]
    result = client.post(f"/api/problems/{lesson['problem_id']}/moves", json={"moves": [{"x": 2, "y": 0}]}).json()
    assert result["status"] == "solved" and result["life"]["status"] == "alive"
    assert result["life"]["space_text"] == "Eye space: 2 separate eyes."


def test_status_line_in_chinese():
    lesson = client.get("/api/lessons/104", headers={"X-GoMind-Language": "zh"}).json()
    assert "直三" in lesson["life"]["space_text"]


def test_technique_positions_are_not_listed_in_levels():
    listed = {p["id"] for level in ("9k", "8k") for p in client.get("/api/problems", params={"level": level}).json()}
    assert not listed & {problem.problem_id for problem in TECHNIQUE_PROBLEMS.values()}
