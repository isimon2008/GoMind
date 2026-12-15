import re

from fastapi.testclient import TestClient

from gomind.main import app

client = TestClient(app)
COLOR_SLOTS = ("--background", "--text", "--accent", "--seal", "--surface", "--border", "--muted", "--on-accent")


def theme_rules(css: str, theme: str) -> str:
    return re.search(rf':root\[data-theme="{theme}"\] \{{(.*?)\n\}}', css, re.S).group(1)


def test_page_offers_the_bamboo_background_next_to_the_others():
    choices = re.findall(r'data-theme-choice="(\w+)"', client.get("/").text)
    assert choices == ["ink", "wood", "night", "bamboo"]


def test_bamboo_background_sets_its_own_colors():
    rules = theme_rules(client.get("/static/style.css").text, "bamboo")
    for slot in COLOR_SLOTS:
        assert f"{slot}:" in rules


def test_bamboo_button_is_named_in_english_and_chinese():
    script = client.get("/static/app.js").text
    assert 'bamboo: "Bamboo"' in script
    assert '"Bamboo": "竹"' in client.get("/static/i18n.js").text
