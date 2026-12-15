"""Stopping a Speed round partway, in 死活题 and Joseki: it ends at once (Lingxi's choice, 2026-11-11),
nothing keeps running, nothing is saved, and the next round starts fresh."""

import pytest
from board_clicks import click_point
from page_checks import leftover_english
from playwright.sync_api import expect
from problem_play import opens_a_problem, solve
from speed_play import start_joseki_speed_round, start_problem_speed_round

LEVEL, LEVEL_TEXT = "9k", "Level: 9 kyu"


class ProblemRound:
    """A 死活题 Speed round at 9 kyu."""

    panel, count, seconds, full_clock = "#speed-panel", "#speed-count", "#speed-seconds", "30 s"
    stop, round_screen, best = "#speed-stop-button", "#problem-screen", "#speed-panel-best"
    no_best, first = "No best score yet at this level.", "Problem 1 of 10"

    def __init__(self, page):
        self.page = page

    def start(self, level_text=LEVEL_TEXT):
        self.problem = start_problem_speed_round(self.page, LEVEL, level_text)

    def answer_right(self):
        solve(self.page, self.problem["id"])
        with self.page.expect_response(opens_a_problem) as next_problem:
            self.page.clock.run_for(2_000)
        self.problem = next_problem.value.json()

    def open_panel(self):
        blank_best_score(self)
        self.page.locator(".menu-card[data-menu-tab='problems']").click()
        self.page.click("[data-practice-view='speed']")
        expect(self.page.locator(self.panel)).to_be_visible()

    def start_again(self):
        self.page.click("#speed-start-button")

    def check_nothing_saved(self):
        self.page.click("[data-practice-view='mistakes']")
        expect(self.page.locator("#problem-list")).to_contain_text("Your mistake list is empty")
        self.page.click("[data-practice-view='speed']")


class JosekiRound:
    """A Joseki Speed round."""

    panel, count, seconds, full_clock = "#joseki-speed-panel", "#joseki-quiz-count", "#joseki-quiz-seconds", "15 s"
    stop, round_screen, best = "#joseki-quiz-stop", "#joseki-quiz-screen", "#joseki-speed-best"
    no_best, first = "No best score yet.", "Question 1 of 10"

    def __init__(self, page):
        self.page = page
        self.number = 0

    def start(self, level_text=None):
        self.questions = start_joseki_speed_round(self.page)
        self.number = 0

    def answer_right(self):
        click_point(self.page, "joseki-quiz-board", *self.questions[self.number]["answer"])
        self.page.clock.run_for(2_000)
        self.number += 1

    def open_panel(self):
        blank_best_score(self)
        self.page.locator(".menu-card[data-menu-tab='joseki']").click()
        self.page.click("[data-joseki-view='speed']")
        expect(self.page.locator(self.panel)).to_be_visible()

    def start_again(self):
        self.page.click("#joseki-speed-start")

    def check_nothing_saved(self):
        self.page.click("[data-joseki-view='mistakes']")
        expect(self.page.locator("#joseki-list-area")).to_contain_text("Your mistake list is empty")
        self.page.click("[data-joseki-view='speed']")


ROUNDS = [pytest.param(ProblemRound, id="死活题"), pytest.param(JosekiRound, id="joseki")]


def blank_best_score(game):
    """Clear the best-score line, so a check waits for the page to write it again instead of reading
    the line left over from before the round."""
    game.page.evaluate("(selector) => { document.querySelector(selector).textContent = ''; }", game.best)


def play_three_right(game):
    for number in range(1, 4):
        expect(game.page.locator(game.count)).to_contain_text(f"{number}")
        game.answer_right()
    expect(game.page.locator(game.count)).to_contain_text("4")


def check_round_is_over_and_starts_fresh(game):
    """After 60 more seconds nothing has happened; the best score is unchanged; a new round starts at 1."""
    page = game.page
    page.clock.run_for(60_000)  # no leftover timer may fire, open a question, or show a result
    expect(page.locator(game.round_screen)).to_be_hidden()
    expect(page.get_by_text("Time's up!")).to_have_count(0)
    expect(page.locator(game.best)).to_have_text(game.no_best)
    game.check_nothing_saved()
    game.start_again()
    expect(page.locator(game.count)).to_have_text(game.first)
    expect(page.locator(game.seconds)).to_have_text(game.full_clock)


@pytest.mark.parametrize("round_kind", ROUNDS)
def test_stop_ends_the_round_at_once_and_saves_nothing(clock_page, round_kind):
    game = round_kind(clock_page)
    game.start()
    play_three_right(game)
    blank_best_score(game)
    clock_page.click(game.stop)
    expect(clock_page.locator(game.panel)).to_be_visible()  # back on the Speed mode panel, no result screen
    expect(clock_page.locator(game.round_screen)).to_be_hidden()
    check_round_is_over_and_starts_fresh(game)


@pytest.mark.parametrize("round_kind", ROUNDS)
def test_leaving_partway_another_way_ends_the_round_the_same(clock_page, round_kind):
    game = round_kind(clock_page)
    game.start()
    play_three_right(game)
    clock_page.click("#account-button")  # the header's Log in / Register, in the middle of a round
    expect(clock_page.locator("#account-screen")).to_be_visible()
    clock_page.clock.run_for(60_000)
    expect(clock_page.locator("#account-screen")).to_be_visible()  # the old round did not pull the page back
    clock_page.click("#account-screen .back-to-welcome")
    expect(clock_page.locator("#menu-screen")).to_be_visible()
    game.open_panel()
    check_round_is_over_and_starts_fresh(game)


@pytest.mark.parametrize("round_kind", ROUNDS)
def test_chinese_stop_button_and_the_page_after_it_are_in_chinese(chinese_clock_page, round_kind):
    page = chinese_clock_page
    game = round_kind(page)
    game.start(level_text="级别：9级")
    expect(page.locator(game.stop)).to_have_text("■ 结束限时模式")
    game.answer_right()
    page.click(game.stop)
    expect(page.locator(game.panel)).to_be_visible()
    assert leftover_english(page) == []


@pytest.mark.parametrize("round_kind", ROUNDS)
def test_leaving_right_after_an_answer_does_not_pull_the_page_back(clock_page, round_kind):
    """Regression (2026-11-11): a Joseki round left through the header kept running, timed out its
    questions, and saved its score as the best. Leaving during the pause after an answer is checked here."""
    game = round_kind(clock_page)
    game.start()
    game.answer_right()
    if isinstance(game, ProblemRound):
        solve(clock_page, game.problem["id"])
    else:
        click_point(clock_page, "joseki-quiz-board", *game.questions[game.number]["answer"])
    clock_page.click("#account-button")  # before the next question opens
    clock_page.clock.run_for(60_000)
    expect(clock_page.locator("#account-screen")).to_be_visible()
    expect(clock_page.locator(game.round_screen)).to_be_hidden()
    clock_page.click("#account-screen .back-to-welcome")
    game.open_panel()
    expect(clock_page.locator(game.best)).to_have_text(game.no_best)
