import pytest
from fastapi.testclient import TestClient

from gomind.accounts import AccountError, Database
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
    return TestClient(app)


def register(client, username="lingxi", password="weiqi4dan"):
    return client.post("/api/register", json={"username": username, "password": password})


def test_password_is_not_stored_in_plain_text(database):
    database.register("lingxi", "weiqi4dan")
    row = database.run("SELECT password_hash FROM users").fetchone()
    assert b"weiqi4dan" not in row["password_hash"]


def test_register_logs_you_in(client):
    assert register(client).json() == {"username": "lingxi"}
    assert client.get("/api/me").json() == {"username": "lingxi"}


def test_usernames_must_be_unique_ignoring_case(client):
    register(client)
    response = register(TestClient(app), username="LINGXI")
    assert response.status_code == 400
    assert "taken" in response.json()["detail"]


@pytest.mark.parametrize("username, password", [("ab", "weiqi4dan"), ("has space", "weiqi4dan"), ("lingxi", "short")])
def test_bad_usernames_and_passwords_are_rejected(client, username, password):
    assert register(client, username, password).status_code == 400


def test_wrong_password_is_rejected(client):
    register(client)
    other = TestClient(app)
    response = other.post("/api/login", json={"username": "lingxi", "password": "wrong-password"})
    assert response.status_code == 400
    assert other.get("/api/me").json() == {"username": None}


def test_logout_ends_the_session(client):
    register(client)
    client.post("/api/logout")
    assert client.get("/api/me").json() == {"username": None}
    assert client.get("/api/progress").status_code == 401


def test_solved_problems_follow_you_to_another_browser(client):
    register(client)
    problem_ids = [PROBLEMS[0].problem_id, PROBLEMS[5].problem_id]
    client.post("/api/progress", json={"solved": problem_ids + [999999], "lessons": [1, 2, 999]})
    other_browser = TestClient(app)
    other_browser.post("/api/login", json={"username": "lingxi", "password": "weiqi4dan"})
    progress = other_browser.get("/api/progress").json()
    assert sorted(progress["solved"]) == sorted(problem_ids)  # the unknown problem id is ignored
    assert progress["lessons"] == [1, 2]


def test_lesson_marks_follow_you_and_can_change(client):
    register(client)
    client.post("/api/progress", json={"marks": {"3": "confused", "4": "understood", "999": "finished"}})
    client.post("/api/progress", json={"marks": {"3": "understood"}})
    other_browser = TestClient(app)
    other_browser.post("/api/login", json={"username": "lingxi", "password": "weiqi4dan"})
    assert other_browser.get("/api/progress").json()["marks"] == {"3": "understood", "4": "understood"}


def test_unknown_lesson_marks_are_rejected(client):
    register(client)
    assert client.post("/api/progress", json={"marks": {"3": "bored"}}).status_code == 422
    assert client.get("/api/progress").json()["marks"] == {}


def test_games_are_saved_and_listed(client):
    register(client)
    game_id = client.post("/api/games", json={"level": "4d"}).json()["id"]
    moves = [{"x": 15, "y": 3}, {"x": 3, "y": 15}, None, None]
    client.put(f"/api/games/{game_id}", json={"moves": moves, "status": "ended", "result": "White wins by 6.5 points."})
    games = client.get("/api/games").json()
    assert games[0]["id"] == game_id and games[0]["move_count"] == 4 and games[0]["status"] == "ended"
    game = client.get(f"/api/games/{game_id}").json()
    assert game["board"][3][15] == "B" and game["result"].startswith("White wins")


def test_illegal_saved_game_is_rejected(client):
    register(client)
    game_id = client.post("/api/games", json={"level": "4d"}).json()["id"]
    moves = [{"x": 3, "y": 3}, {"x": 3, "y": 3}]
    assert client.put(f"/api/games/{game_id}", json={"moves": moves, "status": "playing"}).status_code == 422


def test_players_cannot_see_each_others_games(client):
    register(client)
    game_id = client.post("/api/games", json={"level": "4d"}).json()["id"]
    stranger = TestClient(app)
    register(stranger, username="stranger")
    assert stranger.get(f"/api/games/{game_id}").status_code == 404
    assert stranger.put(f"/api/games/{game_id}", json={"moves": [], "status": "playing"}).status_code == 404


def test_progress_needs_a_login(client):
    assert client.get("/api/progress").status_code == 401
    assert client.post("/api/games", json={"level": "4d"}).status_code == 401


def test_database_check_password_errors(database):
    database.register("lingxi", "weiqi4dan")
    with pytest.raises(AccountError):
        database.check_password("nobody", "weiqi4dan")


def test_experienced_choice_is_remembered_in_the_account(client):
    register(client)
    assert client.get("/api/progress").json()["experienced"] is False
    client.post("/api/progress", json={"experienced": True})
    other_browser = TestClient(app)
    other_browser.post("/api/login", json={"username": "lingxi", "password": "weiqi4dan"})
    assert other_browser.get("/api/progress").json()["experienced"] is True
    client.post("/api/progress", json={"experienced": False})
    assert client.get("/api/progress").json()["experienced"] is False


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100


