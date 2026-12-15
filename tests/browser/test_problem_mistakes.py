"""The 死活题 mistake list in a real browser: problems a player keeps to practise again.

Problems go on the list only when the player clicks ＋ Add to mistake list (Lingxi's choice, 2026-11-11).
The tests use 9 kyu, where problems 1 to 30 are Capture and 31 to 50 are Escape atari.
"""

import pytest
from page_checks import leftover_english, open_menu
from playwright.sync_api import expect
from problem_play import (
    add_to_mistake_list,
    open_level_problem,
    open_mistake_list,
    opens_a_problem,
    play_move,
    solve,
    wrong_first_move,
)

from gomind.problems import PROBLEMS_BY_ID

LEVEL = "9k"
FIRST_ESCAPE = 30  # the first Escape atari problem in the 9 kyu list, counting from 0
ENGLISH_TEXT = {
    "empty": "Your mistake list is empty. Open any problem and click ＋ Add to mistake list to keep it here.",
    "add": "＋ Add to mistake list", "in_list": "✓ In my mistake list",
    "added": "Added to your mistake list.", "taken_off": "Taken off your mistake list.",
    "capture": "Capture", "escape": "Escape atari", "all": "All (3)",
    "most_missed": "Most missed: Capture (2). Practise those first!",
    "none_solved": "3 problems", "one_solved": "1 of 3 solved",
}
CHINESE_TEXT = {
    "empty": "错题本还是空的。打开任意一道题，点“＋ 加入错题本”就能把它存到这里。",
    "add": "＋ 加入错题本", "in_list": "✓ 已在错题本",
    "added": "已加入错题本。", "taken_off": "已从错题本移除。",
    "capture": "吃子", "escape": "逃子", "all": "全部（3）",
    "most_missed": "错得最多：吃子（2 题）。先练这类吧！",
    "none_solved": "3 道题", "one_solved": "已做对 1 / 3",
}


@pytest.fixture
def level_ids(page, site):
    """The 9 kyu problem ids in the order the list shows them."""
    return [problem["id"] for problem in page.request.get(f"{site}/api/problems?level={LEVEL}").json()]


def open_problems_page(page):
    open_menu(page)
    page.click(".menu-card[data-menu-tab='problems']")


def tile_types(page):
    return page.locator("#problem-list .picture-tile-detail")


def test_new_visitor_has_an_empty_mistake_list(page):
    open_problems_page(page)
    page.click("[data-practice-view='mistakes']")
    expect(page.locator("#problem-list")).to_have_text(ENGLISH_TEXT["empty"])
    expect(page.locator("#problem-list .picture-tile")).to_have_count(0)
    expect(page.locator("#mistake-types")).to_be_hidden()


def test_add_button_puts_a_problem_on_the_list_and_takes_it_off(page, level_ids):
    open_problems_page(page)
    add_to_mistake_list(page, [0], ENGLISH_TEXT)
    assert open_mistake_list(page) == [level_ids[0]]
    expect(page.locator("#problem-list .picture-tile")).to_have_count(1)

    with page.expect_response(opens_a_problem):
        page.locator("#problem-list .picture-tile").first.click()
    toggle = page.locator("#mistake-list-toggle")
    expect(toggle).to_have_text(ENGLISH_TEXT["in_list"])
    toggle.click()
    expect(toggle).to_have_text(ENGLISH_TEXT["add"])
    expect(page.locator("#toast")).to_have_text(ENGLISH_TEXT["taken_off"])
    page.click("#back-to-list-button")
    expect(page.locator("#problem-list")).to_have_text(ENGLISH_TEXT["empty"])


def test_mistake_list_keeps_its_problems_newest_first_after_reload(page, level_ids):
    open_problems_page(page)
    add_to_mistake_list(page, [0, FIRST_ESCAPE, 1], ENGLISH_TEXT)
    page.reload()
    expect(page.locator("#menu-screen")).to_be_visible()
    page.click(".menu-card[data-menu-tab='problems']")
    assert open_mistake_list(page) == [level_ids[1], level_ids[FIRST_ESCAPE], level_ids[0]]
    expect(tile_types(page)).to_have_text([ENGLISH_TEXT["capture"], ENGLISH_TEXT["escape"], ENGLISH_TEXT["capture"]])


