"""Play a friend in a real browser: two separate visitors, each signed in to its own account,
make and join a game with an invite code and play it against each other.

The server's rules for these games (codes, turns, clocks running out) are tested in tests/test_matches.py;
these tests check what the two friends see. The clocks keep real time on the server, so the clock test
only watches them for a few real seconds (Lingxi's choice, 2026-11-14). Two passes are counted by the
test server's stand-in AI, which always says Black wins by 3.5 points.
"""

import re

import pytest
from account_steps import register
from board_clicks import click_point
from conftest import open_page
from page_checks import leftover_english
from playwright.sync_api import expect

BLACK_MOVES = [(2, 2), (6, 6)]
WHITE_MOVES = [(6, 2), (2, 6)]
NAMES = iter(range(1, 10_000))  # numbers that make each test's usernames different


@pytest.fixture
def visitors(chrome, site):
    """Opens as many separate browsers as a test needs, like friends on their own computers."""
    pages = []

    def open_visitor(language="en"):
        page = open_page(chrome, site, language=language)
        pages.append(page)
        return page

    yield open_visitor
    for page in pages:
        assert page.errors == [], f"JavaScript errors: {page.errors}"
        page.context.close()


def signed_in_friend(visitors, name, language="en"):
    """A new visitor who registers, then opens Play a friend. Registering is done in English; a Chinese
    visitor then switches the site to 中文, the way a person would."""
    page = visitors()
    page.click("#experienced-player-button")
    register(page, name)
    if language == "zh":
        page.click("#language-zh")
        expect(page.locator("html")).to_have_attribute("lang", "zh-CN")
    open_play_a_friend(page)
    return page


def open_play_a_friend(page):
    # Wait for the page to show something first: right after switching language it is still reloading.
    page.locator("#menu-screen:visible, .tab-menu:visible").first.wait_for()
    if not page.locator("#menu-screen").is_visible():
        page.locator(".tab-menu").filter(visible=True).first.click()
    page.click(".menu-card[data-menu-tab='friends']")
    expect(page.locator("#friends-home-screen")).to_be_visible()


def create_game(page, time_control="No time limit"):
    """Play a friend → 9×9 → a time control → Create. Returns the invite code shown."""
    page.locator("#match-size-options .setup-card").filter(has_text="9×9").click()
    page.locator("#match-time-options .setup-card").filter(has_text=time_control).click()
    page.click("#create-match-button")
    expect(page.locator("#match-screen")).to_be_visible()
    expect(page.locator("#match-invite")).to_be_visible()
    code = page.locator("#match-code").inner_text()
    assert re.fullmatch(r"[A-Z2-9]{6}", code), code
    return code


def join_game(page, code):
    page.fill("#join-code", code)
    page.click("#join-form button[type='submit']")
    expect(page.locator("#match-screen")).to_be_visible()


def start_game(visitors, time_control="No time limit", language="en"):
    """Friend A creates a 9×9 game and friend B joins it. Returns (A's page, B's page, A's name, B's name)."""
    host_name, guest_name = f"host_{next(NAMES)}", f"guest_{next(NAMES)}"
    host = signed_in_friend(visitors, host_name, language)
    guest = signed_in_friend(visitors, guest_name, language)
    join_game(guest, create_game(host, time_control) if language == "en" else create_game_in_chinese(host))
    expect(host.locator("#match-invite")).to_be_hidden(timeout=3_000)  # A's page asks every second, then shows "joined"
    return host, guest, host_name, guest_name


def create_game_in_chinese(page):
    page.locator("#match-size-options .setup-card").filter(has_text="9×9").click()
    page.locator("#match-time-options .setup-card").filter(has_text="不限时").click()
    page.click("#create-match-button")
    expect(page.locator("#match-invite")).to_be_visible()
    return page.locator("#match-code").inner_text()



def stones(page, color):
    return page.locator(f"#match-board svg circle[fill='url(#stone-{color})']")


def play(page, x, y):
    """Once the page says it is your turn, click a point twice: the first click only shows where the stone would go."""
    expect(page.locator("#match-move-counter")).to_contain_text("Your turn", timeout=3_000)
    click_point(page, "match-board", x, y)
    expect(page.locator("#match-feedback")).to_contain_text("again")
    click_point(page, "match-board", x, y)


def click_twice(page, button):
    page.click(button)
    page.click(button)


def open_game_records(page):
    page.click("#profile-button")
    page.click("#game-records-button")
    rows = page.locator(".game-row")
    expect(rows.first).to_be_visible()
    return rows


# ---------- 1. Signed out ----------

def test_signed_out_play_a_friend_asks_you_to_log_in(page):
    page.click("#experienced-player-button")
    page.click(".menu-card[data-menu-tab='friends']")
    expect(page.locator("#friends-login")).to_be_visible()
    expect(page.locator("#friends-area")).to_be_hidden()
    page.click("#friends-login-button")
    expect(page.locator("#account-screen")).to_be_visible()


# ---------- 2. Creating and joining ----------