def test_new_profile_shows_registration_date_and_zero_progress(client):
    register(client)
    profile = client.get("/api/profile").json()
    assert profile["username"] == "lingxi" and profile["display_name"] == ""
    assert profile["member_since"] > 0 and profile["last_visit"] is None
    assert profile["solved"] == 0 and profile["games_played"] == 0 and not profile["has_photo"]


def test_profile_can_be_edited(client):
    register(client)
    update = {"display_name": "  灵犀   Lingxi ", "gender": "female", "birth_date": "2007-05-01"}
    profile = client.put("/api/profile", json=update).json()
    assert profile["display_name"] == "灵犀 Lingxi"
    assert profile["gender"] == "female" and profile["birth_date"] == "2007-05-01"


@pytest.mark.parametrize("update", [
    {"display_name": "x" * 31},
    {"gender": "dragon"},
    {"birth_date": "2007-13-40"},
    {"birth_date": "2999-01-01"},
])
def test_bad_profile_values_are_rejected(client, update):
    register(client)
    assert client.put("/api/profile", json=update).status_code == 400


def test_profile_error_in_chinese(client):
    register(client)
    response = client.put("/api/profile", json={"gender": "dragon"}, headers={"X-GoMind-Language": "zh"})
    assert response.json()["detail"] == "请从性别选项中选择一个。"


def test_photo_upload_show_and_remove(client):
    register(client)
    assert client.put("/api/profile/photo", content=PNG).status_code == 200
    photo = client.get("/api/profile/photo")
    assert photo.content == PNG and photo.headers["content-type"] == "image/png"
    assert photo.headers["x-content-type-options"] == "nosniff"
    assert client.get("/api/profile").json()["has_photo"]
    client.delete("/api/profile/photo")
    assert client.get("/api/profile/photo").status_code == 404


def test_non_image_files_are_refused(client):
    register(client)
    fake = b"<svg onload='alert(1)'></svg>"
    assert client.put("/api/profile/photo", content=fake).status_code == 400


def test_huge_photos_are_refused(client):
    register(client)
    huge = PNG + b"\x00" * (2 * 1024 * 1024)
    assert client.put("/api/profile/photo", content=huge).status_code == 413


def test_last_visit_is_the_previous_visit(database):
    user_id = database.register("lingxi", "weiqi4dan")
    database.record_visit(user_id)
    database.run("UPDATE visits SET last_seen = last_seen - 3 * 24 * 3600 WHERE user_id = ?", (user_id,))
    database.record_visit(user_id)  # coming back three days later
    profile = database.profile(user_id)
    assert profile["last_visit"] is not None
    assert abs(profile["last_visit"] - (profile["member_since"] - 3 * 24 * 3600)) < 60


def test_photos_are_private(client):
    register(client)
    client.put("/api/profile/photo", content=PNG)
    assert TestClient(app).get("/api/profile/photo").status_code == 401


def test_level_is_saved_in_the_profile(client):
    register(client)
    assert client.get("/api/profile").json()["rank"] == ""
    assert client.put("/api/profile/rank", json={"rank": "4d"}).json()["rank"] == "4d"
    assert client.put("/api/profile/rank", json={"rank": "10d"}).status_code == 400
    assert client.get("/api/profile").json()["rank"] == "4d"


def test_old_databases_get_the_new_level_column(tmp_path):
    import sqlite3
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.execute("CREATE TABLE profiles (user_id INTEGER PRIMARY KEY, display_name TEXT NOT NULL DEFAULT '', "
                "gender TEXT NOT NULL DEFAULT '', birth_date TEXT NOT NULL DEFAULT '', photo BLOB, "
                "photo_type TEXT NOT NULL DEFAULT '')")
    old.commit()
    old.close()
    database = Database(path)
    user_id = database.register("lingxi", "weiqi4dan")
    database.set_rank(user_id, "1k")
    assert database.profile(user_id)["rank"] == "1k"


def test_exercise_records_have_times_for_the_calendar(client):
    register(client)
    problem_id = PROBLEMS[0].problem_id
    client.post("/api/progress", json={"solved": [problem_id], "lessons": [4]})
    records = client.get("/api/records/exercise").json()
    assert records["problems"][0]["problem_id"] == problem_id and records["problems"][0]["time"] > 0
    assert records["problems"][0]["level"] == PROBLEMS[0].level
    assert records["lessons"] == [{"lesson_id": 4, "time": records["lessons"][0]["time"], "title": "Liberties"}]


def test_game_list_says_when_each_game_started(client):
    register(client)
    client.post("/api/games", json={"level": "4d"})
    game = client.get("/api/games").json()[0]
    assert game["created_at"] > 0


