"""Stone sounds (Lingxi's request, 2026-12-03): a click when a stone lands, for both sides, and a rattle
when a move captures. Built in the browser. A switch in ⚙ Settings turns them off.

The tests can't listen, so they swap the sound player for a recorder that writes down each sound asked for.
"""

from board_clicks import click_point
from page_checks import open_menu
from playwright.sync_api import expect
from problem_play import open_level_problem, play_move, wrong_first_move

from gomind.problems import PROBLEMS
from gomind.solver import main_line

# Ends with "true": Playwright would call a script whose value is a function.
RECORD_SOUNDS = "window.heard = []; window.stoneSound = (kind) => window.heard.push(kind); true"
LEVEL_IDS = [problem.problem_id for problem in PROBLEMS if problem.level == "9k"]
# A 9 kyu problem solved in one move that captures, where a wrong move gets an answer from White.
ONE_MOVE_CAPTURE = next(
    problem for problem in PROBLEMS
    if problem.level == "9k" and problem.category == "capture" and len(main_line(problem.tree)) == 1
    and any(key not in ("pass", *problem.tree["moves"]) for key in problem.tree["refutations"])
)


def heard(page):
    page.wait_for_timeout(700)  # the second stone and the rattle come a moment later
    return page.evaluate("window.heard")


def open_capture_problem(page):
    open_menu(page)
    page.locator(".menu-card[data-menu-tab='problems']").click()
    problem_id = open_level_problem(page, LEVEL_IDS.index(ONE_MOVE_CAPTURE.problem_id))
    assert problem_id == ONE_MOVE_CAPTURE.problem_id
    page.evaluate(RECORD_SOUNDS)
    return problem_id


def test_a_move_and_whites_answer_click_and_a_capture_rattles(page):
    problem_id = open_capture_problem(page)
    click_point(page, "problem-board", *wrong_first_move(problem_id))
    assert heard(page) == []  # the first click only shows where the stone would go
    play_move(page, *wrong_first_move(problem_id))
    assert heard(page) == ["place", "place"]  # Black's stone, then White's answer

    page.evaluate("window.heard = []")
    page.click("#retry-button")
    assert heard(page) == []  # stones taken back make no sound
    x, y = main_line(ONE_MOVE_CAPTURE.tree)[0]
    play_move(page, x, y)
    expect(page.locator("#problem-feedback")).to_contain_text("Correct!")
    assert heard(page) == ["place", "capture"]


def test_opening_another_problem_is_silent(page):
    open_capture_problem(page)
    page.click("#next-problem-arrow")
    expect(page.locator("#problem-position")).to_contain_text(f"{LEVEL_IDS.index(ONE_MOVE_CAPTURE.problem_id) + 2} of")
    assert heard(page) == []


def test_the_settings_switch_turns_stone_sounds_off_and_remembers_it(page):
    open_menu(page)
    switch = page.locator("#stone-sounds-on")
    page.click("#settings-button")
    expect(switch).to_be_checked()  # on until the player turns it off
    switch.uncheck()
    page.reload()
    page.click("#settings-button")
    expect(switch).not_to_be_checked()
    assert page.evaluate("stoneSoundsOn()") is False
