"""Accounts, saved progress, and cached game-review results, stored in a SQLite database.

Passwords are never stored: only a salted scrypt hash. Logins are kept with a
random session token in a cookie; the database stores only a hash of it, so a
copy of the database cannot be used to log in.
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from datetime import date
from pathlib import Path
from typing import Literal, get_args

from gomind.matches import new_code

DEFAULT_DATABASE = Path(__file__).resolve().parent.parent / "instance" / "gomind.db"
SESSION_SECONDS = 30 * 24 * 60 * 60  # stay logged in for 30 days
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,20}$")
MIN_PASSWORD_LENGTH = 8
GENDERS = ("", "female", "male", "other", "prefer_not_to_say")
RANKS = [f"{n}k" for n in range(9, 0, -1)] + [f"{n}d" for n in range(1, 10)]
MAX_DISPLAY_NAME = 30
MAX_PHOTO_BYTES = 2 * 1024 * 1024
VISIT_GAP_SECONDS = 30 * 60
LessonMark = Literal["finished", "understood", "confused"]  # what a player can say about a lesson
LESSON_MARKS = get_args(LessonMark)
# Pet: what practice earns, and how fast fullness and mood go down (points per hour).
COINS_PER_PROBLEM = 10
COINS_PER_LESSON = 5
COINS_PER_GAME = 20
COINS_PER_JOSEKI = 10
MIN_MOVES_FOR_GAME_COINS = 30
FULLNESS_LOSS_PER_HOUR = 4
MOOD_LOSS_PER_HOUR = 3
MAX_PET_NAME = 12
FOODS = {
    # food: price in coins, fullness gained, mood gained
    "fish": (10, 25, 8),
    "chicken": (15, 35, 10),
    "carrot": (5, 12, 3),
    "strawberry": (6, 8, 10),
    "cake": (20, 15, 25),
    "milk": (6, 15, 5),
}
PLAYS = {"pet": 3, "ball": 10}  # mood gained  # activity this close together counts as the same visit
# Photo types we accept, recognised by the first bytes of the file (never trust the file name).
PHOTO_SIGNATURES = {
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
    b"GIF87a": "image/gif",
    b"GIF89a": "image/gif",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash BLOB NOT NULL,
    salt BLOB NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS solved_problems (
    user_id INTEGER NOT NULL REFERENCES users(id),
    problem_id INTEGER NOT NULL,
    solved_at REAL NOT NULL,
    PRIMARY KEY (user_id, problem_id)
);
CREATE TABLE IF NOT EXISTS missed_problems (
    user_id INTEGER NOT NULL REFERENCES users(id),
    problem_id INTEGER NOT NULL,
    missed_at REAL NOT NULL,
    PRIMARY KEY (user_id, problem_id)
);
CREATE TABLE IF NOT EXISTS finished_lessons (
    user_id INTEGER NOT NULL REFERENCES users(id),
    lesson_id INTEGER NOT NULL,
    finished_at REAL,
    PRIMARY KEY (user_id, lesson_id)
);
CREATE TABLE IF NOT EXISTS lesson_marks (
    user_id INTEGER NOT NULL REFERENCES users(id),
    lesson_id INTEGER NOT NULL,
    mark TEXT NOT NULL,
    PRIMARY KEY (user_id, lesson_id)
);
CREATE TABLE IF NOT EXISTS preferences (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    experienced INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    display_name TEXT NOT NULL DEFAULT '',
    gender TEXT NOT NULL DEFAULT '',
    birth_date TEXT NOT NULL DEFAULT '',
    photo BLOB,
    photo_type TEXT NOT NULL DEFAULT '',
    rank TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS visits (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    last_seen REAL NOT NULL,
    previous_visit REAL
);
CREATE TABLE IF NOT EXISTS pets (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    name TEXT NOT NULL DEFAULT '',
    fullness REAL NOT NULL DEFAULT 70,
    mood REAL NOT NULL DEFAULT 70,
    coins INTEGER NOT NULL DEFAULT 30,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS rewarded_games (
    game_id INTEGER PRIMARY KEY REFERENCES games(id)
);
CREATE TABLE IF NOT EXISTS analysis_cache (
    key TEXT PRIMARY KEY,
    result TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS learned_joseki (
    user_id INTEGER NOT NULL REFERENCES users(id),
    joseki TEXT NOT NULL,
    learned_at REAL NOT NULL,
    PRIMARY KEY (user_id, joseki)
);
CREATE TABLE IF NOT EXISTS tours_seen (
    user_id INTEGER NOT NULL REFERENCES users(id),
    tour TEXT NOT NULL,
    seen_at REAL NOT NULL,
    PRIMARY KEY (user_id, tour)
);
CREATE TABLE IF NOT EXISTS joseki_mistakes (
    user_id INTEGER NOT NULL REFERENCES users(id),
    joseki TEXT NOT NULL,
    added_at REAL NOT NULL,
    PRIMARY KEY (user_id, joseki)
);
CREATE TABLE IF NOT EXISTS pro_game_progress (
    user_id INTEGER NOT NULL REFERENCES users(id),
    game_id TEXT NOT NULL,
    step INTEGER NOT NULL,
    furthest INTEGER NOT NULL,
    updated_at REAL NOT NULL,
    PRIMARY KEY (user_id, game_id)
);
CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    level TEXT NOT NULL,
    moves TEXT NOT NULL,
    status TEXT NOT NULL,
    result TEXT NOT NULL DEFAULT '',
    time_control TEXT NOT NULL DEFAULT '',
    clock TEXT NOT NULL DEFAULT '',
    size INTEGER NOT NULL DEFAULT 19,
    opponent TEXT NOT NULL DEFAULT '',
    color TEXT NOT NULL DEFAULT 'B',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    black_id INTEGER NOT NULL REFERENCES users(id),
    white_id INTEGER REFERENCES users(id),
    size INTEGER NOT NULL,
    time_control TEXT NOT NULL,
    moves TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'waiting',
    clock TEXT NOT NULL DEFAULT '',
    turn_started_at REAL,
    winner TEXT NOT NULL DEFAULT '',
    reason TEXT NOT NULL DEFAULT '',
    margin REAL NOT NULL DEFAULT 0,
    ownership TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
"""