def test_a_friend_joins_with_the_code_typed_loosely_and_both_pages_show_both_players(visitors):
    host_name, guest_name = f"host_{next(NAMES)}", f"guest_{next(NAMES)}"
    host = signed_in_friend(visitors, host_name)
    code = create_game(host)
    expect(host.locator("#match-move-counter")).to_contain_text("Waiting for your friend to join")
    expect(host.locator("#match-white-name")).to_have_text("Waiting…")
    click_point(host, "match-board", 4, 4)  # before anyone has joined (Lingxi's request, 2026-11-14)
    expect(host.locator("#match-feedback")).to_have_text("Your friend hasn't joined yet. You can play once they join.")
    expect(stones(host, "black")).to_have_count(0)
    expect(host.locator("#match-invite")).to_be_visible()

    guest = signed_in_friend(visitors, guest_name)
    join_game(guest, f"{code[:3].lower()} {code[3:].lower()}")  # lowercase, with a space, as typed from a message
    expect(guest.locator("#match-title")).to_contain_text("You are White")
    expect(host.locator("#match-feedback")).to_have_text(f"{guest_name} joined. You play first.")
    expect(host.locator("#match-invite")).to_be_hidden()
    for page, me in ((host, "black"), (guest, "white")):
        expect(page.locator("#match-black-name")).to_contain_text(host_name)
        expect(page.locator("#match-white-name")).to_contain_text(guest_name)
        expect(page.locator(f"#match-{me}-name")).to_contain_text("(you)")


def test_a_wrong_code_and_a_full_game_are_refused_with_a_reason(visitors):
    host, guest, _, _ = start_game(visitors)
    latecomer = signed_in_friend(visitors, f"late_{next(NAMES)}")
    latecomer.fill("#join-code", "ZZZZZZ")
    latecomer.click("#join-form button[type='submit']")
    expect(latecomer.locator("#join-feedback")).to_have_text("No game has that invite code. Check the code and try again.")
    latecomer.fill("#join-code", host.locator("#match-code").inner_text())
    latecomer.click("#join-form button[type='submit']")
    expect(latecomer.locator("#join-feedback")).to_have_text("Someone else has already joined that game.")
    latecomer.fill("#join-code", "")
    latecomer.click("#join-form button[type='submit']")
    expect(latecomer.locator("#join-feedback")).to_have_text("Type the invite code your friend sent you.")


# ---------- 3. Playing ----------

def test_each_move_appears_on_the_other_friends_board(visitors):
    host, guest, _, _ = start_game(visitors)
    click_point(guest, "match-board", 4, 4)  # White tries to move first
    expect(guest.locator("#match-feedback")).to_have_text("It is your opponent's turn.")
    expect(guest.locator("#match-pass-button")).to_be_disabled()

    for number, (black, white) in enumerate(zip(BLACK_MOVES, WHITE_MOVES), start=1):
        click_point(host, "match-board", *black)
        expect(host.locator("#match-feedback")).to_have_text(re.compile(r"Click .* again to play there"))
        expect(stones(host, "black")).to_have_count(number - 1)  # one click only shows where it would go
        click_point(host, "match-board", *black)
        expect(stones(guest, "black")).to_have_count(number, timeout=3_000)  # the friend's page asks every second
        expect(guest.locator("#match-feedback")).to_have_text("Your move.")
        play(guest, *white)
        expect(stones(host, "white")).to_have_count(number, timeout=3_000)
        expect(host.locator("#match-move-counter")).to_contain_text(f"Move {number * 2} · Your turn (Black)")
    click_point(host, "match-board", *WHITE_MOVES[0])
    expect(host.locator("#match-feedback")).to_have_text("That point already has a stone on it.")


def test_only_the_clock_of_the_player_to_move_runs(visitors):
    host, guest, _, _ = start_game(visitors, time_control="Regular")
    black_clock, white_clock = host.locator("#match-black-clock"), host.locator("#match-white-clock")
    expect(black_clock).to_be_visible()
    white_before = white_clock.inner_text()
    black_before = black_clock.inner_text()
    expect(black_clock).not_to_have_text(black_before, timeout=3_000)  # Black's turn: Black's clock counts down
    assert white_clock.inner_text() == white_before

    play(host, *BLACK_MOVES[0])
    expect(guest.locator("#match-feedback")).to_have_text("Your move.", timeout=3_000)
    black_after = black_clock.inner_text()
    guest_white = guest.locator("#match-white-clock")
    white_now = guest_white.inner_text()
    expect(guest_white).not_to_have_text(white_now, timeout=3_000)  # now White's clock runs
    host.wait_for_timeout(1_500)
    assert black_clock.inner_text() == black_after  # and Black's has stopped


# ---------- 4. Ending ----------

