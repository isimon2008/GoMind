import re

import pytest
from fastapi.testclient import TestClient

from gomind.engine import replay
from gomind.joseki import FAMILIES, JOSEKI, JOSEKI_TEXT, LEVELS, VIEW
from gomind.main import app
from gomind.translations import ZH

client = TestClient(app)
CJK = re.compile(r"[一-鿿]")


@pytest.mark.parametrize("joseki", list(JOSEKI.values()), ids=lambda j: j.key)
def test_every_move_has_an_explanation(joseki):
    assert len(joseki.notes) == len(joseki.moves)


@pytest.mark.parametrize("joseki", list(JOSEKI.values()), ids=lambda j: j.key)
def test_moves_are_legal_and_in_the_corner(joseki):
    replay([step["move"] for step in joseki.moves])
    for step in joseki.moves:
        x, y = step["move"]
        assert VIEW["x0"] <= x <= VIEW["x1"] and VIEW["y0"] <= y <= VIEW["y1"]


@pytest.mark.parametrize("entry", JOSEKI_TEXT, ids=lambda j: j.key)
def test_joseki_text_is_translated_and_english_has_no_chinese(entry):
    assert entry.family in FAMILIES and entry.level in LEVELS
    for english, chinese in (entry.name, entry.idea, entry.summary, *entry.notes):
        assert ZH[english] == chinese and CJK.search(chinese), english
        assert not CJK.search(english), english


@pytest.mark.parametrize("entry", JOSEKI_TEXT, ids=lambda j: j.key)
def test_explanations_are_detailed(entry):
    # Every move gets at least two sentences: what it is and why it is played.
    for english, _ in entry.notes:
        assert english.count(".") + english.count(":") >= 2, english


def test_joseki_api_lists_levels_and_families():
    index = client.get("/api/joseki").json()
    assert [level["id"] for level in index["levels"]] == LEVELS
    assert {family["id"] for family in index["families"]} == set(FAMILIES)
    assert len(index["joseki"]) == len(JOSEKI)


@pytest.mark.skipif(not JOSEKI, reason="joseki lines have not been generated yet")
def test_a_joseki_in_both_languages():
    key = next(iter(JOSEKI))
    joseki = client.get(f"/api/joseki/{key}").json()
    assert joseki["moves"][0]["color"] == "B" and joseki["moves"][0]["note"]
    chinese = client.get(f"/api/joseki/{key}", headers={"X-GoMind-Language": "zh"}).json()
    assert CJK.search(chinese["moves"][0]["note"])


def test_unknown_joseki_is_rejected():
    assert client.get("/api/joseki/nope").status_code == 404


def test_joseki_list_pictures_each_finished_corner():
    index = client.get("/api/joseki").json()
    for listed in index["joseki"]:
        board = replay([tuple(step["move"]) for step in JOSEKI[listed["id"]].moves])["board"]
        stones = sum(point != "." for row in board.grid for point in row)
        assert len(listed["preview"]["black"]) + len(listed["preview"]["white"]) == stones
        assert listed["preview"]["view"] == VIEW


def test_each_starting_point_shows_its_corner_stone():
    families = client.get("/api/joseki").json()["families"]
    first_moves = {family["id"]: family["stone"] for family in families}
    assert first_moves["star"] == [15, 3]  # the 4-4 point in the top-right corner
    assert first_moves["three_three"] == [16, 2]
