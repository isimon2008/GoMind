"""死活题 Speed mode in a real browser: ten problems, 30 seconds and one try each.

The round is played at 6 kyu because every 6 kyu problem needs a second move after White answers,
and every one has a book answer to a wrong move, so no test waits for KataGo.
"""

import re

from page_checks import leftover_english
from playwright.sync_api import expect
from problem_play import choose_level, opens_a_problem, play_move, solve, wrong_first_move
from speed_play import start_problem_speed_round

ROUND_LEVEL = "6k"
OTHER_LEVEL = "9k"
ENGLISH_TEXT = {
    "level": {"6k": "Level: 6 kyu", "9k": "Level: 9 kyu"},
    "count": "Problem {number} of 10", "correct": "Correct!", "wrong": "✗ Not this time.", "time_up": "Time's up!",
    "score": "8 of 10 solved in time",
    "detail": "6 kyu · about 1 second per solved problem · New best!",
    "best": "Your best: 8 / 10", "no_best": "No best score yet at this level.",
}
CHINESE_TEXT = {
    "level": {"6k": "级别：6级", "9k": "级别：9级"},
    "count": "第 {number} / 10 题", "correct": "正确！", "wrong": "✗ 这次没做对。", "time_up": "时间到！",
    "score": "限时内做对 8 / 10 题",
    "detail": "6级 · 做对的题平均约 1 秒 · 新纪录！",
    "best": "你的最好成绩：8 / 10", "no_best": "这个级别还没有最好成绩。",
}


def open_speed_panel(page, level, text):
    page.click("[data-practice-view='speed']")
    expect(page.locator("#speed-panel-level")).to_have_text(text["level"][level])


def start_speed_round(page, text):
    """Menu → Life-and-death problems → 6 kyu → Speed mode → Start. Returns problem 1 as the server sent it."""
    return start_problem_speed_round(page, ROUND_LEVEL, text["level"][ROUND_LEVEL])


def play_speed_round(page, text, check_each_screen=lambda where: None):
    """Get problem 2 wrong, let problem 3 time out, and solve the other eight. Returns how many moves were played."""
    problem = start_speed_round(page, text)
    feedback = page.locator("#problem-feedback")
    count = page.locator("#speed-count")
    second_moves = 0

    for number in range(1, 11):
        expect(count).to_have_text(text["count"].format(number=number))
        if number == 2:
            play_move(page, *wrong_first_move(problem["id"]))
            expect(feedback).to_have_text(text["wrong"])
        elif number == 3:
            page.clock.run_for(29_000)
            expect(page.locator("#problem-result")).to_be_hidden()
            page.clock.run_for(1_500)
            expect(feedback).to_have_text(text["time_up"])
        else:
            second_moves += solve(page, problem["id"]) - 1
            expect(feedback).to_contain_text(text["correct"])
        check_each_screen(f"problem {number}")
        if number < 10:
            with page.expect_response(opens_a_problem) as next_problem:
                page.clock.run_for(2_000)  # the pause before the next problem
            problem = next_problem.value.json()
        else:
            page.clock.run_for(2_000)

    expect(page.locator("#speed-result-screen")).to_be_visible()
    expect(page.locator("#speed-score")).to_have_text(text["score"])
    expect(page.locator("#speed-detail")).to_have_text(text["detail"])
    tiles = page.locator("#speed-result-list .picture-tile-caption > span:first-child")
    expect(tiles).to_have_text([f"{number}" if number not in (2, 3) else f"{number} ✗" for number in range(1, 11)])
    check_each_screen("result")
    return second_moves


def test_speed_round_scores_solved_wrong_and_timed_out_problems(clock_page):
    second_moves = play_speed_round(clock_page, ENGLISH_TEXT)
    assert second_moves >= 8, "every solved 6 kyu problem should need a move after White answers"


def test_speed_best_score_is_kept_for_its_own_level_only(clock_page):
    page = clock_page
    play_speed_round(page, ENGLISH_TEXT)
    page.click("#speed-result-back")
    open_speed_panel(page, ROUND_LEVEL, ENGLISH_TEXT)
    expect(page.locator("#speed-panel-best")).to_have_text(ENGLISH_TEXT["best"])
    # Lingxi's choice (2026-11-11): only the ＋ button adds to the mistake list, not a wrong move or a time-out.
    page.click("[data-practice-view='mistakes']")
    expect(page.locator("#problem-list")).to_contain_text("Your mistake list is empty")

    choose_level(page, OTHER_LEVEL)
    open_speed_panel(page, OTHER_LEVEL, ENGLISH_TEXT)
    expect(page.locator("#speed-panel-best")).to_have_text(ENGLISH_TEXT["no_best"])


def test_reloading_mid_speed_round_drops_it_cleanly(clock_page):
    """Lingxi's choice (2026-11-11), the same as for Joseki: a reload ends the round and saves nothing."""
    page = clock_page
    problem = start_speed_round(page, ENGLISH_TEXT)
    for number in range(1, 4):  # three solved, then reload on problem 4
        expect(page.locator("#speed-count")).to_have_text(f"Problem {number} of 10")
        solve(page, problem["id"])
        with page.expect_response(opens_a_problem) as next_problem:
            page.clock.run_for(2_000)
        problem = next_problem.value.json()
    expect(page.locator("#speed-count")).to_have_text("Problem 4 of 10")

    page.reload()
    expect(page.locator("#menu-screen")).to_be_visible()
    expect(page.locator("#problem-screen")).to_be_hidden()
    expect(page.locator("body")).not_to_have_class(re.compile("speed-mode"))
    page.clock.run_for(60_000)  # no leftover timer from the old round may fire
    page.click(".menu-card[data-menu-tab='problems']")
    choose_level(page, ROUND_LEVEL)
    open_speed_panel(page, ROUND_LEVEL, ENGLISH_TEXT)
    expect(page.locator("#speed-panel-best")).to_have_text(ENGLISH_TEXT["no_best"])
    page.click("#speed-start-button")
    expect(page.locator("#speed-count")).to_have_text("Problem 1 of 10")


def test_chinese_speed_round_is_in_chinese(chinese_clock_page):
    page = chinese_clock_page

    def no_english(where):
        assert leftover_english(page) == [], where

    play_speed_round(page, CHINESE_TEXT, check_each_screen=no_english)
