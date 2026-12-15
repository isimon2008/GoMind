import re

from fastapi.testclient import TestClient

from gomind.main import app

client = TestClient(app)


def page():
    return client.get("/").text


def script(name="app.js"):
    return client.get(f"/static/{name}").text


def test_every_element_the_scripts_look_up_is_on_the_page():
    ids = set(re.findall(r'id="([\w-]+)"', page()))
    for name in ("app.js", "matches.js", "tour.js"):
        wanted = set(re.findall(r'getElementById\("([\w-]+)"\)', script(name)))
        assert not wanted - ids, name


def test_friend_game_shows_rule_chips_and_each_players_captures():
    html = page()
    match_screen = html[html.index('id="match-screen"'):html.index('id="pro-games-screen"')]
    assert 'class="game-chips"' in match_screen
    assert 'id="match-black-captures"' in match_screen and 'id="match-white-captures"' in match_screen
    assert 'id="match-resign-button" class="secondary danger-button"' in match_screen
    assert 'class="invite-waiting"' in match_screen


def test_all_rules_page_groups_every_rule_exactly_once():
    counts = re.findall(r'title: "[^"]+", count: (\d+)', script())
    assert sum(map(int, counts)) == len(client.get("/api/rules").json())


def test_course_done_page_offers_next_steps_as_cards():
    html = page()
    done_screen = html[html.index('id="course-done-screen"'):html.index('id="toast"')]
    assert len(re.findall(r'class="next-step-card[ "]', done_screen)) == 3
    for button in ("first-game-button", "next-course-button", "start-practice-button"):
        assert f'id="{button}"' in done_screen


def test_records_page_has_stat_tiles_and_a_calendar_legend():
    html = page()
    records = html[html.index('id="records-screen"'):html.index('id="welcome-screen"')]
    assert 'id="records-stats"' in records
    assert 'class="calendar-legend"' in records
    assert t_keys_present(("Active days", "Problems solved", "Lesson steps", "Games played"))


def t_keys_present(keys):
    translations = script("i18n.js")
    return all(f'"{key}":' in translations for key in keys)


def test_backgrounds_are_plain_paper_without_pictures():
    """Lingxi's choice (2026-12-03): the decorative circles, mountains and bamboo made the site look AI-made."""
    css = client.get("/static/style.css").text
    assert "/static/backgrounds/" not in css
    assert css.count("--page-art:") == 4  # one grain for each theme


def test_account_page_says_what_an_account_saves_above_both_forms():
    html = page()
    account = html[html.index('id="account-screen"'):html.index('id="review-screen"')]
    assert 'class="account-forms"' in account
    assert account.index('class="game-chips"') < account.index('id="login-form"')
    assert account.index('id="account-feedback"') < account.index('id="login-form"')


def test_level_page_explains_which_levels_are_stronger_and_marks_the_current_one():
    html = page()
    rank = html[html.index('id="rank-screen"'):html.index('id="profile-screen"')]
    assert rank.count('class="rank-group"') == 2
    assert 't("Current")' in script()
    assert '"Current":' in script("i18n.js")


def test_pet_page_keeps_every_control_inside_its_new_layout():
    html = page()
    pet = html[html.index('id="pet-screen"'):html.index('id="rank-screen"')]
    assert 'class="pet-layout"' in pet
    for control in ("pet-name", "pet-coins", "pet-body", "pet-fullness", "pet-mood", "food-shop", "pet-pat-button", "pet-ball-button"):
        assert pet.index('class="pet-layout"') < pet.index(f'id="{control}"')


def test_every_part_the_problems_tour_points_at_is_on_the_page():
    html = page()
    # Parts written in the page, plus parts the script builds (such as the "Introducing the rules" heading).
    ids = set(re.findall(r'id="([\w-]+)"', html)) | set(re.findall(r'\.id = "([\w-]+)"', script()))
    targets = re.findall(r'target: "([^"]+)"', script("tour.js"))
    assert len(targets) >= 6
    wanted = {name for target in targets for name in re.findall(r"#([\w-]+)", target)}
    assert not wanted - ids
    assert 'id="tour-arrow"' in html


def test_problems_page_starts_the_tour_and_can_replay_it():
    assert 'showPageTourOnce("problems")' in script().split("async function showLevelScreen")[1].split("\n}\n")[0]
    assert 'data-tour="problems"' in page()


def test_every_feature_page_has_its_own_robot_tour():
    scripts = script() + script("matches.js")
    for name, screen in [("joseki", "joseki-home-screen"), ("ai", "game-setup-screen"),
                         ("friends", "friends-home-screen"), ("pros", "pro-games-screen")]:
        assert f'showPageTourOnce("{name}")' in scripts
        section = page().split(f'<section id="{screen}"')[1].split("</section>")[0]
        assert f'data-tour="{name}"' in section
        assert f'screen: "{screen}"' in script("tour.js")


def test_level_and_type_cards_fold_once_one_is_chosen():
    html = page()
    picker = html.split('id="level-picker"')[1].split('id="type-view"')[0]
    assert 'id="level-buttons"' in picker
    assert 'id="category-buttons"' in html.split('id="type-picker"')[1].split("</section>")[0]
    assert html.index('id="level-picker"') < html.index('id="change-choice-button"')
    select_level = script().split("function selectLevel")[1].split("\n}\n")[0]
    assert "setProblemPickerOpen(false)" in select_level
    select_category = script().split("function selectCategory")[1].split("\n}\n")[0]
    assert "setProblemPickerOpen(false)" in select_category


