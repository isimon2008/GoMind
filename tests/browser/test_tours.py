"""The menu and beginner course tours, step by step: each arrow lights up the part its words describe."""

from page_checks import leftover_english, open_menu, tours_seen_except
from playwright.sync_api import expect
from tour_checks import COURSE_TOUR, MENU_TOUR, walk_tour


def start_menu_tour(page):
    tours_seen_except(page, "menu")
    open_menu(page)
    expect(page.locator("#tour")).to_be_visible()


def start_course_tour(page, what_is_go="▶ What is Go? (animation)"):
    tours_seen_except(page, "course")
    page.click("#new-player-button")
    page.get_by_role("button", name=what_is_go).click()
    expect(page.locator("#intro-screen")).to_be_visible()
    page.click("#intro-home")
    expect(page.locator("#tour")).to_be_visible()


def test_every_menu_tour_step_lights_up_its_part_and_finish_closes_it(page):
    start_menu_tour(page)
    expect(page.locator("#tour-next")).to_have_text("Next ▶")
    walk_tour(page, MENU_TOUR)
    # After Finish the page works as usual: a card opens its page.
    page.locator(".menu-card[data-menu-tab='joseki']").click()
    expect(page.locator("#joseki-home-screen")).to_be_visible()


def test_every_course_tour_step_lights_up_its_part_and_finish_closes_it(page):
    start_course_tour(page)
    walk_tour(page, COURSE_TOUR)
    page.locator("#course-list .lesson-row:not(.intro-row)").first.click()
    expect(page.locator("#lesson-screen")).to_be_visible()


def test_menu_tour_fits_a_phone(phone_page):
    start_menu_tour(phone_page)
    walk_tour(phone_page, MENU_TOUR)


def test_course_tour_fits_a_phone(phone_page):
    start_course_tour(phone_page)
    walk_tour(phone_page, COURSE_TOUR)


def test_chinese_course_tour_is_in_chinese(chinese_page):
    page = chinese_page
    start_course_tour(page, what_is_go="▶ 什么是围棋？（动画）")
    expect(page.locator("#tour-text")).to_have_text("这是入门课程：19 节短课，一次学一条围棋规则。")

    def no_english(where):
        assert leftover_english(page) == [], where

    walk_tour(page, [(None, selector) for _, selector in COURSE_TOUR], check_each_step=no_english)
