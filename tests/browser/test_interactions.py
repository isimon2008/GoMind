"""Click through GoMind in a real browser and check what a person would see."""

import re

from board_clicks import click_point
from speed_play import start_joseki_speed_round
from page_checks import leftover_english, open_menu, tours_seen_except, visible_chinese
from playwright.sync_api import expect

ENGLISH_TEXT = {
    "lesson": "▶ Liberties and capturing (1 minute)", "captured": "Captured!", "seal": "Correct",
    "question": "Question {number} of 10", "right": "Right!", "wrong": "Not this move", "time_up": "Time's up!",
    "score": "8 of 10 correct", "new_best": "New best!",
}
CHINESE_TEXT = {
    "lesson": "▶ 气和吃子（1 分钟）", "captured": "吃掉了", "seal": "正解",
    "question": "第 {number} 题，共 10 题", "right": "对！", "wrong": "不是这一手", "time_up": "时间到！",
    "score": "答对 8 / 10", "new_best": "新纪录！",
}
FEATURE_SCREENS = {
    "problems": "#level-screen",
    "joseki": "#joseki-home-screen",
    "ai": "#game-setup-screen",
    "friends": "#friends-home-screen",
    "pros": "#pro-games-screen",
}


def solve_lesson_one(page, text):
    page.click("#new-player-button")
    page.get_by_role("button", name=text["lesson"]).click()
    watching = page.locator("#tutorial-watching")
    for _ in range(10):  # step through the animation to "Your turn"
        if watching.is_hidden():
            break
        page.click("#tutorial-next")
    expect(watching).to_be_hidden()

    white_stones = page.locator("#tutorial-board svg circle[fill='url(#stone-white)']")
    black_stones = page.locator("#tutorial-board svg circle[fill='url(#stone-black)']")
    expect(white_stones).to_have_count(1)
    black_before = black_stones.count()
    click_point(page, "tutorial-board", 3, 4)  # D5, the white stone's last liberty

    expect(page.locator("#tutorial-feedback")).to_contain_text(text["captured"])
    expect(page.locator("#tutorial-seal")).to_contain_text(text["seal"])
    expect(page.locator("#tutorial-next-lesson")).to_be_visible()
    expect(white_stones).to_have_count(0)  # the captured stone is off the board
    expect(black_stones).to_have_count(black_before + 1)


def test_lesson_one_capture_removes_the_stone_and_says_correct(page):
    solve_lesson_one(page, ENGLISH_TEXT)


def test_lesson_one_wrong_click_says_try_again(page):
    page.click("#new-player-button")
    page.get_by_role("button", name="▶ Liberties and capturing (1 minute)").click()
    while page.locator("#tutorial-watching").is_visible():
        page.click("#tutorial-next")
    click_point(page, "tutorial-board", 3, 3)  # D6, diagonal to the white stone
    expect(page.locator("#tutorial-feedback")).to_contain_text("Try again")
    expect(page.locator("#tutorial-next-lesson")).to_be_hidden()


def play_joseki_speed_round(page, text, check_each_screen=lambda where: None):
    """Answer question 2 wrong, let question 3 time out, and answer the other eight right."""
    questions = start_joseki_speed_round(page)
    note = page.locator("#joseki-quiz-note")
    count = page.locator("#joseki-quiz-count")

    for number, question in enumerate(questions, start=1):
        expect(count).to_have_text(text["question"].format(number=number))
        if number == 2:  # a wrong answer: an empty point that is neither the move nor an alternative
            view = question["view"]
            allowed = [question["answer"], *question["alternatives"]]
            wrong = next(
                [x, y]
                for y in range(view["y0"], view["y1"] + 1)
                for x in range(view["x0"], view["x1"] + 1)
                if question["board"][y][x] == "." and [x, y] not in allowed
            )
            click_point(page, "joseki-quiz-board", *wrong)
            expect(note).to_contain_text(text["wrong"])
        elif number == 3:  # no answer at all
            page.clock.run_for(14_000)
            expect(note).to_be_empty()
            page.clock.run_for(1_500)
            expect(note).to_contain_text(text["time_up"])
        else:
            click_point(page, "joseki-quiz-board", *question["answer"])
            expect(note).to_contain_text(text["right"])
        check_each_screen(f"question {number}")
        page.clock.run_for(2_000)  # the pause before the next question

    expect(page.locator("#joseki-quiz-result")).to_be_visible()
    expect(page.locator("#joseki-quiz-score")).to_have_text(text["score"])
    expect(page.locator("#joseki-quiz-detail")).to_have_text(text["new_best"])
    check_each_screen("result")


