"""Making GoMind look less AI-made (Lingxi's choices, 2026-12-03): a famous move from a real game on the welcome
page, the menu as a numbered contents page (目录), and no zero counts before the player has started."""

from page_checks import open_menu
from playwright.sync_api import expect


def test_welcome_page_shows_a_famous_move_that_opens_its_game(page):
    figure = page.locator("#famous-moment")
    expect(figure).to_be_visible()
    title = page.locator("#famous-title").inner_text()
    assert title in ("AlphaGo's move 37", "Lee Sedol's move 78")
    expect(page.locator("#famous-story")).to_contain_text("2016")
    expect(page.locator("#welcome-board .thumbnail-mark")).to_have_count(1)  # the move is ringed
    page.click("#famous-open")
    expect(page.locator("#review-screen")).to_be_visible()
    move = title.split()[-1]
    expect(page.locator("#review-slider")).to_have_value(move)  # opened right at the famous move


def test_menu_is_a_numbered_contents_page(page, chinese_page):
    open_menu(page)
    expect(page.locator(".menu-title")).to_have_text("Contents")
    # The browser reports the counting rule, not the number it draws: 1, 2, 3 in English, 一, 二, 三 in Chinese.
    numbering = "card => getComputedStyle(card, '::before').content"
    assert page.locator(".menu-card").evaluate_all(f"cards => cards.map({numbering})") == ["counter(contents)"] * 6
    open_menu(chinese_page)
    expect(chinese_page.locator(".menu-title")).to_have_text("目录")
    assert chinese_page.locator(".menu-card").first.evaluate(numbering) == "counter(contents, cjk-ideographic)"


def test_a_new_visitor_sees_sizes_not_zeros(page):
    open_menu(page)
    page.locator(".menu-card[data-menu-tab='joseki']").click()
    levels = page.locator("#joseki-levels")
    expect(levels).to_contain_text("9 joseki")
    expect(levels).not_to_contain_text("0 /")
    expect(levels.locator(".level-card-bar").first).to_be_hidden()
    page.goto(page.url)
    page.locator(".menu-card[data-menu-tab='problems']").click()
    expect(page.locator("#problems-ring")).to_be_hidden()
    expect(page.locator("#problems-banner-note")).to_contain_text("Next: 9 kyu · problem 1")
