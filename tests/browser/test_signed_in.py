"""Being signed in, in a real browser: progress kept in the account and brought to another computer.

Every test registers its own throwaway account on the test server's throwaway database.
Speed mode best scores stay in the browser, not the account (Lingxi's choice, 2026-11-11).
"""

import pytest
from page_checks import leftover_english, open_menu
from playwright.sync_api import expect
from account_steps import PASSWORD, log_in, log_out, register, submit_account_form
from tour_checks import SIGNED_IN_MENU_TOUR, walk_tour
from problem_play import add_to_mistake_list, choose_level, open_level_problem, open_mistake_list, solve

MISTAKE_TEXT = {"add": "＋ Add to mistake list", "in_list": "✓ In my mistake list", "added": "Added to your mistake list."}


@pytest.fixture
def level_ids(page, site):
    return [problem["id"] for problem in page.request.get(f"{site}/api/problems?level=9k").json()]


def open_problems(page):
    page.locator(".menu-card[data-menu-tab='problems']").click()
    expect(page.locator("#level-screen")).to_be_visible()


def solve_level_problem(page, index):
    solve(page, open_level_problem(page, index))
    expect(page.locator("#problem-feedback")).to_contain_text("Correct!")
    page.click("#back-to-list-button")


def expect_progress(page, problems, lessons):
    """The solved-problem count on the 死活题 page and the lesson count on the course list."""
    page.goto(page.url)
    open_problems(page)
    banner_title = page.locator("#problems-banner-title")
    if problems:
        expect(banner_title).to_have_text(f"You've solved {problems} of 675 problems")
    else:
        expect(banner_title).to_be_hidden()  # no "0 of 675" before the first problem (Lingxi's choice)
    page.goto(page.url)
    page.locator(".menu-card[data-menu-tab='rules']").click()
    summary = page.locator("#course-list-summary")
    expect(summary).to_contain_text(f"{lessons} of 19 lessons done" if lessons else "19 short lessons")
    page.goto(page.url)


def problem_tiles(page):
    return page.locator("#problem-list .picture-tile")


def test_registering_signs_in_and_asks_for_a_rank(page, fresh_page, username):
    open_menu(page)
    expect(page.locator("#account-button")).to_have_text("Log in / Register")
    register(page, username, rank="5k", rank_name="5 kyu")
    expect(page.locator("#account-button")).to_be_hidden()
    expect(page.locator("#profile-button-name")).to_have_text(username)
    expect(page.locator("#profile-button-rank")).to_have_text("5 kyu")
    page.locator("#level-screen .tab-menu").click()
    expect(page.locator("#daily-level")).to_have_text("5 kyu")  # today's problem is at the player's level
    page.locator(".menu-card[data-menu-tab='problems']").click()
    page.click("[data-practice-view='speed']")
    expect(page.locator("#speed-panel-level")).to_have_text("Level: 5 kyu")

    # On another computer only the account knows the rank, and today's problem is still at 5 kyu.
    open_menu(fresh_page)
    log_in(fresh_page, username)
    expect(fresh_page.locator("#daily-level")).to_have_text("5 kyu")


def test_progress_follows_the_account_to_another_browser(page, fresh_page, username, level_ids):
    open_menu(page)
    register(page, username)
    solve_level_problem(page, 0)
    add_to_mistake_list(page, [1], MISTAKE_TEXT)

    page.click("#level-screen .section-tabs .tab[data-tab='joseki']")
    page.click("[data-joseki-view='regular']")
    page.locator("#joseki-levels button").first.click()
    page.locator("#joseki-list button").first.click()
    joseki_title = page.locator("#joseki-title").inner_text()
    page.click("#joseki-mistake-toggle")
    expect(page.locator("#joseki-mistake-toggle")).to_have_text("✓ In my mistake list")

    page.goto(page.url)  # back to the menu the way a returning player arrives
    page.locator(".menu-card[data-menu-tab='rules']").click()
    page.locator("#course-list .lesson-row:not(.intro-row)").first.click()
    page.click("#lesson-mark [data-mark='finished']")
    expect(page.locator("#lesson-mark [data-mark='finished']")).to_have_attribute("aria-pressed", "true")
    # A Speed best score in this browser only (Lingxi's choice): it must not reach the other browser.
    page.evaluate("localStorage.setItem('gomind.speedBest', JSON.stringify({'9k': 7}))")

    other = fresh_page
    open_menu(other)
    log_in(other, username)
    open_problems(other)
    choose_level(other, "9k")
    expect(problem_tiles(other).first).to_have_class("picture-tile done")
    assert open_mistake_list(other) == [level_ids[1]]
    other.click("[data-practice-view='speed']")
    expect(other.locator("#speed-panel-best")).to_have_text("No best score yet at this level.")

    other.click("#level-screen .section-tabs .tab[data-tab='joseki']")
    other.click("[data-joseki-view='mistakes']")
    expect(other.locator("#joseki-list")).to_contain_text(joseki_title)

    other.locator("#joseki-home-screen .tab-menu").click()
    other.locator(".menu-card[data-menu-tab='rules']").click()
    expect(other.locator("#course-list-summary")).to_contain_text("1 of 19 lessons done")