class AccountError(Exception):
    """A problem the player can fix, like a taken username or a wrong password.

    Keeps the English template and its values so the message can be translated.
    """

    def __init__(self, template: str, **values):
        super().__init__(template.format(**values))
        self.template, self.values = template, values


def hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()



class Result:
    """The rows of a finished query, used like a sqlite3 cursor."""

    def __init__(self, rows: list, lastrowid: int | None, rowcount: int):
        self.rows = rows
        self.lastrowid = lastrowid
        self.rowcount = rowcount

    def __iter__(self):
        return iter(self.rows)

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self) -> list:
        return self.rows

class Database:
    def __init__(self, path: Path | str | None = None):
        self.path = Path(path or os.environ.get("GOMIND_DATABASE", DEFAULT_DATABASE))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.connection = sqlite3.connect(self.path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        with self.lock, self.connection:
            self.connection.executescript(SCHEMA)
            self._add_missing_columns()

    def _add_missing_columns(self) -> None:
        """Databases made by older versions get new columns added (their data is kept)."""
        columns = {row[1] for row in self.connection.execute("PRAGMA table_info(profiles)")}
        if "rank" not in columns:
            self.connection.execute("ALTER TABLE profiles ADD COLUMN rank TEXT NOT NULL DEFAULT ''")
        columns = {row[1] for row in self.connection.execute("PRAGMA table_info(games)")}
        if "time_control" not in columns:
            self.connection.execute("ALTER TABLE games ADD COLUMN time_control TEXT NOT NULL DEFAULT ''")
        if "clock" not in columns:
            self.connection.execute("ALTER TABLE games ADD COLUMN clock TEXT NOT NULL DEFAULT ''")
        if "size" not in columns:
            self.connection.execute("ALTER TABLE games ADD COLUMN size INTEGER NOT NULL DEFAULT 19")
        if "opponent" not in columns:
            self.connection.execute("ALTER TABLE games ADD COLUMN opponent TEXT NOT NULL DEFAULT ''")
        if "color" not in columns:
            self.connection.execute("ALTER TABLE games ADD COLUMN color TEXT NOT NULL DEFAULT 'B'")
        columns = {row[1] for row in self.connection.execute("PRAGMA table_info(finished_lessons)")}
        if "finished_at" not in columns:
            self.connection.execute("ALTER TABLE finished_lessons ADD COLUMN finished_at REAL")

    def run(self, sql: str, parameters: tuple = ()) -> "Result":
        # The rows are read while the lock is held: requests run in parallel threads that share
        # one connection, and reading later could return rows from another thread's query.
        with self.lock, self.connection:
            cursor = self.connection.execute(sql, parameters)
            return Result(cursor.fetchall(), cursor.lastrowid, cursor.rowcount)

    # ---------- Accounts ----------

    def register(self, username: str, password: str) -> int:
        username = username.strip()
        if not USERNAME_PATTERN.match(username):
            raise AccountError("Usernames are 3–20 letters, numbers, or underscores.")
        if len(password) < MIN_PASSWORD_LENGTH:
            raise AccountError("Passwords need at least {count} characters.", count=MIN_PASSWORD_LENGTH)
        salt = secrets.token_bytes(16)
        try:
            cursor = self.run(
                "INSERT INTO users (username, password_hash, salt, created_at) VALUES (?, ?, ?, ?)",
                (username, hash_password(password, salt), salt, time.time()),
            )
        except sqlite3.IntegrityError as error:
            raise AccountError("That username is taken. Please choose another.") from error
        return cursor.lastrowid

    def check_password(self, username: str, password: str) -> dict:
        """Return the user (id and username as registered) if the password is right."""
        row = self.run(
            "SELECT id, username, password_hash, salt FROM users WHERE username = ?", (username.strip(),)
        ).fetchone()
        if row is None or not hmac.compare_digest(hash_password(password, row["salt"]), row["password_hash"]):
            raise AccountError("Wrong username or password.")
        return {"id": row["id"], "username": row["username"]}

    def start_session(self, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        self.run(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
            (hash_token(token), user_id, time.time() + SESSION_SECONDS),
        )
        return token

    def end_session(self, token: str) -> None:
        self.run("DELETE FROM sessions WHERE token_hash = ?", (hash_token(token),))

    def user_for_session(self, token: str | None) -> dict | None:
        if not token:
            return None
        row = self.run(
            "SELECT users.id, users.username FROM sessions JOIN users ON users.id = sessions.user_id "
            "WHERE token_hash = ? AND expires_at > ?",
            (hash_token(token), time.time()),
        ).fetchone()
        return {"id": row["id"], "username": row["username"]} if row else None

    # ---------- Progress ----------

    def solved_problems(self, user_id: int) -> list[int]:
        rows = self.run("SELECT problem_id FROM solved_problems WHERE user_id = ? ORDER BY solved_at", (user_id,))
        return [row["problem_id"] for row in rows]

    def mark_solved(self, user_id: int, problem_ids: list[int]) -> None:
        for problem_id in problem_ids:
            cursor = self.run(
                "INSERT OR IGNORE INTO solved_problems (user_id, problem_id, solved_at) VALUES (?, ?, ?)",
                (user_id, problem_id, time.time()),
            )
            if cursor.rowcount:  # only a first solve earns coins
                self.reward(user_id, COINS_PER_PROBLEM, mood=5)

    def missed_problems(self, user_id: int) -> list[int]:
        """The player's mistake list: problems they added, most recently added first."""
        rows = self.run(
            "SELECT problem_id FROM missed_problems WHERE user_id = ? ORDER BY missed_at DESC, problem_id", (user_id,))
        return [row["problem_id"] for row in rows]

    def mark_missed(self, user_id: int, problem_ids: list[int]) -> None:
        for problem_id in problem_ids:
            self.run(
                "INSERT OR REPLACE INTO missed_problems (user_id, problem_id, missed_at) VALUES (?, ?, ?)",
                (user_id, problem_id, time.time()),
            )

    def remove_missed(self, user_id: int, problem_ids: list[int]) -> None:
        for problem_id in problem_ids:
            self.run("DELETE FROM missed_problems WHERE user_id = ? AND problem_id = ?", (user_id, problem_id))

    def finished_lessons(self, user_id: int) -> list[int]:
        rows = self.run("SELECT lesson_id FROM finished_lessons WHERE user_id = ? ORDER BY lesson_id", (user_id,))
        return [row["lesson_id"] for row in rows]

    def mark_lessons(self, user_id: int, lesson_ids: list[int]) -> None:
        for lesson_id in lesson_ids:
            cursor = self.run(
                "INSERT OR IGNORE INTO finished_lessons (user_id, lesson_id, finished_at) VALUES (?, ?, ?)",
                (user_id, lesson_id, time.time()),
            )
            if cursor.rowcount:
                self.reward(user_id, COINS_PER_LESSON, mood=3)

    def lesson_marks(self, user_id: int) -> dict[int, str]:
        rows = self.run("SELECT lesson_id, mark FROM lesson_marks WHERE user_id = ?", (user_id,))
        return {row["lesson_id"]: row["mark"] for row in rows}

    def set_lesson_marks(self, user_id: int, marks: dict[int, str]) -> None:
        """The player's own note on each lesson: finished, understood, or confused."""
        for lesson_id, mark in marks.items():
            if mark not in LESSON_MARKS:
                raise AccountError("Unknown lesson mark.")
            self.run(
                "INSERT INTO lesson_marks (user_id, lesson_id, mark) VALUES (?, ?, ?) "
                "ON CONFLICT (user_id, lesson_id) DO UPDATE SET mark = excluded.mark",
                (user_id, lesson_id, mark),
            )

    def learned_joseki(self, user_id: int) -> list[str]:
        rows = self.run("SELECT joseki FROM learned_joseki WHERE user_id = ? ORDER BY learned_at", (user_id,))
        return [row["joseki"] for row in rows]

    def save_pro_progress(self, user_id: int, game_id: str, step: int) -> None:
        """Remember the move a player stopped at in a pro game, and the furthest move they reached."""
        self.run(
            "INSERT INTO pro_game_progress (user_id, game_id, step, furthest, updated_at) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT (user_id, game_id) DO UPDATE SET step = excluded.step, "
            "furthest = MAX(furthest, excluded.step), updated_at = excluded.updated_at",
            (user_id, game_id, step, step, time.time()),
        )

    def pro_progress(self, user_id: int) -> dict[str, dict]:
        rows = self.run("SELECT game_id, step, furthest FROM pro_game_progress WHERE user_id = ?", (user_id,))
        return {row["game_id"]: {"step": row["step"], "furthest": row["furthest"]} for row in rows}

    def mark_joseki(self, user_id: int, keys: list[str]) -> None:
        for key in keys:
            cursor = self.run(
                "INSERT OR IGNORE INTO learned_joseki (user_id, joseki, learned_at) VALUES (?, ?, ?)",
                (user_id, key, time.time()),
            )
            if cursor.rowcount:
                self.reward(user_id, COINS_PER_JOSEKI, mood=5)

    def tours_seen(self, user_id: int) -> list[str]:
        """The page tours this account has already been shown, so each shows once per account."""
        rows = self.run("SELECT tour FROM tours_seen WHERE user_id = ? ORDER BY seen_at", (user_id,))
        return [row["tour"] for row in rows]

    def mark_tours_seen(self, user_id: int, tours: list[str]) -> None:
        for tour in tours:
            self.run("INSERT OR IGNORE INTO tours_seen (user_id, tour, seen_at) VALUES (?, ?, ?)",
                     (user_id, tour, time.time()))

    def joseki_mistakes(self, user_id: int) -> list[str]:
        """The player's joseki mistake list, most recently added first."""
        rows = self.run("SELECT joseki FROM joseki_mistakes WHERE user_id = ? ORDER BY added_at DESC, joseki", (user_id,))
        return [row["joseki"] for row in rows]

    def add_joseki_mistakes(self, user_id: int, keys: list[str]) -> None:
        for key in keys:
            self.run(
                "INSERT OR REPLACE INTO joseki_mistakes (user_id, joseki, added_at) VALUES (?, ?, ?)",
                (user_id, key, time.time()),
            )

    def remove_joseki_mistakes(self, user_id: int, keys: list[str]) -> None:
        for key in keys:
            self.run("DELETE FROM joseki_mistakes WHERE user_id = ? AND joseki = ?", (user_id, key))

    def exercise_history(self, user_id: int) -> dict:
        """When each problem was solved and each lesson step finished (older lesson steps have no time)."""
        problems = self.run("SELECT problem_id, solved_at FROM solved_problems WHERE user_id = ?", (user_id,))
        lessons = self.run("SELECT lesson_id, finished_at FROM finished_lessons WHERE user_id = ?", (user_id,))
        return {
            "problems": [{"problem_id": row["problem_id"], "time": row["solved_at"]} for row in problems],
            "lessons": [{"lesson_id": row["lesson_id"], "time": row["finished_at"]} for row in lessons],
        }

    def is_experienced(self, user_id: int) -> bool:
        """True if the player said they already play Go (so the site opens on the level page)."""
        row = self.run("SELECT experienced FROM preferences WHERE user_id = ?", (user_id,)).fetchone()
        return bool(row and row["experienced"])

    def set_experienced(self, user_id: int, experienced: bool) -> None:
        self.run(
            "INSERT INTO preferences (user_id, experienced) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET experienced = excluded.experienced",
            (user_id, int(experienced)),
        )

    # ---------- Profile ----------

    def record_visit(self, user_id: int) -> None:
        """Remember when the player was last here; a new visit starts after 30 minutes away."""
        now = time.time()
        row = self.run("SELECT last_seen FROM visits WHERE user_id = ?", (user_id,)).fetchone()
        if row is None:
            self.run("INSERT INTO visits (user_id, last_seen, previous_visit) VALUES (?, ?, NULL)", (user_id, now))
        elif now - row["last_seen"] > VISIT_GAP_SECONDS:
            self.run("UPDATE visits SET previous_visit = last_seen, last_seen = ? WHERE user_id = ?", (now, user_id))
        else:
            self.run("UPDATE visits SET last_seen = ? WHERE user_id = ?", (now, user_id))

    def profile(self, user_id: int) -> dict:
        user = self.run("SELECT username, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
        row = self.run(
            "SELECT display_name, gender, birth_date, rank, photo IS NOT NULL AS has_photo FROM profiles WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        visit = self.run("SELECT previous_visit FROM visits WHERE user_id = ?", (user_id,)).fetchone()
        games = self.run("SELECT COUNT(*) AS played FROM games WHERE user_id = ?", (user_id,)).fetchone()
        return {
            "username": user["username"],
            "display_name": row["display_name"] if row else "",
            "gender": row["gender"] if row else "",
            "birth_date": row["birth_date"] if row else "",
            "rank": row["rank"] if row else "",
            "has_photo": bool(row and row["has_photo"]),
            "member_since": user["created_at"],
            "last_visit": visit["previous_visit"] if visit else None,
            "solved": len(self.solved_problems(user_id)),
            "lessons": len(self.finished_lessons(user_id)),
            "games_played": games["played"],
        }

    def update_profile(self, user_id: int, display_name: str, gender: str, birth_date: str) -> None:
        display_name = " ".join(display_name.split())
        if len(display_name) > MAX_DISPLAY_NAME:
            raise AccountError("Names can be at most {count} characters.", count=MAX_DISPLAY_NAME)
        if gender not in GENDERS:
            raise AccountError("Please choose one of the gender options.")
        if birth_date:
            try:
                born = date.fromisoformat(birth_date)
            except ValueError as error:
                raise AccountError("Please enter a real date of birth.") from error
            if not date(1900, 1, 1) <= born <= date.today():
                raise AccountError("Please enter a real date of birth.")
        self.run(
            "INSERT INTO profiles (user_id, display_name, gender, birth_date) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET display_name = excluded.display_name, "
            "gender = excluded.gender, birth_date = excluded.birth_date",
            (user_id, display_name, gender, birth_date),
        )

    def set_rank(self, user_id: int, rank: str) -> None:
        """The player's own level, like "5k" or "3d" ("" for not set)."""
        if rank and rank not in RANKS:
            raise AccountError("Please choose a level from 9 kyu to 9 dan.")
        self.run("INSERT OR IGNORE INTO profiles (user_id) VALUES (?)", (user_id,))
        self.run("UPDATE profiles SET rank = ? WHERE user_id = ?", (rank, user_id))

    def set_photo(self, user_id: int, data: bytes | None) -> None:
        """Save a profile photo after checking it really is a small image; None removes it."""
        photo_type = ""
        if data is not None:
            if len(data) > MAX_PHOTO_BYTES:
                raise AccountError("Photos can be at most 2 MB.")
            photo_type = next((kind for signature, kind in PHOTO_SIGNATURES.items() if data.startswith(signature)), "")
            if not photo_type and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
                photo_type = "image/webp"
            if not photo_type:
                raise AccountError("Please choose a PNG, JPEG, GIF, or WebP image.")
        self.run("INSERT OR IGNORE INTO profiles (user_id) VALUES (?)", (user_id,))
        self.run("UPDATE profiles SET photo = ?, photo_type = ? WHERE user_id = ?", (data, photo_type, user_id))

    def photo(self, user_id: int) -> tuple[bytes, str] | None:
        row = self.run("SELECT photo, photo_type FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
        return (row["photo"], row["photo_type"]) if row and row["photo"] else None

    # ---------- Games ----------

    def create_game(self, user_id: int, level: str, time_control: str = "", size: int = 19) -> int:
        now = time.time()
        cursor = self.run(
            "INSERT INTO games (user_id, level, moves, status, time_control, size, created_at, updated_at) "
            "VALUES (?, ?, '[]', 'playing', ?, ?, ?, ?)",
            (user_id, level, time_control, size, now, now),
        )
        return cursor.lastrowid

    def save_game(self, user_id: int, game_id: int, moves: list, status: str, result: str, clock: dict | None = None) -> None:
        cursor = self.run(
            "UPDATE games SET moves = ?, status = ?, result = ?, clock = ?, updated_at = ? WHERE id = ? AND user_id = ?",
            (json.dumps(moves), status, result, json.dumps(clock) if clock else "", time.time(), game_id, user_id),
        )
        if cursor.rowcount == 0:
            raise AccountError("That game was not found.")
        if status == "ended" and len(moves) >= MIN_MOVES_FOR_GAME_COINS:
            first_time = self.run("INSERT OR IGNORE INTO rewarded_games (game_id) VALUES (?)", (game_id,)).rowcount
            if first_time:
                self.reward(user_id, COINS_PER_GAME, mood=10)

    def game(self, user_id: int, game_id: int) -> dict:
        row = self.run("SELECT * FROM games WHERE id = ? AND user_id = ?", (game_id, user_id)).fetchone()
        if row is None:
            raise AccountError("That game was not found.")
        return self._game_dict(row)

    def games(self, user_id: int) -> list[dict]:
        rows = self.run("SELECT * FROM games WHERE user_id = ? ORDER BY updated_at DESC", (user_id,))
        return [self._game_dict(row) for row in rows]

    def save_finished_match(self, match: dict, result: str) -> None:
        """Put a game between two people into both players' records."""
        now = time.time()
        players = [(match["black_id"], match["white_id"], "B"), (match["white_id"], match["black_id"], "W")]
        for user_id, opponent_id, color in players:
            self.run(
                "INSERT INTO games (user_id, level, moves, status, result, time_control, size, opponent, color, "
                "created_at, updated_at) VALUES (?, 'human', ?, 'ended', ?, ?, ?, ?, ?, ?, ?)",
                (user_id, json.dumps(match["moves"]), result, match["time_control"], match["size"],
                 self.display_name(opponent_id), color, match["created_at"], now),
            )

    def display_name(self, user_id: int) -> str:
        row = self.run(
            "SELECT users.username, profiles.display_name FROM users LEFT JOIN profiles ON profiles.user_id = users.id "
            "WHERE users.id = ?",
            (user_id,),
        ).fetchone()
        return (row["display_name"] or row["username"]) if row else ""

    # ---------- Games between two people ----------

    def create_match(self, black_id: int, size: int, time_control: str, clock: dict | None) -> dict:
        now = time.time()
        while True:
            code = new_code()
            try:
                self.run(
                    "INSERT INTO matches (code, black_id, size, time_control, clock, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (code, black_id, size, time_control, json.dumps(clock) if clock else "", now, now),
                )
            except sqlite3.IntegrityError:
                continue  # that code is taken (very unlikely); make another
            return self.match_by_code(code)

    def match(self, match_id: int) -> dict | None:
        row = self.run("SELECT * FROM matches WHERE id = ?", (match_id,)).fetchone()
        return self._match_dict(row) if row else None

    def match_by_code(self, code: str) -> dict | None:
        row = self.run("SELECT * FROM matches WHERE code = ?", (code,)).fetchone()
        return self._match_dict(row) if row else None

    def join_match(self, match_id: int, white_id: int) -> bool:
        """Take the empty White seat. False if someone else got there first."""
        now = time.time()
        cursor = self.run(
            "UPDATE matches SET white_id = ?, status = 'playing', turn_started_at = ?, updated_at = ? "
            "WHERE id = ? AND white_id IS NULL AND status = 'waiting'",
            (white_id, now, now, match_id),
        )
        return cursor.rowcount == 1

    def update_match(self, match: dict) -> None:
        self.run(
            "UPDATE matches SET moves = ?, status = ?, clock = ?, turn_started_at = ?, winner = ?, reason = ?, "
            "margin = ?, ownership = ?, updated_at = ? WHERE id = ?",
            (json.dumps(match["moves"]), match["status"], json.dumps(match["clock"]) if match["clock"] else "",
             match["turn_started_at"], match["winner"], match["reason"], match["margin"],
             json.dumps(match["ownership"]) if match["ownership"] else "", time.time(), match["id"]),
        )

    def open_matches(self, user_id: int) -> list[dict]:
        """This player's games that are waiting for an opponent or still being played, newest first."""
        rows = self.run(
            "SELECT * FROM matches WHERE (black_id = ? OR white_id = ?) AND status != 'ended' ORDER BY updated_at DESC",
            (user_id, user_id),
        )
        return [self._match_dict(row) for row in rows]

    @staticmethod
    def _match_dict(row: sqlite3.Row) -> dict:
        return {
            key: row[key] for key in (
                "id", "code", "black_id", "white_id", "size", "time_control", "status", "turn_started_at",
                "winner", "reason", "margin", "created_at", "updated_at",
            )
        } | {
            "moves": [tuple(move) if move else None for move in json.loads(row["moves"])],
            "clock": json.loads(row["clock"]) if row["clock"] else None,
            "ownership": json.loads(row["ownership"]) if row["ownership"] else None,
        }

    # ---------- Pet ----------

    def pet(self, user_id: int) -> dict:
        """The pet now: fullness and mood go down a little every hour since it was last updated."""
        now = time.time()
        # OR IGNORE: two requests at the same moment must not both try to create the pet.
        self.run("INSERT OR IGNORE INTO pets (user_id, updated_at) VALUES (?, ?)", (user_id, now))
        row = self.run("SELECT * FROM pets WHERE user_id = ?", (user_id,)).fetchone()
        hours = max(0.0, (now - row["updated_at"]) / 3600)
        fullness = max(0.0, row["fullness"] - FULLNESS_LOSS_PER_HOUR * hours)
        mood = max(0.0, row["mood"] - MOOD_LOSS_PER_HOUR * hours)
        self.run("UPDATE pets SET fullness = ?, mood = ?, updated_at = ? WHERE user_id = ?", (fullness, mood, now, user_id))
        return {"name": row["name"], "fullness": round(fullness), "mood": round(mood), "coins": row["coins"]}

    def _change_pet(self, user_id: int, coins: int = 0, fullness: float = 0, mood: float = 0) -> dict:
        self.pet(user_id)  # bring the values up to date first
        self.run(
            "UPDATE pets SET coins = coins + ?, fullness = MIN(100, fullness + ?), mood = MIN(100, mood + ?) WHERE user_id = ?",
            (coins, fullness, mood, user_id),
        )
        return self.pet(user_id)

    def reward(self, user_id: int, coins: int, mood: float = 0) -> None:
        self._change_pet(user_id, coins=coins, mood=mood)

    def feed_pet(self, user_id: int, food: str) -> dict:
        if food not in FOODS:
            raise AccountError("Your pet doesn't know that food.")
        price, fullness, mood = FOODS[food]
        pet = self.pet(user_id)
        if pet["fullness"] >= 95:
            raise AccountError("I can't eat anymore.")
        if pet["coins"] < price:
            raise AccountError("Not enough coins. Solve problems or play a game to earn more.")
        return self._change_pet(user_id, coins=-price, fullness=fullness, mood=mood)

    def play_with_pet(self, user_id: int, play: str) -> dict:
        if play not in PLAYS:
            raise AccountError("Your pet doesn't know that game.")
        return self._change_pet(user_id, mood=PLAYS[play])

    def rename_pet(self, user_id: int, name: str) -> dict:
        name = " ".join(name.split())
        if len(name) > MAX_PET_NAME:
            raise AccountError("Pet names can be at most {count} characters.", count=MAX_PET_NAME)
        self.pet(user_id)
        self.run("UPDATE pets SET name = ? WHERE user_id = ?", (name, user_id))
        return self.pet(user_id)

    # ---------- Review analysis cache ----------

    def cached_analysis(self, key: str) -> dict | None:
        row = self.run("SELECT result FROM analysis_cache WHERE key = ?", (key,)).fetchone()
        return json.loads(row["result"]) if row else None

    def save_analysis(self, key: str, result: dict) -> None:
        self.run("INSERT OR REPLACE INTO analysis_cache (key, result) VALUES (?, ?)", (key, json.dumps(result)))

    @staticmethod
    def _game_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "level": row["level"],
            "moves": json.loads(row["moves"]),
            "status": row["status"],
            "result": row["result"],
            "time_control": row["time_control"],
            "size": row["size"],
            "opponent": row["opponent"],
            "color": row["color"],
            "clock": json.loads(row["clock"]) if row["clock"] else None,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
