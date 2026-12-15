"""Today's 死活题 on the menu (Lingxi's request, 2026-12-03).

Done looks like: the menu opens with today's problem at the player's level, solved right there with the same
right and wrong handling as the 死活题 page. A wrong move can be tried again until it is solved; once solved,
it says "Solved. Come back tomorrow for a new one", and More problems opens the rest.
"""

from board_clicks import click_point
from page_checks import open_menu
from playwright.sync_api import expect
from problem_play import wrong_first_move


def todays_problem(page, site):
    """The problem the server picks for this browser's date, and its answer."""
    day = page.evaluate("todayInThisBrowser()")
    problem = page.request.get(f"{site}/api/daily-problem?level=9k&day={day}").json()
    answer = page.request.get(f"{site}/api/problems/{problem['id']}/answer").json()
    return problem, answer


def play(page, x, y):
    """Two clicks on one point play a move, as on the 死活题 page."""
    with page.expect_response(lambda response: response.url.endswith("/moves")):
        click_point(page, "daily-board", x, y)
        click_point(page, "daily-board", x, y)


def test_a_visitor_solves_todays_problem_on_the_menu_after_a_wrong_try(page, site):
    open_menu(page)
    expect(page.locator("#daily-title")).to_have_text("Today's life-and-death problem")
    expect(page.locator("#daily-level")).to_have_text("9 kyu")  # signed out, everyone starts at 9 kyu
    problem, answer = todays_problem(page, site)
    expect(page.locator("#daily-goal")).to_have_text(problem["goal"])

    feedback = page.locator("#daily-feedback")
    play(page, *wrong_first_move(problem["id"]))
    expect(feedback).to_have_text("✗ Not quite. Try again as many times as you like.")
    expect(page.locator("#daily-why")).not_to_be_empty()
    page.click("#daily-retry")
    expect(page.locator("#daily-retry")).to_be_hidden()

    black_moves = answer["moves"][0::2]
    for number, move in enumerate(black_moves, start=1):
        play(page, move["x"], move["y"])
        if number < len(black_moves):
            expect(feedback).to_have_text("White answered. Your move.")
    expect(feedback).to_have_text("Solved. Come back tomorrow for a new one.")

    # Coming back the same day, it is still solved, and clicking the board does nothing.
    page.reload()
    expect(page.locator("#menu-screen")).to_be_visible()
    expect(feedback).to_have_text("Solved. Come back tomorrow for a new one.")
    click_point(page, "daily-board", 0, 0)
    expect(feedback).to_have_text("Solved. Come back tomorrow for a new one.")


def test_more_problems_opens_the_problems_at_the_players_level(page):
    open_menu(page)
    page.click("#daily-more")
    expect(page.locator("#level-screen")).to_be_visible()