def test_time_control_and_clocks_are_saved_with_the_game(client):
    register(client)
    game_id = client.post("/api/games", json={"level": "4d", "time_control": "blitz"}).json()["id"]
    clock = {"black": {"main": 512.5, "periods": 3}, "white": {"main": 0, "periods": 2}}
    client.put(f"/api/games/{game_id}", json={"moves": [{"x": 15, "y": 3}, {"x": 3, "y": 15}], "status": "playing", "clock": clock})
    game = client.get(f"/api/games/{game_id}").json()
    assert game["time_control"] == "blitz" and game["clock"] == clock
    assert client.get("/api/games").json()[0]["time_control"] == "blitz"


def test_unknown_time_control_is_rejected(client):
    register(client)
    assert client.post("/api/games", json={"level": "4d", "time_control": "bullet"}).status_code == 422


def test_board_size_is_saved_with_the_game(client):
    register(client)
    game_id = client.post("/api/games", json={"level": "5k", "size": 9}).json()["id"]
    client.put(f"/api/games/{game_id}", json={"moves": [{"x": 4, "y": 4}], "status": "playing"})
    assert client.get("/api/games").json()[0]["size"] == 9
    game = client.get(f"/api/games/{game_id}").json()
    assert game["size"] == 9 and len(game["board"]) == 9 and game["board"][4][4] == "B"
    # A move off the 9×9 board cannot be saved into it.
    assert client.put(f"/api/games/{game_id}", json={"moves": [{"x": 15, "y": 3}], "status": "playing"}).status_code == 422


def test_unknown_board_size_cannot_start_a_game(client):
    register(client)
    assert client.post("/api/games", json={"level": "5k", "size": 11}).status_code == 422


# ---------- The mistake list ----------

def test_mistake_list_keeps_what_the_player_adds_newest_first_until_they_take_it_off(client):
    register(client)
    first, second = PROBLEMS[0].problem_id, PROBLEMS[1].problem_id
    client.post("/api/progress", json={"missed": [first]})
    progress = client.post("/api/progress", json={"missed": [second]}).json()
    assert progress["missed"] == [second, first]
    progress = client.post("/api/progress", json={"solved": [second]}).json()
    assert progress["missed"] == [second, first]  # solving a problem doesn't take it off the list
    progress = client.post("/api/progress", json={"unmissed": [second]}).json()
    assert progress["missed"] == [first]


def test_adding_a_problem_again_moves_it_to_the_front(client):
    register(client)
    first, second = PROBLEMS[0].problem_id, PROBLEMS[1].problem_id
    for problem_id in (first, second, first):
        progress = client.post("/api/progress", json={"missed": [problem_id]}).json()
    assert progress["missed"] == [first, second]


def test_mistake_list_follows_the_account_to_another_browser(client):
    register(client)
    client.post("/api/progress", json={"missed": [PROBLEMS[2].problem_id, 999_999_999]})  # unknown ids are ignored
    other_browser = TestClient(app)
    other_browser.post("/api/login", json={"username": "lingxi", "password": "weiqi4dan"})
    assert other_browser.get("/api/progress").json()["missed"] == [PROBLEMS[2].problem_id]


def test_problem_list_by_ids_keeps_the_order_given(client):
    ids = [PROBLEMS[5].problem_id, PROBLEMS[1].problem_id, 999_999_999]
    listed = client.get(f"/api/problems?ids={ids[0]},{ids[1]},{ids[2]}").json()
    assert [problem["id"] for problem in listed] == ids[:2]
    assert client.get("/api/problems?ids=abc").status_code == 422


def test_problems_page_lets_players_choose_regular_mistake_list_or_speed_mode(client):
    page = client.get("/").text
    script = client.get("/static/app.js").text
    assert "problems-mistakes-button" not in page
    for view in ("regular", "mistakes", "speed"):
        assert f'data-practice-view="{view}"' in page
    assert 'id="mistake-list-toggle"' in page and 'id="speed-start-button"' in page
    assert "markProblemMissed" not in script  # nothing is added to the list without the player choosing it
    assert 'id="mistake-type-chips"' in page


# ---------- Speed mode ----------

def test_problems_page_offers_speed_mode_with_a_timer_and_a_score_page(client):
    page = client.get("/").text
    for element in ('id="speed-start-button"', 'id="speed-bar"', 'id="speed-result-screen"', 'id="speed-stop-button"'):
        assert element in page
    script = client.get("/static/app.js").text
    assert "const SPEED_SECONDS = 30;" in script
    assert 't("{score} of {total} solved in time"' in script


def test_each_account_remembers_its_own_page_tours(client):
    register(client)
    assert client.get("/api/progress").json()["tours"] == []
    progress = client.post("/api/progress", json={"tours": ["joseki", "not-a-tour"]}).json()
    assert progress["tours"] == ["joseki"]  # unknown names are dropped
    client.post("/api/logout")
    register(client, username="second_player")
    assert client.get("/api/progress").json()["tours"] == []  # a new account starts with none seen