def test_joseki_speed_round_scores_right_wrong_and_timed_out_answers(clock_page):
    page = clock_page
    play_joseki_speed_round(page, ENGLISH_TEXT)
    page.click("#joseki-quiz-back")
    page.click("[data-joseki-view='speed']")
    expect(page.locator("#joseki-speed-best")).to_contain_text("8")


def test_joseki_mistake_list_keeps_an_item_after_reload(page):
    open_menu(page)
    page.click(".menu-card[data-menu-tab='joseki']")
    page.click("[data-joseki-view='mistakes']")
    expect(page.locator("#joseki-list-area")).to_contain_text("Your mistake list is empty")

    page.click("[data-joseki-view='regular']")
    page.locator("#joseki-levels button").first.click()
    page.locator("#joseki-list button").first.click()
    title = page.locator("#joseki-title").inner_text()
    toggle = page.locator("#joseki-mistake-toggle")
    expect(toggle).to_have_text("＋ Add to mistake list")
    toggle.click()
    expect(toggle).to_have_text("✓ In my mistake list")

    page.reload()
    expect(page.locator("#menu-screen")).to_be_visible()  # a returning player starts at the menu
    page.click(".menu-card[data-menu-tab='joseki']")
    page.click("[data-joseki-view='mistakes']")
    expect(page.locator("#joseki-list")).to_contain_text(title)
    expect(page.locator("#joseki-list-area")).not_to_contain_text("Your mistake list is empty")


def test_every_menu_card_opens_its_page_and_menu_tab_comes_back(page):
    open_menu(page)
    for feature, screen in FEATURE_SCREENS.items():
        page.click(f".menu-card[data-menu-tab='{feature}']")
        expect(page.locator(screen)).to_be_visible()
        expect(page.locator("#tour")).not_to_be_visible()
        page.locator(f"{screen} .tab-menu").click()
        expect(page.locator("#menu-screen")).to_be_visible()


def test_phone_width_never_scrolls_sideways(phone_page):
    page = phone_page

    def assert_fits(where):
        widths = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        assert widths[0] <= widths[1], f"{where}: page is {widths[0]} px wide on a {widths[1]} px phone"

    assert_fits("home")
    open_menu(page)
    assert_fits("menu")
    for feature, screen in FEATURE_SCREENS.items():
        page.click(f".menu-card[data-menu-tab='{feature}']")
        expect(page.locator(screen)).to_be_visible()
        assert_fits(feature)
        page.locator(f"{screen} .tab-menu").click()
    page.click(".menu-card[data-menu-tab='joseki']")
    page.click("[data-joseki-view='speed']")
    page.click("#joseki-speed-start")
    expect(page.locator("#joseki-quiz-count")).to_have_text("Question 1 of 10")
    assert_fits("joseki quiz")


def test_english_site_shows_no_chinese(page):
    assert visible_chinese(page) == [], "home"
    open_menu(page)
    assert visible_chinese(page) == [], "menu"
    for feature, screen in FEATURE_SCREENS.items():
        page.click(f".menu-card[data-menu-tab='{feature}']")
        expect(page.locator(screen)).to_be_visible()
        page.wait_for_load_state("networkidle")
        assert visible_chinese(page) == [], feature
        page.locator(f"{screen} .tab-menu").click()


def test_reloading_mid_quiz_drops_the_round_cleanly(clock_page):
    """Lingxi's choice (2026-11-10): a reload ends the round; nothing is saved and nothing breaks."""
    page = clock_page
    questions = start_joseki_speed_round(page)
    for number in range(1, 5):  # four right answers, then reload on question 5
        expect(page.locator("#joseki-quiz-count")).to_have_text(f"Question {number} of 10")
        click_point(page, "joseki-quiz-board", *questions[number - 1]["answer"])
        page.clock.run_for(2_000)
    expect(page.locator("#joseki-quiz-count")).to_have_text("Question 5 of 10")

    page.reload()
    expect(page.locator("#menu-screen")).to_be_visible()
    expect(page.locator("#joseki-quiz-screen")).to_be_hidden()
    page.clock.run_for(60_000)  # no leftover timer from the old round may fire
    page.click(".menu-card[data-menu-tab='joseki']")
    page.click("[data-joseki-view='speed']")
    expect(page.locator("#joseki-speed-best")).to_have_text("No best score yet.")
    page.click("#joseki-speed-start")
    expect(page.locator("#joseki-quiz-count")).to_have_text("Question 1 of 10")