def test_english_page_shows_no_chinese_except_the_language_button():
    cleaned = re.sub(r"<script.*?</script>", "", page(), flags=re.S)
    cleaned = re.sub(r"<!--.*?-->", "", cleaned, flags=re.S)
    leftovers = []
    for line in cleaned.splitlines():
        if re.search(r"[\u4e00-\u9fff]", line) and "data-zh-only" not in line and 'id="language-zh"' not in line:
            leftovers.append(line.strip())
    assert leftovers == []


def test_stamp_says_correct_on_the_english_page():
    assert '"正解" : "Correct"' in script()


def test_main_menu_offers_every_feature_and_experienced_players_land_on_it():
    html = page()
    menu = html.split('<section id="menu-screen"')[1].split("</section>")[0]
    tabs = set(re.findall(r'data-tab="(\w+)"', html)) - {"menu"}
    # Every feature tab, plus the beginner lessons so experienced players can still reach them.
    assert set(re.findall(r'data-menu-tab="(\w+)"', menu)) == tabs | {"rules"}
    assert len(tabs) == 5
    go_home = script().split("function goHome")[1].split("\n}\n")[0]
    assert "showMainMenu()" in go_home
    assert html.count('data-tab="menu"') == 5


def test_problem_list_header_is_one_line_with_one_continue():
    area = page().split('id="problem-list-area"')[1].split('id="problem-list"')[0]
    assert "progress-bar" not in area
    assert 'id="problem-continue-button"' in area
    css = client.get("/static/style.css").text
    assert "#level-screen:has(#problem-list-area:not([hidden])) #problems-continue-button" in css


def test_problems_page_has_no_todays_problem_and_progress_sits_beside_the_problems():
    html = page()
    assert "daily-card" not in html
    assert client.get("/api/daily?level=9k&day=2026-11-10").status_code == 404
    layout = html.split('class="problems-layout"')[1]
    assert layout.index('id="problems-banner"') < layout.index('class="problems-main"') < layout.index('id="problem-list-area"')


def test_joseki_page_offers_regular_mistake_list_and_speed_mode():
    html = page()
    joseki_home = html.split('<section id="joseki-home-screen"')[1].split("</section>")[0]
    for view in ("regular", "mistakes", "speed"):
        assert f'data-joseki-view="{view}"' in joseki_home
    assert 'id="joseki-mistake-toggle"' in html
    assert 'id="joseki-quiz-board"' in html


def test_buttons_and_headings_use_ink_icons_not_emoji():
    """Lingxi's request (2026-12-03): the emoji in buttons and headings looked AI-made, so they are drawn ink icons."""
    html = page()
    for emoji in "⏱⚡🐢⚙♪👁✍👍❓✉📘📜🌱":
        assert emoji not in html.split("<!-- Ink icons")[0] + html.split("</defs>")[-1], emoji
        for name in ("app.js", "i18n.js", "tour.js"):
            assert emoji not in script(name), (emoji, name)
    for name in ["timer", "blitz", "slow", "settings", "music", "watch", "practice", "got-it", "confused",
                 "letter", "book", "scroll", "sprout"]:
        assert f'<symbol id="icon-{name}"' in html, name
    used = set(re.findall(r'href="#icon-([\w-]+)"', html)) | {"blitz", "slow"}  # those two are added by the AI setup
    assert used == {name for name in re.findall(r'<symbol id="icon-([\w-]+)"', html)}


def test_game_buttons_use_ink_icons_not_emoji():
    """Lingxi's request (2026-12-08): the six game and records buttons still had emoji, added by the stylesheet."""
    css = script("style.css")
    for emoji in ["⚖️", "↩️", "🧮", "✋", "📖", "🏁"]:
        assert emoji not in css, emoji
    for button, icon in [("judge-button", "judge"), ("match-judge-button", "judge"), ("undo-button", "take-back"),
                         ("count-button", "count"), ("match-count-button", "count"), ("pass-button", "pass"),
                         ("match-pass-button", "pass"), ("exercise-records-button", "notebook"),
                         ("game-records-button", "game-record")]:
        assert re.search(rf'#{button}\b[^{{]*{{ --button-icon: url\("icons/ink-{icon}\.svg"\); }}', css), button
        drawing = client.get(f"/static/icons/ink-{icon}.svg")
        assert drawing.status_code == 200 and 'filter="url(#ink-edge)"' in drawing.text, icon


def test_both_time_control_pickers_draw_the_same_icons():
    """Regression (2026-12-03): Play a friend still wrote the icon names ("blitz", "timer") as text."""
    assert "TIME_CONTROL_ICONS[key]" not in script("matches.js")
    assert "timeControlIcon(key)" in script("matches.js")


def test_heading_font_has_every_chinese_character_gomind_uses():
    """Chinese headings use the Ma Shan Zheng brush font (Lingxi's choice, 2026-12-09), cut down to GoMind's
    characters. A new character missing from it would show in a different font: run scripts/make_heading_font.py."""
    from fontTools.ttLib import TTFont

    from scripts.make_heading_font import NOT_IN_BRUSH_FONT, OUTPUT, chinese_characters_in_gomind

    in_font = {chr(code) for code in TTFont(OUTPUT).getBestCmap()}
    missing = chinese_characters_in_gomind() - in_font - NOT_IN_BRUSH_FONT
    assert not missing, f"Run scripts/make_heading_font.py; missing {''.join(sorted(missing))}"
    assert "SIL Open Font License, Version 1.1" in client.get("/static/fonts/OFL.txt").text


def test_brush_font_draws_only_chinese_so_english_headings_keep_their_font():
    css = script("style.css")
    face = css.split('font-family: "GoMind Brush";')[1].split("}")[0]
    assert "unicode-range: U+3000-303F, U+4E00-9FFF, U+FF00-FFEF;" in face
    themes = re.findall(r"--heading-font: ([^;]+);", css)
    assert len(themes) == 4 and all(fonts.startswith('"GoMind Brush", ') for fonts in themes)
