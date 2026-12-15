"""Starting a Speed round the way a person does, for 死活题 and for Joseki."""

from page_checks import open_menu
from playwright.sync_api import expect
from problem_play import choose_level, opens_a_problem


def start_problem_speed_round(page, level, level_text):
    """Menu → Life-and-death problems → that level → Speed mode → Start. Returns problem 1 as the server sent it."""
    open_menu(page)
    page.click(".menu-card[data-menu-tab='problems']")
    choose_level(page, level)
    page.click("[data-practice-view='speed']")
    expect(page.locator("#speed-panel-level")).to_have_text(level_text)
    with page.expect_response(opens_a_problem) as problem:
        page.click("#speed-start-button")
    return problem.value.json()


def start_joseki_speed_round(page):
    """Open Joseki → Speed mode → Start, and return the round's questions as the server sent them."""
    open_menu(page)
    page.click(".menu-card[data-menu-tab='joseki']")
    page.click("[data-joseki-view='speed']")
    with page.expect_response("**/api/joseki-quiz") as response:
        page.click("#joseki-speed-start")
    return response.value.json()["questions"]