def test_chinese_site_pages_have_no_leftover_english(chinese_page):
    page = chinese_page
    assert leftover_english(page) == [], "home"
    open_menu(page)
    assert leftover_english(page) == [], "menu"
    for feature, screen in FEATURE_SCREENS.items():
        page.click(f".menu-card[data-menu-tab='{feature}']")
        expect(page.locator(screen)).to_be_visible()
        page.wait_for_load_state("networkidle")
        assert leftover_english(page) == [], feature
        page.locator(f"{screen} .tab-menu").click()


def test_chinese_lesson_one_is_in_chinese(chinese_page):
    solve_lesson_one(chinese_page, CHINESE_TEXT)
    assert leftover_english(chinese_page) == []


def test_chinese_joseki_speed_round_is_in_chinese(chinese_clock_page):
    page = chinese_clock_page

    def no_english(where):
        assert leftover_english(page) == [], where

    play_joseki_speed_round(page, CHINESE_TEXT, check_each_screen=no_english)
    page.click("#joseki-quiz-back")
    expect(page.locator("[data-joseki-view='speed']")).to_have_text("限时模式")
    page.click("[data-joseki-view='speed']")
    expect(page.locator("#joseki-speed-panel")).to_contain_text("定式限时模式")


def test_learn_the_rules_card_opens_the_lessons_and_menu_comes_back(page):
    """Lingxi's request (2026-11-11): experienced players can still reach the beginner lessons."""
    open_menu(page)
    expect(page.locator(".menu-card")).to_have_count(6)
    card = page.locator(".menu-card[data-menu-tab='rules']")
    expect(card).to_contain_text("Learn the rules")
    card.click()
    expect(page.locator("#course-list-screen")).to_be_visible()
    expect(page.locator("#course-list-title")).to_have_text("Beginner course")
    expect(page.get_by_role("button", name=ENGLISH_TEXT["lesson"])).to_be_visible()
    back = page.locator("#course-list-home")
    expect(back).to_have_text("◀ Menu")
    back.click()
    expect(page.locator("#menu-screen")).to_be_visible()


def test_new_player_still_starts_at_the_welcome_question(page):
    expect(page.locator("#welcome-screen")).to_be_visible()
    page.click("#new-player-button")
    back = page.locator("#course-list-home")
    expect(back).to_have_text("◀ Home")
    back.click()
    expect(page.locator("#welcome-screen")).to_be_visible()


def test_chinese_learn_the_rules_card_is_in_chinese(chinese_page):
    page = chinese_page
    open_menu(page)
    page.locator(".menu-card[data-menu-tab='rules']").click()
    expect(page.locator("#course-list-home")).to_have_text("◀ 主菜单")
    assert leftover_english(page) == []
    page.click("#course-list-home")
    expect(page.locator(".menu-card[data-menu-tab='rules']")).to_contain_text("学规则")


INTRO_ROWS = [
    "▶ What is Go? (animation)", "▶ Liberties and capturing (1 minute)",
    "▶ Atari: save your stone (1 minute)", "▶ No suicide (1 minute)",
]


def test_introducing_the_rules_starts_open_and_remembers_being_folded(page):
    page.click("#new-player-button")
    toggle = page.locator("#intro-section-toggle")
    rows = page.locator("#intro-section-rows .intro-row")
    expect(toggle).to_have_text("▼ Introducing the rules (4 short animations)")
    expect(rows).to_have_text(INTRO_ROWS)
    expect(page.locator("#course-list .lesson-row:not(.intro-row)")).to_have_count(19)  # the lessons are unchanged

    toggle.click()
    expect(toggle).to_have_text("▶ Introducing the rules (4 short animations)")
    expect(rows.first).to_be_hidden()
    page.reload()
    page.click("#new-player-button")
    expect(toggle).to_have_text("▶ Introducing the rules (4 short animations)")  # a missing row also counts as hidden
    expect(page.locator("#intro-section-rows .intro-row").first).to_be_hidden()
    page.click("#intro-section-toggle")
    expect(page.locator("#intro-section-rows .intro-row")).to_have_text(INTRO_ROWS)


def test_introducing_the_rules_folds_once_all_four_are_watched(page):
    # Three already watched; finishing Lesson 1 for real is the fourth.
    page.evaluate("localStorage.setItem('gomind.introsWatched', JSON.stringify(['intro', 'atari', 'suicide']))")
    page.click("#new-player-button")
    expect(page.locator("#intro-section-rows .intro-row").first).to_be_visible()  # three of four: still open
    page.click("#course-list-home")
    solve_lesson_one(page, ENGLISH_TEXT)
    page.click("#tutorial-home")
    expect(page.locator("#intro-section-toggle")).to_have_text("▶ Introducing the rules (4 short animations)")
    expect(page.locator("#intro-section-rows .intro-row").first).to_be_hidden()


