import pytest
from fastapi.testclient import TestClient

from gomind.accounts import COINS_PER_GAME, COINS_PER_LESSON, COINS_PER_PROBLEM, FOODS, Database
from gomind.main import app, get_database
from gomind.problems import PROBLEMS


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "test.db")
    app.dependency_overrides[get_database] = lambda: database
    yield database
    app.dependency_overrides.clear()


@pytest.fixture
def client(database):
    client = TestClient(app)
    client.post("/api/register", json={"username": "lingxi", "password": "weiqi4dan"})
    return client


def test_new_pet_has_default_values_and_some_coins(client):
    pet = client.get("/api/pet").json()
    assert pet["name"] == "" and pet["coins"] == 30
    assert 0 < pet["fullness"] < 100 and 0 < pet["mood"] < 100
    assert {food["id"] for food in pet["foods"]} == set(FOODS)


def test_solving_a_problem_earns_coins_only_once(client):
    problem_id = PROBLEMS[0].problem_id
    client.post("/api/progress", json={"solved": [problem_id]})
    client.post("/api/progress", json={"solved": [problem_id]})
    assert client.get("/api/pet").json()["coins"] == 30 + COINS_PER_PROBLEM


def test_lesson_steps_earn_coins(client):
    client.post("/api/progress", json={"lessons": [1, 2]})
    assert client.get("/api/pet").json()["coins"] == 30 + 2 * COINS_PER_LESSON


def test_a_long_finished_game_earns_coins_once(client):
    game_id = client.post("/api/games", json={"level": "4d"}).json()["id"]
    moves = [{"x": x, "y": y} for y in range(0, 19, 2) for x in range(0, 6)][:30]
    for _ in range(2):
        client.put(f"/api/games/{game_id}", json={"moves": moves, "status": "ended", "result": "done"})
    assert client.get("/api/pet").json()["coins"] == 30 + COINS_PER_GAME


def test_a_short_game_earns_nothing(client):
    game_id = client.post("/api/games", json={"level": "4d"}).json()["id"]
    client.put(f"/api/games/{game_id}", json={"moves": [{"x": 3, "y": 3}], "status": "ended", "result": "resigned"})
    assert client.get("/api/pet").json()["coins"] == 30


def test_feeding_costs_coins_and_fills_the_pet(client):
    before = client.get("/api/pet").json()
    price, fullness, _ = FOODS["fish"]
    after = client.post("/api/pet/feed", json={"food": "fish"}).json()
    assert after["coins"] == before["coins"] - price
    assert after["fullness"] == min(100, before["fullness"] + fullness)


def test_a_full_pet_cannot_eat_more(client, database):
    client.get("/api/pet")
    database.run("UPDATE pets SET fullness = 100, coins = 500")
    response = client.post("/api/pet/feed", json={"food": "cake"})
    assert response.status_code == 400 and response.json()["detail"] == "I can't eat anymore."


def test_feeding_without_enough_coins_is_refused(client, database):
    client.get("/api/pet")
    database.run("UPDATE pets SET coins = 3")
    response = client.post("/api/pet/feed", json={"food": "cake"}, headers={"X-GoMind-Language": "zh"})
    assert response.status_code == 400 and "金币不够" in response.json()["detail"]


def test_playing_makes_the_pet_happier(client, database):
    client.get("/api/pet")
    database.run("UPDATE pets SET mood = 40")
    assert client.post("/api/pet/play", json={"play": "ball"}).json()["mood"] == 50


def test_fullness_and_mood_go_down_over_time(client, database):
    client.get("/api/pet")
    database.run("UPDATE pets SET fullness = 80, mood = 80, updated_at = updated_at - 5 * 3600")
    pet = client.get("/api/pet").json()
    assert pet["fullness"] == 60 and pet["mood"] == 65


def test_pet_can_be_renamed(client):
    assert client.put("/api/pet/name", json={"name": "  Little  Stone "}).json()["name"] == "Little Stone"
    assert client.put("/api/pet/name", json={"name": "x" * 13}).status_code == 400


def test_unknown_food_and_play_are_refused(client):
    assert client.post("/api/pet/feed", json={"food": "pizza"}).status_code == 400
    assert client.post("/api/pet/play", json={"play": "dance"}).status_code == 400


def test_pet_needs_a_login(database):
    assert TestClient(app).get("/api/pet").status_code == 401


def test_loading_a_new_pet_twice_at_once_is_safe(client, database):
    from concurrent.futures import ThreadPoolExecutor
    user_id = database.run("SELECT id FROM users").fetchone()["id"]
    with ThreadPoolExecutor(8) as pool:
        pets = list(pool.map(lambda _: database.pet(user_id), range(16)))
    assert all(pet["coins"] == 30 for pet in pets)
