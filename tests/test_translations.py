import re

import pytest
from fastapi.testclient import TestClient

from gomind.tutorials import TEXTS as TUTORIAL_TEXTS
from gomind.demos import DEMOS
from gomind.helper import TEXTS as HELPER_TEXTS
from gomind.intro import GOAL, INTRO_STEPS
from gomind.lessons import LESSONS_LIST_ALL, RULES, SECTIONS
from gomind.main import app
from gomind.mistakes import TEXTS as MISTAKE_TEXTS
from gomind.problems import CATEGORIES, GOALS
from gomind.translations import ZH, tr

client = TestClient(app)
CHINESE = {"X-GoMind-Language": "zh"}


def server_texts():
    for title, text in RULES:
        yield title
        yield text
    yield from SECTIONS
    yield from ("one point", "two points", "straight three", "bent three", "straight four", "square four",
                "pyramid four", "bent four", "flower five", "bulky five", "five points", "{size} points",
                "{count} separate eyes", "{count} separate areas", "Eye space: {shape} ({size} points).", "Eye space: {shape}.")
    for lesson in LESSONS_LIST_ALL:
        yield lesson.click_message
        yield from (lesson.title, lesson.text, lesson.prompt, lesson.success, lesson.hint)
        yield from (option for option in lesson.options if not re.fullmatch(r"[\d.]+", option))
    for category in CATEGORIES.values():
        yield from (category.name, category.introduction, category.lesson)
    yield from GOALS.values()
    yield GOAL
    yield from TUTORIAL_TEXTS
    yield from MISTAKE_TEXTS
    yield from HELPER_TEXTS
    yield from (caption for _, caption in INTRO_STEPS if caption)
    yield from (caption for demo in DEMOS.values() for _, caption in demo.steps if caption)


@pytest.mark.parametrize("text", sorted({text for text in server_texts() if text}))
def test_every_server_text_has_a_chinese_version(text):
    assert text in ZH


def test_templates_keep_their_placeholders():
    for english, chinese in ZH.items():
        assert set(re.findall(r"{\w+}", english)) == set(re.findall(r"{\w+}", chinese)), english


def test_english_is_unchanged():
    assert tr("Your move.") == "Your move."
    assert tr("Try again. {hint}", hint="Look again.") == "Try again. Look again."


def test_chinese_request_gets_chinese_rules():
    rules = client.get("/api/rules", headers=CHINESE).json()
    assert rules[3]["title"] == "气"
    assert client.get("/api/rules").json()[3]["title"] == "Liberties"


def test_chinese_lesson_feedback():
    result = client.post("/api/lessons/7/move", json={"x": 10, "y": 10}, headers=CHINESE).json()
    assert result["message"].startswith("再试一次。")


def test_chinese_problem_goal():
    problems = client.get("/api/problems", params={"level": "9k"}, headers=CHINESE).json()
    assert all(problem["goal"].startswith("黑先") for problem in problems)


def test_unknown_language_falls_back_to_english():
    rules = client.get("/api/rules", headers={"X-GoMind-Language": "fr"}).json()
    assert rules[0]["title"] == "Board"


STATIC = __import__("pathlib").Path(__file__).resolve().parent.parent / "gomind" / "static"


def page_texts():
    html = (STATIC / "index.html").read_text()
    script = "\n".join((STATIC / name).read_text() for name in ("app.js", "matches.js", "helper.js", "tour.js"))
    for match in re.finditer(r"data-i18n>([^<]+)<", html):
        yield " ".join(match.group(1).split())
    yield from re.findall(r'\bt\(\s*"((?:[^"\\]|\\.)*)"', script)
    for block in re.findall(r"const ENCOURAGEMENTS = \[(.*?)\];", script, re.S):
        yield from re.findall(r'"((?:[^"\\]|\\.)*)"', block)
    yield from re.findall(r'const COMFORT =\s*"((?:[^"\\]|\\.)*)"', script)
    yield from ("Black", "White")


def chinese_page_dictionary():
    source = (STATIC / "i18n.js").read_text()
    return dict(re.findall(r'^\s*"((?:[^"\\]|\\.)*)":\s*(?:\n\s*)?"((?:[^"\\]|\\.)*)"', source, re.M))


@pytest.mark.parametrize("text", sorted({text for text in page_texts() if re.search("[A-Za-z]", text)}))
def test_every_page_text_has_a_chinese_version(text):
    assert text in chinese_page_dictionary()


def test_page_templates_keep_their_placeholders():
    for english, chinese in chinese_page_dictionary().items():
        assert set(re.findall(r"{\w+}", english)) == set(re.findall(r"{\w+}", chinese)), english


CJK = re.compile(r"[一-鿿]")


@pytest.mark.parametrize("text", sorted({text for text in server_texts() if text}))
def test_english_server_text_has_no_chinese(text):
    assert not CJK.search(text)


@pytest.mark.parametrize("text", sorted({text for text in page_texts() if text}))
def test_english_page_text_has_no_chinese(text):
    assert not CJK.search(text)


def test_english_api_responses_have_no_chinese():
    assert not CJK.search(client.get("/api/rules").text)
    categories = client.get("/api/categories").json()
    assert not any(CJK.search(category["name"]) for category in categories)
    problems = client.get("/api/problems", params={"level": "3k"}).json()
    assert not any(CJK.search(problem["goal"] + problem["category"]) for problem in problems)
