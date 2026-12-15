"""Games against the AI in a real browser, signed in and out.

The test server's AI is a quick stand-in (GOMIND_STAND_IN_AI=1) that answers at once, so these tests
check the page, the saving and the records, not KataGo. One game at the end uses the real KataGo and
is skipped on a computer without it (Lingxi's choice, 2026-11-11).
"""

import re

from account_steps import log_in, register
from board_clicks import click_point
from page_checks import leftover_english, open_menu
from playwright.sync_api import expect

FIRST_MOVES = [(2, 2), (6, 2), (2, 6)]  # Black's points on the 9×9 board; the stand-in answers in the far corner


def open_play_the_ai(page):
    page.locator("#menu-screen .tab-menu, .menu-card[data-menu-tab='ai']").filter(visible=True).first.click()
    expect(page.locator("#game-setup-screen")).to_be_visible()


def start_nine_by_nine_game(page, size_name="9×9", untimed="No time limit"):
    """Play the AI → 9×9, no time limit → Start. (Small boards always use the same AI level.)"""
    open_play_the_ai(page)
    page.locator("#board-size-options .setup-card").filter(has_text=size_name).click()
    page.locator("#time-control-options .setup-card").filter(has_text=untimed).click()
    page.click("#start-game-button")
    expect(page.locator("#game-screen")).to_be_visible()
    expect(page.locator("#move-counter")).to_contain_text(re.compile(r"\b0\b"))


def play(page, x, y, moves_after, wait_ms=5_000):
    """Click a point twice to play it, then wait for White's answer (the real KataGo needs longer)."""
    click_point(page, "game-board", x, y)
    click_point(page, "game-board", x, y)
    expect(page.locator("#move-counter")).to_contain_text(re.compile(rf"\b{moves_after}\b"), timeout=wait_ms)


def stones(page, color):
    return page.locator(f"#game-board svg circle[fill='url(#stone-{color})']")


def open_game_records(page):
    page.click("#profile-button")
    page.click("#game-records-button")
    rows = page.locator(".game-row")
    expect(rows.first).to_be_visible()
    return rows


def signed_in(page, username):
    open_menu(page)
    register(page, username)
    page.locator("#level-screen .tab-menu").click()
    expect(page.locator("#menu-screen")).to_be_visible()


def test_starting_a_game_puts_it_in_game_records(page, username):
    signed_in(page, username)
    start_nine_by_nine_game(page)
    play(page, *FIRST_MOVES[0], moves_after=2)
    rows = open_game_records(page)
    expect(rows).to_have_count(1)
    expect(rows.first).to_contain_text("9×9")
    expect(rows.first).to_contain_text("2 moves")
    expect(rows.first).to_contain_text("Not finished")
    expect(rows.first.get_by_role("button", name="Continue")).to_be_visible()


def test_each_move_places_a_stone_and_the_ai_answers(page, username):
    signed_in(page, username)
    start_nine_by_nine_game(page)
    for number, point in enumerate(FIRST_MOVES, start=1):
        play(page, *point, moves_after=number * 2)
        expect(stones(page, "black")).to_have_count(number)
        expect(stones(page, "white")).to_have_count(number)  # the AI answered every move
    expect(page.locator("#game-feedback")).to_have_text("Your move.")


def test_a_game_is_saved_as_you_go_and_continues_after_reload_and_elsewhere(page, fresh_page, username):
    signed_in(page, username)
    start_nine_by_nine_game(page)
    play(page, *FIRST_MOVES[0], moves_after=2)
    play(page, *FIRST_MOVES[1], moves_after=4)

    page.reload()
    open_play_the_ai(page)
    expect(page.locator("#unfinished-game-text")).to_contain_text("9×9 · 4 moves")
    page.click("#continue-game-button")
    expect(page.locator("#move-counter")).to_contain_text(re.compile(r"\b4\b"))
    expect(stones(page, "black")).to_have_count(2)
    play(page, *FIRST_MOVES[2], moves_after=6)  # and play on from there

    other = fresh_page  # another computer, the same account
    open_menu(other)
    log_in(other, username)
    open_play_the_ai(other)
    expect(other.locator("#unfinished-game-text")).to_contain_text("9×9 · 6 moves")
    other.click("#continue-game-button")
    expect(stones(other, "black")).to_have_count(3)
    expect(stones(other, "white")).to_have_count(3)