def test_progress_from_before_signing_in_is_kept(page, fresh_page, username, level_ids):
    open_menu(page)
    open_problems(page)
    solve_level_problem(page, 0)
    add_to_mistake_list(page, [2, 1], MISTAKE_TEXT)  # newest first: problem 2, then problem 3
    register(page, username)

    other = fresh_page  # the account itself has them, not just this browser
    open_menu(other)
    log_in(other, username)
    open_problems(other)
    choose_level(other, "9k")
    expect(problem_tiles(other).first).to_have_class("picture-tile done")
    assert open_mistake_list(other) == [level_ids[1], level_ids[2]]


def test_logging_out_hides_the_accounts_progress_until_signing_in_again(page, username, level_ids):
    open_menu(page)
    register(page, username)
    add_to_mistake_list(page, [0], MISTAKE_TEXT)

    log_out(page)
    expect(page.locator("#account-button")).to_have_text("Log in / Register")
    page.reload()  # the server must have ended the session too, or a reload signs straight back in
    expect(page.locator("#menu-screen")).to_be_visible()
    expect(page.locator("#account-button")).to_be_visible()
    expect(page.locator("#profile-button")).to_be_hidden()
    open_problems(page)
    page.click("[data-practice-view='mistakes']")
    expect(page.locator("#problem-list")).to_contain_text("Your mistake list is empty")

    log_in(page, username)
    open_problems(page)
    assert open_mistake_list(page) == [level_ids[0]]


def test_wrong_password_stays_signed_out_and_saves_nothing(page, fresh_page, username):
    open_menu(page)
    register(page, username)
    log_out(page)

    submit_account_form(page, "login-form", username, password="not-the-password")
    expect(page.locator("#account-feedback")).to_have_text("Wrong username or password.")
    expect(page.locator("#account-button")).to_be_visible()
    expect(page.locator("#profile-button")).to_be_hidden()
    page.click("#account-screen .back-to-welcome")
    open_problems(page)
    add_to_mistake_list(page, [0], MISTAKE_TEXT)  # kept in this browser, since nobody is signed in

    other = fresh_page
    open_menu(other)
    log_in(other, username)
    open_problems(other)
    other.click("[data-practice-view='mistakes']")
    expect(other.locator("#problem-list")).to_contain_text("Your mistake list is empty")


def test_chinese_sign_in_pages_are_in_chinese(chinese_page, username):
    page = chinese_page

    def no_english(where):
        assert [text for text in leftover_english(page) if text != username] == [], where

    open_menu(page)
    expect(page.locator("#account-button")).to_have_text("登录 / 注册")
    submit_account_form(page, "login-form", username)  # no such account yet
    expect(page.locator("#account-feedback")).to_have_text("用户名或密码错误。")
    no_english("sign-in page with an error")

    page.fill("#register-form input[name='username']", username)
    page.fill("#register-form input[name='password']", PASSWORD)
    page.click("#register-form button[type='submit']")
    expect(page.locator("#account-feedback")).to_have_text(f"欢迎你，{username}！从现在起你的进度都会被保存。")
    expect(page.locator("#welcome-screen")).to_be_visible()
    no_english("are you new to Go?")
    page.click("#experienced-player-button")
    expect(page.locator("#rank-screen")).to_be_visible()
    no_english("choose your level")
    page.get_by_role("button", name="9级", exact=True).click()
    expect(page.locator("#level-screen")).to_be_visible()
    no_english("problems page, signed in")