def test_chinese_introducing_the_rules_is_in_chinese(chinese_page):
    page = chinese_page
    page.click("#new-player-button")
    expect(page.locator("#intro-section-toggle")).to_have_text("▼ 规则入门（4 段动画）")
    assert leftover_english(page) == []


def test_chinese_menu_shows_todays_problem_in_chinese(chinese_page):
    page = chinese_page
    open_menu(page)
    expect(page.locator("#daily-title")).to_have_text("今日死活题")
    expect(page.locator("#daily-level")).to_have_text("9级")
    expect(page.locator("#menu-game-pros")).to_contain_text(" 对 ")  # the famous game's players, in Chinese
    assert leftover_english(page) == []


def test_menu_shows_three_different_famous_games(page, site):
    """Lingxi's request (2026-11-11): Play the AI, Play a friend and Pro games show famous games at random."""
    games = {game["id"]: game for game in page.request.get(f"{site}/api/pro-games").json()}
    open_menu(page)
    shown = []
    for card in ["ai", "friends", "pros"]:
        picture = page.locator(f"#menu-picture-{card}")
        expect(picture).to_have_attribute("data-game", re.compile(r"."))
        game = games[picture.get_attribute("data-game")]
        stones = len(game["preview"]["black"]) + len(game["preview"]["white"])
        star_points = 9  # a whole 19×19 board also draws its 9 star points as small circles
        expect(picture.locator("svg").first.locator("circle")).to_have_count(stones + star_points)
        expect(page.locator(f"#menu-game-{card}")).to_have_text(
            f"{game['black']} vs {game['white']} · {game['date'][:4]}")
        shown.append(game["id"])
    assert len(set(shown)) == 3, shown
    expect(page.locator("#menu-picture-ai .menu-badge")).to_be_visible()  # the robot stays on top


def test_play_a_friend_shows_its_tour_on_a_first_visit_when_signed_out(page):
    page.evaluate("localStorage.setItem('gomind.toursSeen', JSON.stringify(['menu', 'course', 'problems', 'joseki', 'ai', 'pros']))")
    open_menu(page)
    page.locator(".menu-card[data-menu-tab='friends']").click()
    expect(page.locator("#tour")).to_be_visible()
    expect(page.locator("#tour-text")).to_contain_text("This is Play a friend")
    page.click("#tour-skip")
    page.locator("#friends-home-screen .tab-menu").click()
    page.locator(".menu-card[data-menu-tab='friends']").click()
    page.wait_for_timeout(500)
    expect(page.locator("#tour")).not_to_be_visible()  # only the first visit


def test_menu_tour_shows_on_the_first_visit_only(page):
    tours_seen_except(page, "menu")
    open_menu(page)
    tour = page.locator("#tour")
    expect(tour).to_be_visible()
    expect(page.locator("#tour-text")).to_have_text(
        "Hi, I'm your Go robot! Here is today's problem at your level. Click a point twice to play. "
        "There's a new one every day.")
    page.click("#tour-next")
    expect(page.locator("#tour-text")).to_have_text("Want more? This opens all the problems at your level.")
    page.click("#tour-skip")
    expect(tour).not_to_be_visible()

    page.reload()
    expect(page.locator("#menu-screen")).to_be_visible()
    page.wait_for_timeout(500)
    expect(tour).not_to_be_visible()
    page.click("#menu-tour-button")  # Show me around replays it
    expect(tour).to_be_visible()


def test_course_tour_waits_until_what_is_go_has_been_watched(page):
    """Lingxi's choice (2026-11-11): a complete beginner sees a stone before a tour."""
    tours_seen_except(page, "course")
    page.click("#new-player-button")
    expect(page.locator("#course-list-screen")).to_be_visible()
    page.wait_for_timeout(500)
    expect(page.locator("#tour")).not_to_be_visible()

    page.get_by_role("button", name="▶ What is Go? (animation)").click()
    expect(page.locator("#intro-screen")).to_be_visible()
    page.click("#intro-home")
    expect(page.locator("#tour")).to_be_visible()
    expect(page.locator("#tour-text")).to_have_text(
        "This is the beginner course: 19 short lessons that teach every rule of Go, one at a time.")


def test_chinese_menu_tour_is_in_chinese(chinese_page):
    page = chinese_page
    tours_seen_except(page, "menu")
    open_menu(page)
    expect(page.locator("#tour-text")).to_have_text("你好，我是你的围棋机器人！这是今天适合你级别的一道题。在一个点上点两下就能落子。每天都会换一道新题。")
    for _ in range(8):
        assert leftover_english(page) == [], page.locator("#tour-text").inner_text()
        if page.locator("#tour-next").inner_text() == "完成":
            break
        page.click("#tour-next")