def test_resigning_ends_the_game_and_records_show_it_with_a_replay(page, username):
    signed_in(page, username)
    start_nine_by_nine_game(page)
    play(page, *FIRST_MOVES[0], moves_after=2)
    page.click("#resign-button")
    expect(page.locator("#resign-button")).to_have_text("Click again to resign")
    page.click("#resign-button")
    expect(page.locator("#game-feedback")).to_contain_text("You resigned.")
    expect(page.locator("#pass-button")).to_be_disabled()

    rows = open_game_records(page)
    expect(rows.first).to_contain_text("You resigned.")
    expect(rows.first.get_by_role("button", name="Continue")).to_have_count(0)
    rows.first.get_by_role("button", name="Review").click()
    expect(page.locator("#review-screen")).to_be_visible()


def test_passing_when_the_ai_passes_too_ends_and_counts_the_game(page, username):
    signed_in(page, username)
    start_nine_by_nine_game(page)
    play(page, *FIRST_MOVES[0], moves_after=2)
    page.click("#pass-button")
    expect(page.locator("#pass-button")).to_have_text("Click again to pass")
    page.click("#pass-button")
    expect(page.locator("#game-feedback")).to_have_text("Both players passed. Black (you) wins by 3.5 points.")
    rows = open_game_records(page)
    expect(rows.first).to_contain_text("Both players passed.")


def test_signed_out_games_stay_out_of_any_account(page, site):
    open_menu(page)
    start_nine_by_nine_game(page)
    play(page, *FIRST_MOVES[0], moves_after=2)
    expect(page.locator("#profile-button")).to_be_hidden()  # Game records lives in the profile, signed in only
    expect(page.locator("#account-button")).to_be_visible()
    assert page.request.get(f"{site}/api/games").status == 401  # nothing reached an account
    # The browser still keeps the unfinished game, so it can be continued on this computer.
    page.reload()
    open_play_the_ai(page)
    expect(page.locator("#unfinished-game-text")).to_contain_text("2 moves")


def test_chinese_game_screen_is_in_chinese(chinese_page, username):
    page = chinese_page
    open_menu(page)
    start_nine_by_nine_game(page, untimed="不限时")
    play(page, *FIRST_MOVES[0], moves_after=2)
    assert leftover_english(page) == [], "during the game"
    page.click("#resign-button")
    page.click("#resign-button")
    expect(page.locator("#game-feedback")).not_to_be_empty()
    assert leftover_english(page) == [], "after resigning"


def test_one_short_game_against_the_real_katago(katago_page):
    """Skipped where KataGo is not installed. KataGo can take several seconds per move."""
    page = katago_page
    open_menu(page)
    start_nine_by_nine_game(page)
    play(page, 4, 4, moves_after=2, wait_ms=60_000)
    expect(stones(page, "white")).to_have_count(1)
    expect(page.locator("#game-feedback")).to_have_text("Your move.")


def start_button_is_clear(page):
    open_menu(page)
    open_play_the_ai(page)
    return page.evaluate("""() => {
        const button = document.getElementById("start-game-button");
        button.scrollIntoView({ block: "nearest" });
        const box = button.getBoundingClientRect();
        return button.contains(document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2));
    }""")


def test_start_game_is_not_covered_by_ask_a_question_on_a_laptop(page):
    """Regression (2026-11-11): at 1280 px the floating "Ask a question" button sat right on top of ▶ Start game."""
    assert start_button_is_clear(page)


def test_start_game_is_not_covered_by_ask_a_question_on_a_phone(phone_page):
    assert start_button_is_clear(phone_page)