def test_a_new_account_that_is_new_to_go_goes_to_the_beginner_course(page, fresh_page, username):
    """Lingxi's request (2026-11-11): most new players don't know their level, so ask first."""
    open_menu(page)  # this browser chose "I already play" before; a new account is asked again
    submit_account_form(page, "register-form", username)
    expect(page.locator("#welcome-screen")).to_be_visible()
    expect(page.locator("#rank-screen")).to_be_hidden()
    page.click("#new-player-button")
    expect(page.locator("#course-list-screen")).to_be_visible()
    expect(page.locator("#course-list-title")).to_have_text("Beginner course")
    expect(page.locator("#profile-button")).to_be_visible()  # still signed in

    # The account remembers the answer: on another computer it starts at the welcome page, not the menu.
    log_in_from_welcome = fresh_page
    submit_account_form(log_in_from_welcome, "login-form", username)
    expect(log_in_from_welcome.locator("#welcome-screen")).to_be_visible()
    expect(log_in_from_welcome.locator("#rank-screen")).to_be_hidden()


def test_a_second_account_in_the_same_browser_starts_empty(page, username):
    """Regression (2026-11-11): Lingxi's new account "234" started with 19 lessons it never did, copied from
    progress this browser had already given to an earlier account."""
    open_menu(page)
    page.evaluate("localStorage.setItem('gomind.lessonsDone', JSON.stringify([1, 2, 3]))")  # finished earlier
    page.reload()
    open_problems(page)
    solve_level_problem(page, 0)
    add_to_mistake_list(page, [1], MISTAKE_TEXT)
    register(page, username)  # the first account gets the browser's progress
    expect_progress(page, problems=1, lessons=3)
    log_out(page)

    expect_progress(page, problems=0, lessons=0)  # signed out, the browser has none left
    register(page, username + "_b")
    expect_progress(page, problems=0, lessons=0)
    open_problems(page)
    page.click("[data-practice-view='mistakes']")
    expect(page.locator("#problem-list")).to_contain_text("Your mistake list is empty")


def test_a_new_account_sees_each_page_tour_once_even_where_the_browser_has(page, fresh_page, username):
    """Lingxi's report (2026-11-11): a new account in a Safari that had seen the tours saw none of them."""
    open_menu(page)  # this browser has already seen every tour
    expect(page.locator("#tour")).not_to_be_visible()
    register(page, username, tours=True)
    tour = page.locator("#tour")
    expect(tour).to_be_visible()  # the 死活题 page, the new account's first visit
    page.click("#tour-skip")
    expect(tour).not_to_be_visible()

    page.locator("#level-screen .tab-menu").click()
    expect(tour).to_be_visible()  # the menu's own tour, also new to this account
    page.click("#tour-skip")
    page.locator(".menu-card[data-menu-tab='joseki']").click()
    expect(tour).to_be_visible()
    page.click("#tour-skip")
    page.locator("#joseki-home-screen .tab-menu").click()
    open_problems(page)  # a second visit: no tour
    expect(page.locator("#level-screen")).to_be_visible()
    page.wait_for_timeout(500)
    expect(tour).not_to_be_visible()

    # The account remembers: on another computer the tours it saw stay quiet, and the rest still show.
    other = fresh_page
    open_menu(other)
    log_in(other, username)
    other.evaluate("localStorage.removeItem('gomind.toursSeen')")  # only the account's memory is left
    open_problems(other)
    other.wait_for_timeout(500)
    expect(other.locator("#tour")).not_to_be_visible()
    other.locator("#level-screen .section-tabs .tab[data-tab='pros']").click()
    expect(other.locator("#tour")).to_be_visible()


def test_signed_in_menu_tour_talks_about_the_profile_not_logging_in(page, username):
    open_menu(page)
    register(page, username, tours=True)
    page.click("#tour-skip")  # the 死活题 page's own tour
    page.locator("#level-screen .tab-menu").click()
    expect(page.locator("#tour")).to_be_visible()
    walk_tour(page, SIGNED_IN_MENU_TOUR)  # "Log in to keep your progress…" is skipped