def test_resigning_ends_the_game_for_both_and_it_is_in_both_records(visitors):
    host, guest, host_name, guest_name = start_game(visitors)
    play(host, *BLACK_MOVES[0])
    expect(guest.locator("#match-feedback")).to_have_text("Your move.", timeout=3_000)
    guest.click("#match-resign-button")
    expect(guest.locator("#match-resign-button")).to_have_text("Click again to resign")
    guest.click("#match-resign-button")
    expect(guest.locator("#match-feedback")).to_contain_text("Black wins by resignation. You lost this one.")
    expect(host.locator("#match-feedback")).to_contain_text("Black wins by resignation. You win!", timeout=3_000)
    for page in (host, guest):
        expect(page.locator("#match-move-counter")).to_contain_text("Game over")
        expect(page.locator("#match-pass-button")).to_be_disabled()
        expect(page.locator("#match-review-button")).to_be_visible()

    host.click("#match-review-button")
    expect(host.locator("#review-screen")).to_be_visible()
    for page, opponent, color in ((host, guest_name, "Black"), (guest, host_name, "White")):
        rows = open_game_records(page)
        expect(rows.first).to_contain_text(f"vs {opponent} (you were {color})")
        expect(rows.first).to_contain_text("9×9 · 1 moves · Black wins by resignation.")


def test_two_passes_in_a_row_count_the_game_for_both(visitors):
    host, guest, _, _ = start_game(visitors)
    play(host, *BLACK_MOVES[0])
    expect(guest.locator("#match-feedback")).to_have_text("Your move.", timeout=3_000)
    click_twice(guest, "#match-pass-button")
    expect(guest.locator("#match-feedback")).to_have_text("You passed. Waiting for your opponent…")
    expect(host.locator("#match-feedback")).to_have_text(
        "Your opponent passed. If you pass too, the game is counted.", timeout=3_000)
    host.click("#match-pass-button")
    expect(host.locator("#match-pass-button")).to_have_text("Click again to pass")
    host.click("#match-pass-button")
    expect(host.locator("#match-feedback")).to_contain_text("Black wins by 3.5 points. You win!")
    expect(guest.locator("#match-feedback")).to_contain_text("Black wins by 3.5 points. You lost this one.", timeout=3_000)


# ---------- 5. Leaving and coming back ----------

def test_a_game_left_for_the_menu_is_listed_and_opens_where_it_was(visitors):
    host, guest, _, guest_name = start_game(visitors)
    play(host, *BLACK_MOVES[0])
    expect(stones(host, "black")).to_have_count(1)
    host.click("#match-back-button")
    open_play_a_friend(host)  # by way of the menu
    card = host.locator("#friends-open-list .friend-game-card")
    expect(card).to_have_count(1)
    expect(card).to_contain_text(f"vs {guest_name}")
    expect(card).to_contain_text("9×9 · Move 1")
    expect(card).to_contain_text("Their turn")

    play(guest, *WHITE_MOVES[0])  # the friend moves while A is away
    open_play_a_friend(host)
    expect(card).to_contain_text("Your turn")
    card.get_by_role("button", name="Open").click()
    expect(host.locator("#match-screen")).to_be_visible()
    expect(stones(host, "black")).to_have_count(1)
    expect(stones(host, "white")).to_have_count(1)
    play(host, *BLACK_MOVES[1])  # and play on from there
    expect(stones(guest, "black")).to_have_count(2, timeout=3_000)


def test_an_unused_invitation_is_listed_and_can_be_cancelled(visitors):
    host = signed_in_friend(visitors, f"host_{next(NAMES)}")
    code = create_game(host)
    host.click("#match-back-button")
    card = host.locator("#friends-open-list .friend-game-card")
    expect(card).to_contain_text("Waiting for a friend to join")
    expect(card).to_contain_text(code)
    card.get_by_role("button", name="Open").click()
    host.click("#cancel-match-button")
    expect(host.locator("#friends-home-screen")).to_be_visible()
    expect(host.locator("#friends-open")).to_be_hidden()

    friend = signed_in_friend(visitors, f"guest_{next(NAMES)}")
    friend.fill("#join-code", code)
    friend.click("#join-form button[type='submit']")
    expect(friend.locator("#join-feedback")).to_have_text("Someone else has already joined that game.")


# ---------- 6. Chinese, and no helper ----------

def test_a_chinese_game_has_no_english_and_no_helper(visitors):
    host, guest, host_name, guest_name = start_game(visitors, language="zh")
    for page in (host, guest):
        expect(page.locator("#match-white-name")).not_to_have_text("等待中…", timeout=3_000)
    click_point(host, "match-board", *BLACK_MOVES[0])
    click_point(host, "match-board", *BLACK_MOVES[0])
    expect(stones(guest, "black")).to_have_count(1, timeout=3_000)
    click_twice(guest, "#match-resign-button")
    expect(host.locator("#match-move-counter")).to_contain_text("对局结束", timeout=3_000)
    for page in (host, guest):
        expect(page.locator("#helper-button")).to_be_hidden()
        assert set(leftover_english(page)) <= {host_name, guest_name}  # the players' usernames are names
        page.click("#match-back-button")
        expect(page.locator("#friends-home-screen")).to_be_visible()
        expect(page.locator("#helper-button")).to_be_hidden()
        assert set(leftover_english(page)) <= {host_name, guest_name}