def test_mistake_list_groups_problems_by_type(page):
    open_problems_page(page)
    add_to_mistake_list(page, [0, FIRST_ESCAPE, 1], ENGLISH_TEXT)
    open_mistake_list(page)
    expect(page.locator("#mistake-types-summary")).to_have_text(ENGLISH_TEXT["most_missed"])
    chips = page.locator("#mistake-type-chips button")
    expect(chips).to_have_text(["All (3)", "Capture (2)", "Escape atari (1)"])

    chips.filter(has_text="Escape atari").click()
    expect(tile_types(page)).to_have_text([ENGLISH_TEXT["escape"]])
    chips.filter(has_text="All").click()
    expect(tile_types(page)).to_have_count(3)


def test_solving_from_the_mistake_list_marks_it_solved_and_keeps_it_listed(page, level_ids):
    open_problems_page(page)
    add_to_mistake_list(page, [0, FIRST_ESCAPE, 1], ENGLISH_TEXT)
    open_mistake_list(page)
    expect(page.locator("#problem-list-summary")).to_have_text(ENGLISH_TEXT["none_solved"])

    tiles = page.locator("#problem-list .picture-tile")
    with page.expect_response(opens_a_problem) as problem:
        tiles.first.click()
    solve(page, problem.value.json()["id"])
    expect(page.locator("#problem-feedback")).to_contain_text("Correct!")
    expect(page.locator("#mistake-list-toggle")).to_have_text(ENGLISH_TEXT["in_list"])
    page.click("#back-to-list-button")

    expect(page.locator("#problem-list-summary")).to_have_text(ENGLISH_TEXT["one_solved"])
    expect(tiles).to_have_count(3)
    expect(tiles.first).to_have_class("picture-tile done")
    expect(tiles.nth(1)).to_have_class("picture-tile")


def test_a_wrong_move_does_not_add_the_problem_by_itself(page, level_ids):
    """Lingxi's choice (2026-11-11): only the ＋ button adds a problem."""
    index = next(i for i, problem_id in enumerate(level_ids)
                 if any(key != "pass" for key in PROBLEMS_BY_ID[problem_id].tree["refutations"]))
    open_problems_page(page)
    problem_id = open_level_problem(page, index)
    assert play_move(page, *wrong_first_move(problem_id))["status"] == "failed"
    expect(page.locator("#problem-feedback")).to_contain_text("✗")
    expect(page.locator("#mistake-list-toggle")).to_have_text(ENGLISH_TEXT["add"])
    page.click("#back-to-list-button")
    page.click("[data-practice-view='mistakes']")
    expect(page.locator("#problem-list")).to_have_text(ENGLISH_TEXT["empty"])


def test_chinese_mistake_list_is_in_chinese(chinese_page):
    page = chinese_page

    def no_english(where):
        assert leftover_english(page) == [], where

    open_problems_page(page)
    page.click("[data-practice-view='mistakes']")
    expect(page.locator("#problem-list")).to_have_text(CHINESE_TEXT["empty"])
    no_english("empty list")

    add_to_mistake_list(page, [0, FIRST_ESCAPE, 1], CHINESE_TEXT)
    open_mistake_list(page)
    expect(page.locator("#mistake-types-summary")).to_have_text(CHINESE_TEXT["most_missed"])
    expect(page.locator("#mistake-type-chips button")).to_have_text([CHINESE_TEXT["all"], "吃子 (2)", "逃子 (1)"])
    expect(page.locator("#problem-list-summary")).to_have_text(CHINESE_TEXT["none_solved"])
    no_english("list with three problems")

    with page.expect_response(opens_a_problem):
        page.locator("#problem-list .picture-tile").first.click()
    toggle = page.locator("#mistake-list-toggle")
    expect(toggle).to_have_text(CHINESE_TEXT["in_list"])
    no_english("a problem from the list")
    toggle.click()
    expect(page.locator("#toast")).to_have_text(CHINESE_TEXT["taken_off"])
    no_english("after taking it off")
