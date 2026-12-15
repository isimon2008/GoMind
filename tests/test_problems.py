from collections import Counter

import pytest
from fastapi.testclient import TestClient

from gomind.main import app
from gomind.problems import CATEGORIES, LEVELS, PROBLEMS, PROBLEMS_BY_ID, check_problem_moves, point_from_name
from gomind.solver import main_line
from scripts.generate_problems import canonical_shape

client = TestClient(app)
ids = [f"problem{problem.problem_id}" for problem in PROBLEMS]


@pytest.mark.parametrize("problem", PROBLEMS, ids=ids)
def test_main_line_is_accepted(problem):
    black_moves = [tuple(move) for move in main_line(problem.tree)[0::2]]
    assert check_problem_moves(problem, black_moves)["status"] == "solved"


@pytest.mark.parametrize("problem", PROBLEMS, ids=ids)
def test_only_one_correct_first_move_in_generated_problems(problem):
    if problem.category not in ("race", "qjzm", "xxqj"):
        assert len(problem.tree["moves"]) == 1


@pytest.mark.parametrize("problem", PROBLEMS, ids=ids)
def test_a_wrong_first_move_fails(problem):
    board = problem.starting_board()
    correct = set(problem.tree["moves"])
    wrong = next(
        (x, y) for y in range(19) for x in range(19)
        if f"{x},{y}" not in correct and all(board.get(*p) == "." for p in [(x, y), *board.neighbors(x, y)])
    )
    assert check_problem_moves(problem, [wrong])["status"] == "failed"


def test_kyu_levels_have_fifty_problems_and_dan_levels_twenty_five():
    counts = Counter(problem.level for problem in PROBLEMS)
    for level in LEVELS:
        assert counts[level] == (50 if level.endswith("k") else 25)


def test_problem_ids_are_unique():
    ids = [problem.problem_id for problem in PROBLEMS]
    assert len(ids) == len(set(ids))


def test_harder_levels_use_the_classical_collections():
    for problem in PROBLEMS:
        if problem.level in ("3k", "2k", "1k"):
            assert problem.category in ("qjzm", "xxqj")
        if problem.level.endswith("d"):
            assert problem.category == "xxqj"


def test_every_category_has_problems():
    counts = Counter(problem.category for problem in PROBLEMS)
    assert set(counts) == set(CATEGORIES)


def test_no_two_problems_are_the_same_shape():
    shapes = [canonical_shape(problem.starting_board()) for problem in PROBLEMS]
    assert len(shapes) == len(set(shapes))


def test_point_names_use_go_coordinates():
    assert point_from_name("A19") == (0, 0)
    assert point_from_name("T1") == (18, 18)
    assert point_from_name("J10") == (8, 9)


def test_occupied_point_is_illegal():
    problem = PROBLEMS[0]
    board = problem.starting_board()
    stone = next((x, y) for y in range(19) for x in range(19) if board.get(x, y) != ".")
    assert check_problem_moves(problem, [stone])["status"] == "illegal"


def test_levels_api_lists_all_eighteen_levels():
    levels = client.get("/api/levels").json()
    assert [entry["level"] for entry in levels] == LEVELS


def test_levels_api_gives_each_levels_problem_ids_for_counting_solved_ones():
    levels = client.get("/api/levels").json()
    assert all(len(entry["problem_ids"]) == entry["problem_count"] for entry in levels)
    assert {problem_id for entry in levels for problem_id in entry["problem_ids"]} == {problem.problem_id for problem in PROBLEMS}


def test_problem_list_preview_shows_every_stone_of_the_problem():
    for listed in client.get("/api/problems", params={"level": "4d"}).json():
        problem = PROBLEMS_BY_ID[listed["id"]]
        preview = listed["preview"]
        view = preview["view"]
        stones = {(x, y): point for y, row in enumerate(problem.rows) for x, point in enumerate(row) if point != "."}
        assert {(x, y) for x, y in preview["black"]} == {point for point, color in stones.items() if color == "B"}
        assert {(x, y) for x, y in preview["white"]} == {point for point, color in stones.items() if color == "W"}
        assert view["x1"] - view["x0"] == view["y1"] - view["y0"]  # a square picture


def test_library_lists_problems_by_category():
    categories = client.get("/api/categories").json()
    snapback = next(category for category in categories if category["name"] == "Snapback")
    problems = client.get("/api/problems", params={"category": snapback["id"]}).json()
    assert len(problems) == snapback["problem_count"] > 0
    assert all(problem["category"] == "Snapback" for problem in problems)


def test_problem_includes_a_rule_introduction():
    problem = client.get(f"/api/problems/{PROBLEMS[0].problem_id}").json()
    assert "liberties" in problem["introduction"]


def test_answer_api_numbers_the_moves():
    problem = next(problem for problem in PROBLEMS if len(main_line(problem.tree)) >= 3)
    answer = client.get(f"/api/problems/{problem.problem_id}/answer").json()
    assert [move["number"] for move in answer["moves"]][:3] == [1, 2, 3]
    assert [move["color"] for move in answer["moves"]][:3] == ["B", "W", "B"]


def test_unknown_level_and_category_are_rejected():
    assert client.get("/api/problems", params={"level": "10d"}).status_code == 404
    assert client.get("/api/problems", params={"category": "nope"}).status_code == 404


def test_unknown_problem_is_rejected():
    assert client.get(f"/api/problems/{max(PROBLEMS_BY_ID) + 1}").status_code == 404


def test_categories_api_gives_a_sample_picture_and_marks_the_classical_books():
    categories = {category["id"]: category for category in client.get("/api/categories").json()}
    assert categories["xxqj"]["classical"] and not categories["ladder"]["classical"]
    ladder = categories["ladder"]
    assert len(ladder["problem_ids"]) == ladder["problem_count"]
    assert PROBLEMS_BY_ID[ladder["problem_ids"][0]].category == "ladder"
    assert ladder["preview"]["black"]  # the sample problem has stones to draw


def test_todays_problem_is_the_same_all_day_and_changes_the_next_day():
    """Lingxi's request (2026-12-03): one 死活题 a day on the menu, the same for everyone at a level."""
    today = client.get("/api/daily-problem", params={"level": "5k", "day": "2026-12-03"}).json()
    again = client.get("/api/daily-problem", params={"level": "5k", "day": "2026-12-03"}).json()
    assert today["id"] == again["id"]
    assert today["level"] == "5k"
    assert today["board"] and today["goal"]  # everything needed to solve it on the menu
    week = {client.get("/api/daily-problem", params={"level": "5k", "day": f"2026-12-{day:02}"}).json()["id"]
            for day in range(1, 8)}
    assert len(week) > 1  # not the same problem every day


def test_todays_problem_starts_at_9_kyu_without_a_level_and_rejects_a_bad_date():
    assert client.get("/api/daily-problem", params={"day": "2026-12-03"}).json()["level"] == "9k"
    assert client.get("/api/daily-problem", params={"level": "30k", "day": "2026-12-03"}).json()["level"] == "9k"
    assert client.get("/api/daily-problem", params={"day": "tomorrow"}).status_code == 422
    assert client.get("/api/daily-problem").status_code == 422
