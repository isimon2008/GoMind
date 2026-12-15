"""Doing 死活题 the way a person does: choosing a level, then clicking moves on the problem board."""

import re
from urllib.parse import parse_qs, urlparse

from board_clicks import click_point
from playwright.sync_api import expect

from gomind.problems import PROBLEMS_BY_ID, move_key


def opens_a_problem(response):
    return response.request.method == "GET" and re.search(r"/api/problems/\d+$", response.url)


def choose_level(page, level):
    """Pick a level the way a person does, from whatever the problems page shows right now.

    It may show the "By level" card, the level cards, a "Change level" button, or (for a signed-in player
    with a rank) that rank's problems already. Each click redraws the page, so look again after each one.
    """
    page.click("[data-practice-view='regular']")
    card = page.locator(f"#level-buttons .level-card[data-level='{level}']")
    problem_list = page.locator("#problem-list-area")
    openers = [page.locator("#change-choice-button"), page.locator("#mode-card-level")]
    for _ in range(100):
        page.wait_for_timeout(100)  # let the last click's redraw finish
        if problem_list.is_visible() and "selected" in (card.get_attribute("class") or ""):
            return
        if card.is_visible():
            card.click()
        else:
            for opener in openers:
                if opener.is_visible():
                    opener.click()
                    break
    raise AssertionError(f"Could not open the {level} problems")


def play_move(page, x, y):
    """Click a point, then click it again to play there, and wait for the server's answer."""
    click_point(page, "problem-board", x, y)
    with page.expect_response(lambda response: response.url.endswith("/moves")) as answer:
        click_point(page, "problem-board", x, y)
    return answer.value.json()


def solve(page, problem_id):
    """Play Black's moves of the main line; White answers between them."""
    answer = page.request.get(page.url.split("#")[0].rstrip("/") + f"/api/problems/{problem_id}/answer").json()
    black_moves = answer["moves"][0::2]
    for number, move in enumerate(black_moves, start=1):
        result = play_move(page, move["x"], move["y"])
        assert result["status"] == ("solved" if number == len(black_moves) else "continue"), result
    return len(black_moves)


def wrong_first_move(problem_id):
    """A first move that is not one of the right answers: one the book refutes, or else an empty point next to a
    stone (some problems, like the daily problem on 2026-12-08, list no refutations, and any other move fails)."""
    problem = PROBLEMS_BY_ID[problem_id]
    tree = problem.tree
    refuted = [key for key in tree["refutations"] if key not in ("pass", *tree["moves"])]
    if not refuted:
        rows, size = problem.rows, len(problem.rows)
        refuted = [f"{x},{y}" for y in range(size) for x in range(size)
                   if rows[y][x] == "." and f"{x},{y}" not in tree["moves"]
                   and any(0 <= x + dx < size and 0 <= y + dy < size and rows[y + dy][x + dx] != "."
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    x, y = (int(part) for part in refuted[0].split(","))
    assert move_key((x, y)) not in tree["moves"]
    return x, y


def open_mistake_list(page):
    """Click Mistake list and return the problem ids the page asked the server for, newest first."""
    with page.expect_response(lambda response: "/api/problems?ids=" in response.url) as listed:
        page.click("[data-practice-view='mistakes']")
    return [int(problem_id) for problem_id in parse_qs(urlparse(listed.value.url).query)["ids"][0].split(",")]


def open_level_problem(page, index, level="9k"):
    """Open the problem at this place in a level's list (counting from 0)."""
    choose_level(page, level)
    with page.expect_response(opens_a_problem) as problem:
        page.locator("#problem-list .picture-tile").nth(index).click()
    return problem.value.json()["id"]


def add_to_mistake_list(page, indexes, text):
    """Open each of these 9 kyu problems and click ＋ Add to mistake list."""
    toggle = page.locator("#mistake-list-toggle")
    for index in indexes:
        open_level_problem(page, index)
        expect(toggle).to_have_text(text["add"])
        toggle.click()
        expect(toggle).to_have_text(text["in_list"])
        expect(page.locator("#toast")).to_have_text(text["added"])
        page.click("#back-to-list-button")
