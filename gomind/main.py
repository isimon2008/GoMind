"""Web server: serves the page and answers the browser's questions about moves."""

import hashlib
import json
import os
import random
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import Cookie, Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from gomind.accounts import FOODS, MAX_PHOTO_BYTES, SESSION_SECONDS, AccountError, Database, LessonMark
from gomind.engine import (
    ANALYZER,
    BEGINNER_MOVE_RATES,
    BOARD_SIZES,
    COUNT_AFTER_MOVES,
    ENGINE,
    STAND_IN_ENGINE,
    Analyzer,
    KOMI,
    EngineUnavailable,
    KataGo,
    beginner_move,
    gtp_point,
    point_from_gtp,
    replay,
)
from gomind.tutorials import TUTORIAL_SIZE, TUTORIALS, check_tutorial_move, tutorial_frames
from gomind.helper import HELPER, MAX_QUESTION_CHARS, NO_QUESTION, TOO_LONG, TOO_MANY, Helper, HelperUnavailable
from gomind.demos import DEMOS, demo_frames, demo_view
from gomind.intro import GOAL as INTRO_GOAL, INTRO_SIZE, intro_frames
from gomind.lessons import (
    COURSES,
    LESSONS,
    RULES,
    Lesson,
    check_lesson_answer,
    check_lesson_move,
    lesson_problem_id,
)
from gomind.pro_games import PRO_GAMES
from gomind.problems import (
    CATEGORIES,
    CLASSICAL_CATEGORIES,
    LEVELS,
    PROBLEMS,
    PROBLEMS_BY_ID,
    Problem,
    answer_sequence,
    check_problem_moves,
    daily_problem,
    problem_preview,
    problem_view,
    zoom_view,
)
from gomind.joseki import FAMILIES, JOSEKI, LEVELS as JOSEKI_LEVELS, VIEW as JOSEKI_VIEW
from gomind.joseki_book import known_joseki_moves, known_joseki_rate, unknown_joseki_moves
from gomind.matches import SIDES, TIME_CONTROLS, new_clock, normalize_code, spend, turn_color, two_passes
from gomind.rules import BLACK, WHITE, Board, IllegalMove, area_score
from gomind.techniques import life_status
from gomind.translations import LANGUAGES, tr

STATIC_DIR = Path(__file__).parent / "static"

load_dotenv(Path(__file__).parent.parent / ".env")  # secrets such as ANTHROPIC_API_KEY, never committed

app = FastAPI(title="GoMind")
random_source = random.Random()  # decides when weak AI levels play a beginner's move; tests seed it
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def always_check_for_updates(request, call_next):
    """Browsers must ask whether the page, styles, and scripts changed, so updates show up right away."""
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


class Move(BaseModel):
    x: int = Field(ge=0, le=18)
    y: int = Field(ge=0, le=18)


class QuizAnswer(BaseModel):
    choice: int = Field(ge=0, le=10)


class GameRequest(BaseModel):
    level: str
    size: int = 19  # 9, 13, or 19
    # The whole game so far, Black first; null means pass.
    moves: list[Move | None] = Field(min_length=1, max_length=800)


class GamePosition(BaseModel):
    moves: list[Move | None] = Field(max_length=800)
    size: int = 19


class AnalysisRequest(BaseModel):
    # A position, as the moves from the start (Black first); null means pass.
    moves: list[Move | None] = Field(max_length=800)
    size: int = 19


class Credentials(BaseModel):
    username: str = Field(max_length=50)
    password: str = Field(max_length=200)


PAGE_TOURS = {"menu", "course", "problems", "joseki", "ai", "friends", "pros"}  # the robot tours in static/tour.js


class ProgressUpdate(BaseModel):
    solved: list[int] = Field(default_factory=list, max_length=2000)
    missed: list[int] = Field(default_factory=list, max_length=2000)  # problems added to the mistake list
    unmissed: list[int] = Field(default_factory=list, max_length=2000)  # problems taken off the mistake list
    lessons: list[int] = Field(default_factory=list, max_length=200)
    experienced: bool | None = None  # the player's answer to "Are you new to Go?", if it changed
    joseki: list[str] = Field(default_factory=list, max_length=200)  # joseki played through in practice
    joseki_missed: list[str] = Field(default_factory=list, max_length=200)  # joseki added to the mistake list
    joseki_unmissed: list[str] = Field(default_factory=list, max_length=200)  # joseki taken off it
    marks: dict[int, LessonMark] = Field(default_factory=dict, max_length=200)  # lesson id → the player's mark
    tours: list[str] = Field(default_factory=list, max_length=20)  # page tours the player has been shown


class ProfileUpdate(BaseModel):
    display_name: str = Field(default="", max_length=100)
    gender: str = Field(default="", max_length=30)
    birth_date: str = Field(default="", max_length=10)


class RankUpdate(BaseModel):
    rank: str = Field(max_length=3)


class PetFood(BaseModel):
    food: str = Field(max_length=20)


class PetPlay(BaseModel):
    play: str = Field(max_length=20)


class PetName(BaseModel):
    name: str = Field(max_length=50)


class NewGame(BaseModel):
    level: str
    size: int = 19
    # "", or one of the time controls: blitz, regular, slow ("" means no time limit).
    time_control: str = Field(default="", pattern="^(|blitz|regular|slow)$")


class PlayerClock(BaseModel):
    main: float = Field(ge=0, le=6 * 3600)  # seconds of main time left
    periods: int = Field(ge=0, le=10)  # byoyomi periods left


class GameClock(BaseModel):
    black: PlayerClock
    white: PlayerClock


class SavedGame(BaseModel):
    moves: list[Move | None] = Field(max_length=800)
    status: str = Field(pattern="^(playing|ended)$")
    result: str = Field(default="", max_length=300)
    clock: GameClock | None = None


class MoveSequence(BaseModel):
    moves: list[Move] = Field(min_length=1, max_length=50)


Translate = Callable[..., str]


def translator(x_gomind_language: str | None = Header(default=None)) -> Translate:
    """The page says which language it wants in an X-GoMind-Language header ("en" or "zh")."""
    lang = x_gomind_language if x_gomind_language in LANGUAGES else "en"
    return lambda text, **values: tr(text, lang, **values)


def find_lesson(lesson_id: int) -> Lesson:
    if lesson_id not in LESSONS:
        raise HTTPException(status_code=404, detail="No such lesson.")
    return LESSONS[lesson_id]


def find_problem(problem_id: int) -> Problem:
    if problem_id not in PROBLEMS_BY_ID:
        raise HTTPException(status_code=404, detail="No such problem.")
    return PROBLEMS_BY_ID[problem_id]


@app.get("/")
def home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/intro")
def get_intro(t: Translate = Depends(translator)) -> dict:
    """The "What is Go?" demo game, shown to new players before the first lesson."""
    return {"size": INTRO_SIZE, "goal": t(INTRO_GOAL), "frames": intro_frames(t)}


TutorialName = Literal["capture", "atari", "suicide"]


@app.get("/api/tutorials/{name}")
def get_tutorial(name: TutorialName, t: Translate = Depends(translator)) -> dict:
    """A one-minute beginner tutorial: its title, the goal of Go, and the animation."""
    tutorial = TUTORIALS[name]
    return {"title": t(tutorial.title), "goal": t(INTRO_GOAL), "frames": tutorial_frames(tutorial, t)}


@app.post("/api/tutorials/{name}/move")
def play_tutorial_move(name: TutorialName, move: Move, t: Translate = Depends(translator)) -> dict:
    if move.x >= TUTORIAL_SIZE or move.y >= TUTORIAL_SIZE:
        raise HTTPException(status_code=422, detail=t("That point is off the board."))
    return check_tutorial_move(TUTORIALS[name], move.x, move.y, t)


@app.get("/api/rules")
def list_rules(t: Translate = Depends(translator)) -> list[dict]:
    return [{"number": number, "title": t(title), "text": t(text)} for number, (title, text) in enumerate(RULES, 1)]


@app.get("/api/lessons")
def list_lessons(course: str = "rules", t: Translate = Depends(translator)) -> list[dict]:
    if course not in COURSES:
        raise HTTPException(status_code=404, detail="No such course.")
    return [
        {"id": lesson.lesson_id, "rule": lesson.rule, "title": t(lesson.title), "section": t(lesson.section)}
        for lesson in COURSES[course]
    ]


def describe_life(life: dict | None, t: Translate) -> dict | None:
    """Turn the solver's verdict into a sentence for the status line under the board."""
    if life is None:
        return None
    whose = "yours" if life["owner"] == "B" else "white"
    texts = {
        ("yours", "alive"): "✅ Your group is alive: it has two real eyes.",
        ("yours", "dead"): "❌ Your group is dead: it cannot make two eyes.",
        ("yours", "unsettled"): "⚠️ Not settled yet: your group lives only if you play the vital point first.",
        ("white", "alive"): "✅ White's group is alive.",
        ("white", "dead"): "❌ White's group is dead: it cannot make two eyes.",
        ("white", "unsettled"): "⚠️ Not settled yet: whoever plays the vital point first decides.",
    }
    space = ""
    if life["shape"]:
        shape_key = "{count} separate eyes" if life["status"] == "alive" and life["count"] >= 2 else life["shape"]
        shape = t(shape_key, count=life["count"], size=life["size"])
        named = shape_key not in ("one point", "two points", "five points", "{size} points", "{count} separate eyes",
                                  "{count} separate areas")
        template = "Eye space: {shape} ({size} points)." if named else "Eye space: {shape}."
        space = t(template, shape=shape, size=life["size"])
    return {"status": life["status"], "text": t(texts[(whose, life["status"])]), "eye_space": life["eye_space"], "space_text": space}


def lesson_view(lesson: Lesson, board: list, problem_id: int | None) -> dict | None:
    """Zoom in on small lesson positions; show the whole board when the lesson is about the board."""
    if problem_id:
        return problem_view(PROBLEMS_BY_ID[problem_id])
    stones = {(x, y) for y, row in enumerate(board) for x, point in enumerate(row) if point != "."}
    if not stones or lesson.size != 19:
        return None
    return zoom_view(stones | lesson.points(lesson.targets))


@app.get("/api/lessons/{lesson_id}")
def get_lesson(lesson_id: int, t: Translate = Depends(translator)) -> dict:
    lesson = find_lesson(lesson_id)
    course = COURSES[lesson.course]
    problem_id = lesson_problem_id(lesson)
    board = PROBLEMS_BY_ID[problem_id].starting_board().grid if problem_id else lesson.starting_board().grid
    marks = [list(p) for p in PROBLEMS_BY_ID[problem_id].marks] if problem_id else [list(p) for p in lesson.points(lesson.marks)]
    return {
        "id": lesson.lesson_id,
        "course": lesson.course,
        "section": t(lesson.section),
        "rule": lesson.rule,
        "rule_count": max(item.rule for item in course),
        "problem_id": problem_id,
        "life": describe_life(life_status(problem_id, board), t) if problem_id else None,
        "title": t(lesson.title),
        "text": t(lesson.text),
        "why": t(lesson.why) if lesson.why else "",
        "success": t(lesson.success),
        "task": lesson.task,
        "prompt": t(lesson.prompt),
        "options": [t(option) for option in lesson.options],
        "show_board": lesson.task != "quiz" or bool(lesson.diagram) or lesson.rule == 1,
        "target_count": len(lesson.targets),
        "marks": marks,
        "board": board,
        "view": lesson_view(lesson, board, problem_id),
        "has_demo": lesson.lesson_id in DEMOS,
    }


@app.get("/api/lessons/{lesson_id}/demo")
def get_lesson_demo(lesson_id: int, t: Translate = Depends(translator)) -> dict:
    """A short animation of the lesson's rule, shown before the player tries it."""
    if lesson_id not in DEMOS:
        raise HTTPException(status_code=404, detail="This lesson has no animation.")
    demo = DEMOS[lesson_id]
    frames = demo_frames(demo, t)
    return {"frames": frames, "view": demo_view(demo, frames)}


@app.post("/api/lessons/{lesson_id}/move")
def play_lesson_move(lesson_id: int, move: Move, t: Translate = Depends(translator)) -> dict:
    lesson = find_lesson(lesson_id)
    if move.x >= lesson.size or move.y >= lesson.size:
        raise HTTPException(status_code=422, detail=t("That point is off the board."))
    return check_lesson_move(lesson, move.x, move.y, t)


@app.post("/api/lessons/{lesson_id}/answer")
def answer_lesson_quiz(lesson_id: int, answer: QuizAnswer, t: Translate = Depends(translator)) -> dict:
    return check_lesson_answer(find_lesson(lesson_id), answer.choice, t)


@app.get("/api/levels")
def list_levels() -> list[dict]:
    return [
        {
            "level": level,
            "problem_count": sum(problem.level == level for problem in PROBLEMS),
            "problem_ids": [problem.problem_id for problem in PROBLEMS if problem.level == level],  # to count solved ones
        }
        for level in LEVELS
    ]


@app.get("/api/categories")
def list_categories(t: Translate = Depends(translator)) -> list[dict]:
    return [
        {
            "id": category.category_id,
            "name": t(category.name),
            "problem_count": len(problems),
            "problem_ids": [problem.problem_id for problem in problems],  # to count solved ones
            "preview": problem_preview(problems[0]) if problems else None,  # a sample for the card's picture
            "classical": category.category_id in CLASSICAL_CATEGORIES,
        }
        for category in CATEGORIES.values()
        for problems in [[problem for problem in PROBLEMS if problem.category == category.category_id]]
    ]


@app.get("/api/problems")
def list_problems(
    level: str | None = None, category: str | None = None, ids: str | None = None,
    t: Translate = Depends(translator),
) -> list[dict]:
    """Problems at one level, of one type, or (for "Retry my mistakes") these ids in this order."""
    if level is not None and level not in LEVELS:
        raise HTTPException(status_code=404, detail="No such level.")
    if category is not None and category not in CATEGORIES:
        raise HTTPException(status_code=404, detail="No such category.")
    if ids is not None:
        try:
            wanted = [int(problem_id) for problem_id in ids.split(",")[:2000] if problem_id]
        except ValueError:
            raise HTTPException(status_code=422, detail="Problem ids must be numbers.") from None
        chosen = [PROBLEMS_BY_ID[problem_id] for problem_id in dict.fromkeys(wanted) if problem_id in PROBLEMS_BY_ID]
    else:
        chosen = [problem for problem in PROBLEMS
                  if (level is None or problem.level == level) and (category is None or problem.category == category)]
    return [problem_summary(problem, t) for problem in chosen]


def problem_summary(problem, t: Translate) -> dict:
    """What a problem tile needs: its id, level, goal, type, and a small picture."""
    return {
        "id": problem.problem_id,
        "level": problem.level,
        "goal": t(problem.goal_text()),
        "category": t(CATEGORIES[problem.category].name),
        "preview": problem_preview(problem),
    }


@app.get("/api/problems/{problem_id}")
def get_problem(problem_id: int, t: Translate = Depends(translator)) -> dict:
    return problem_details(find_problem(problem_id), t)


@app.get("/api/daily-problem")
def get_daily_problem(
    level: str = "9k",
    day: str = Query(pattern=r"^\d{4}-\d{2}-\d{2}$"),  # the player's own date, so "today" changes at their midnight
    t: Translate = Depends(translator),
) -> dict:
    if level not in LEVELS:
        level = "9k"  # a level with no problems (or none chosen yet) starts at the beginning
    return problem_details(daily_problem(level, day), t)


def problem_details(problem: Problem, t: Translate) -> dict:
    """Everything the page needs to show one problem and let the player solve it."""
    category = CATEGORIES[problem.category]
    return {
        "id": problem.problem_id,
        "level": problem.level,
        "goal": t(problem.goal_text()),
        "category": t(category.name),
        "category_id": problem.category,
        "introduction": t(category.introduction),
        "marks": [list(point) for point in problem.marks],
        "board": problem.starting_board().grid,
        "view": problem_view(problem),
    }


def get_analyzer() -> Analyzer:
    return ANALYZER


@app.post("/api/problems/{problem_id}/moves")
def play_problem_moves(
    problem_id: int,
    sequence: MoveSequence,
    t: Translate = Depends(translator),
    analyzer: Analyzer = Depends(get_analyzer),
) -> dict:
    moves = [(move.x, move.y) for move in sequence.moves]

    def katago_answer(grid: list, move: tuple[int, int], allowed: set) -> dict | None:
        """White's answer when the book has none; without KataGo, the page just says so."""
        if not analyzer.available():
            return None
        try:
            return analyzer.answer_problem(grid, move, allowed)
        except EngineUnavailable:
            return None

    result = check_problem_moves(find_problem(problem_id), moves, t, katago_answer)
    if result["status"] != "illegal":
        result["life"] = describe_life(life_status(problem_id, result["board"]), t)
    return result


@app.get("/api/problems/{problem_id}/answer")
def get_problem_answer(problem_id: int, t: Translate = Depends(translator)) -> dict:
    problem = find_problem(problem_id)
    return {
        "board": problem.starting_board().grid,
        **answer_sequence(problem, t),
        "lesson": t(CATEGORIES[problem.category].lesson),
    }


def get_engine() -> KataGo:
    # The browser tests set GOMIND_STAND_IN_AI=1 so games don't wait for KataGo; the real site never does.
    return STAND_IN_ENGINE if os.environ.get("GOMIND_STAND_IN_AI") == "1" else ENGINE


def describe_score(score: str, t: Translate) -> str:
    """Turn KataGo's "W+6.5" into words."""
    if score in ("0", ""):
        return t("The game is a tie.")
    if score.startswith("B"):
        return t("Black (you) wins by {points} points.", points=score[2:])
    return t("White (the AI) wins by {points} points.", points=score[2:])


def check_size(size: int, t: Translate) -> int:
    if size not in BOARD_SIZES:
        raise HTTPException(status_code=422, detail=t("Boards can be 9×9, 13×13, or 19×19."))
    return size


def game_state(
    moves: list, status: str, message: str, ai_turn: str | None = None, ai_move=None, size: int = 19
) -> dict:
    """ai_turn says what White did this time: "move", "pass", "resign", or None (White did not play)."""
    state = replay(moves, size)
    return {
        "status": status,
        "message": message,
        "ai_turn": ai_turn,
        "ai_move": list(ai_move) if ai_move else None,
        "board": state["board"].grid,
        "captures": state["captures"],
    }


@app.post("/api/game/position")
def game_position(request: GamePosition, t: Translate = Depends(translator)) -> dict:
    moves = [(move.x, move.y) if move else None for move in request.moves]
    size = check_size(request.size, t)
    try:
        return game_state(moves, "playing", "", size=size)
    except IllegalMove as error:
        raise HTTPException(status_code=422, detail=t(str(error))) from error


@app.post("/api/game/judge")
def judge_game(request: GameRequest, engine: KataGo = Depends(get_engine), t: Translate = Depends(translator)) -> dict:
    """形势判断: who is ahead, and which areas belong to whom."""
    if request.level not in LEVELS:
        raise HTTPException(status_code=404, detail=t("No such level."))
    moves = [(move.x, move.y) if move else None for move in request.moves]
    size = check_size(request.size, t)
    try:
        replay(moves, size)
        estimate = engine.judge(request.level, moves, size)
    except IllegalMove as error:
        raise HTTPException(status_code=422, detail=t(str(error))) from error
    except EngineUnavailable as error:
        raise HTTPException(status_code=503, detail=t(str(error))) from error
    lead = round(estimate["black_lead"] * 2) / 2
    if abs(lead) < 0.5:
        summary = t("The game is about even.")
    elif lead > 0:
        summary = t("You (Black) lead by about {points} points.", points=abs(lead))
    else:
        summary = t("White leads by about {points} points.", points=abs(lead))
    chance = round(estimate["black_win_chance"] * 100)
    return {
        "summary": t("{summary} Your chance of winning: about {chance}%. (Komi of 7.5 is counted.)", summary=summary, chance=chance),
        "black_lead": lead,
        "black_win_chance": estimate["black_win_chance"],
        "ownership": estimate["ownership"],
    }


@app.post("/api/game/count")
def count_game(request: GameRequest, engine: KataGo = Depends(get_engine), t: Translate = Depends(translator)) -> dict:
    """End the game by counting it now (allowed after move 150 on 19×19, earlier on small boards)."""
    if request.level not in LEVELS:
        raise HTTPException(status_code=404, detail=t("No such level."))
    moves = [(move.x, move.y) if move else None for move in request.moves]
    size = check_size(request.size, t)
    if len(moves) < COUNT_AFTER_MOVES[size]:
        raise HTTPException(
            status_code=400, detail=t("You can count the game after move {count}.", count=COUNT_AFTER_MOVES[size])
        )
    try:
        replay(moves, size)
        score = describe_score(engine.count(request.level, moves, size), t)
        ownership = engine.judge(request.level, moves, size)["ownership"]
    except IllegalMove as error:
        raise HTTPException(status_code=422, detail=t(str(error))) from error
    except EngineUnavailable as error:
        raise HTTPException(status_code=503, detail=t(str(error))) from error
    state = game_state(moves, "ended", t("Counted at move {count}. {score}", count=len(moves), score=score), size=size)
    return state | {"ownership": ownership}


@app.get("/api/game/available")
def game_available(engine: KataGo = Depends(get_engine)) -> dict:
    return {"available": engine.available()}


def joseki_reply(moves: list, level: str, size: int) -> str | None:
    """Usually the joseki move, when a corner follows a joseki this level knows; else None."""
    choices = known_joseki_moves(moves, level, size)
    if not choices or random_source.random() >= known_joseki_rate(level):
        return None
    move = random_source.choice(choices)
    try:
        replay(moves + [move], size)  # another stone nearby can make the book move illegal
    except IllegalMove:
        return None
    return gtp_point(move, size)


@app.post("/api/game/move")
def play_game_move(
    request: GameRequest, engine: KataGo = Depends(get_engine), t: Translate = Depends(translator)
) -> dict:
    if request.level not in LEVELS:
        raise HTTPException(status_code=404, detail=t("No such level."))
    moves = [(move.x, move.y) if move else None for move in request.moves]
    size = check_size(request.size, t)
    if len(moves) % 2 == 0:
        raise HTTPException(status_code=422, detail=t("It is not Black's turn."))
    try:
        replay(moves, size)
    except IllegalMove as error:
        return game_state(moves[:-1], "illegal", t(str(error)), size=size)

    try:
        if moves[-1] is None and len(moves) >= 2 and moves[-2] is None:
            score = describe_score(engine.count(request.level, moves, size), t)
            return game_state(moves, "ended", t("Both players passed. {score}", score=score), size=size)
        reply = None
        if random_source.random() < BEGINNER_MOVE_RATES.get(request.level, 0):
            unplanned = beginner_move(moves, random_source, size)
            reply = gtp_point(unplanned, size) if unplanned else None
        if reply is None:
            reply = joseki_reply(moves, request.level, size)
        if reply is None:
            reply = engine.choose_move(request.level, moves, size, avoid=unknown_joseki_moves(moves, request.level, size))
        if reply == "resign":
            return game_state(moves, "ended", t("White resigned. You win!"), "resign", size=size)
        ai_move = point_from_gtp(reply, size)
        moves.append(ai_move)
        if ai_move is None and moves[-2] is None:
            score = describe_score(engine.count(request.level, moves, size), t)
            return game_state(moves, "ended", t("Both players passed. {score}", score=score), "pass", size=size)
        if ai_move is None:
            return game_state(moves, "playing", t("White passed. Pass too to end the game and count."), "pass", size=size)
        return game_state(moves, "playing", t("Your move."), "move", ai_move, size=size)
    except EngineUnavailable as error:
        raise HTTPException(status_code=503, detail=t(str(error))) from error


# ---------- Accounts and saved progress ----------

SESSION_COOKIE = "gomind_session"
SECURE_COOKIES = os.environ.get("GOMIND_SECURE_COOKIES") == "1"  # turn on when served over HTTPS
_database = None


def get_database() -> Database:
    global _database
    if _database is None:
        _database = Database()
    return _database


def current_user(
    gomind_session: str | None = Cookie(default=None),
    database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    user = database.user_for_session(gomind_session)
    if user is None:
        raise HTTPException(status_code=401, detail=t("Please log in first."))
    return user


def start_session(response: Response, database: Database, user_id: int, username: str) -> dict:
    token = database.start_session(user_id)
    response.set_cookie(
        SESSION_COOKIE, token, max_age=SESSION_SECONDS, httponly=True, samesite="lax", secure=SECURE_COOKIES
    )
    return {"username": username}


@app.post("/api/register")
def register(
    credentials: Credentials,
    response: Response,
    database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    try:
        user_id = database.register(credentials.username, credentials.password)
    except AccountError as error:
        raise HTTPException(status_code=400, detail=t(error.template, **error.values)) from error
    return start_session(response, database, user_id, credentials.username.strip())


@app.post("/api/login")
def login(
    credentials: Credentials,
    response: Response,
    database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    try:
        user = database.check_password(credentials.username, credentials.password)
    except AccountError as error:
        raise HTTPException(status_code=400, detail=t(error.template, **error.values)) from error
    return start_session(response, database, user["id"], user["username"])


@app.post("/api/logout")
def logout(
    response: Response, gomind_session: str | None = Cookie(default=None), database: Database = Depends(get_database)
) -> dict:
    if gomind_session:
        database.end_session(gomind_session)
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


@app.get("/api/me")
def who_am_i(gomind_session: str | None = Cookie(default=None), database: Database = Depends(get_database)) -> dict:
    user = database.user_for_session(gomind_session)
    if user:
        database.record_visit(user["id"])
    return {"username": user["username"] if user else None}


@app.get("/api/profile")
def get_profile(user: dict = Depends(current_user), database: Database = Depends(get_database)) -> dict:
    return database.profile(user["id"]) | {"lesson_steps": len(LESSONS)}


@app.put("/api/profile")
def update_profile(
    update: ProfileUpdate,
    user: dict = Depends(current_user),
    database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    try:
        database.update_profile(user["id"], update.display_name, update.gender, update.birth_date)
    except AccountError as error:
        raise HTTPException(status_code=400, detail=t(error.template, **error.values)) from error
    return database.profile(user["id"]) | {"lesson_steps": len(LESSONS)}


@app.put("/api/profile/rank")
def update_rank(
    update: RankUpdate,
    user: dict = Depends(current_user),
    database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    try:
        database.set_rank(user["id"], update.rank)
    except AccountError as error:
        raise HTTPException(status_code=400, detail=t(error.template, **error.values)) from error
    return database.profile(user["id"]) | {"lesson_steps": len(LESSONS)}


@app.put("/api/profile/photo")
async def upload_photo(
    request: Request,
    user: dict = Depends(current_user),
    database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    """The request body is the image file itself."""
    if int(request.headers.get("content-length") or 0) > MAX_PHOTO_BYTES:
        raise HTTPException(status_code=413, detail=t("Photos can be at most 2 MB."))
    data = await request.body()
    try:
        database.set_photo(user["id"], data)
    except AccountError as error:
        raise HTTPException(status_code=400, detail=t(error.template, **error.values)) from error
    return {"ok": True}


@app.delete("/api/profile/photo")
def remove_photo(user: dict = Depends(current_user), database: Database = Depends(get_database)) -> dict:
    database.set_photo(user["id"], None)
    return {"ok": True}


@app.get("/api/profile/photo")
def get_photo(user: dict = Depends(current_user), database: Database = Depends(get_database)) -> Response:
    photo = database.photo(user["id"])
    if photo is None:
        raise HTTPException(status_code=404, detail="No photo.")
    data, photo_type = photo
    # nosniff: the browser must treat it only as the checked image type.
    return Response(data, media_type=photo_type, headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-cache"})


@app.get("/api/progress")
def get_progress(user: dict = Depends(current_user), database: Database = Depends(get_database)) -> dict:
    return {
        "solved": database.solved_problems(user["id"]),
        "missed": database.missed_problems(user["id"]),
        "lessons": database.finished_lessons(user["id"]),
        "experienced": database.is_experienced(user["id"]),
        "joseki": database.learned_joseki(user["id"]),
        "joseki_missed": database.joseki_mistakes(user["id"]),
        "marks": database.lesson_marks(user["id"]),
        "tours": database.tours_seen(user["id"]),
    }


@app.post("/api/progress")
def add_progress(
    update: ProgressUpdate, user: dict = Depends(current_user), database: Database = Depends(get_database)
) -> dict:
    database.mark_missed(user["id"], [problem_id for problem_id in update.missed if problem_id in PROBLEMS_BY_ID])
    database.remove_missed(user["id"], update.unmissed)
    database.mark_solved(user["id"], [problem_id for problem_id in update.solved if problem_id in PROBLEMS_BY_ID])
    database.mark_lessons(user["id"], [lesson_id for lesson_id in update.lessons if lesson_id in LESSONS])
    if update.experienced is not None:
        database.set_experienced(user["id"], update.experienced)
    database.mark_joseki(user["id"], [key for key in update.joseki if key in JOSEKI])
    database.add_joseki_mistakes(user["id"], [key for key in update.joseki_missed if key in JOSEKI])
    database.remove_joseki_mistakes(user["id"], update.joseki_unmissed)
    database.set_lesson_marks(user["id"], {lesson_id: mark for lesson_id, mark in update.marks.items() if lesson_id in LESSONS})
    database.mark_tours_seen(user["id"], [tour for tour in update.tours if tour in PAGE_TOURS])
    return get_progress(user, database)


@app.get("/api/records/exercise")
def exercise_records(
    user: dict = Depends(current_user), database: Database = Depends(get_database), t: Translate = Depends(translator)
) -> dict:
    """Every solved problem and finished lesson step, with when it happened, for the calendar."""
    history = database.exercise_history(user["id"])
    problems = []
    for entry in history["problems"]:
        problem = PROBLEMS_BY_ID.get(entry["problem_id"])
        if problem:  # problems removed from the set are skipped
            problems.append(entry | {
                "level": problem.level,
                "category": t(CATEGORIES[problem.category].name),
                "goal": t(problem.goal_text()),
            })
    lessons = [
        entry | {"title": t(LESSONS[entry["lesson_id"]].title)}
        for entry in history["lessons"]
        if entry["lesson_id"] in LESSONS
    ]
    return {"problems": problems, "lessons": lessons}


@app.post("/api/games")
def create_game(game: NewGame, user: dict = Depends(current_user), database: Database = Depends(get_database)) -> dict:
    if game.level not in LEVELS:
        raise HTTPException(status_code=404, detail="No such level.")
    if game.size not in BOARD_SIZES:
        raise HTTPException(status_code=422, detail="Boards can be 9×9, 13×13, or 19×19.")
    return {"id": database.create_game(user["id"], game.level, game.time_control, game.size)}


@app.put("/api/games/{game_id}")
def save_game(
    game_id: int, game: SavedGame, user: dict = Depends(current_user), database: Database = Depends(get_database)
) -> dict:
    moves = [(move.x, move.y) if move else None for move in game.moves]
    try:
        replay(moves, database.game(user["id"], game_id)["size"])
        clock = game.clock.model_dump() if game.clock else None
        database.save_game(user["id"], game_id, [list(m) if m else None for m in moves], game.status, game.result, clock)
    except IllegalMove as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except AccountError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    return {"ok": True}


@app.get("/api/games")
def list_games(user: dict = Depends(current_user), database: Database = Depends(get_database)) -> list[dict]:
    return [
        {key: game[key] for key in ("id", "level", "status", "result", "time_control", "size", "opponent", "color", "created_at", "updated_at")}
        | {"move_count": len(game["moves"])}
        for game in database.games(user["id"])
    ]


@app.get("/api/games/{game_id}")
def get_game(game_id: int, user: dict = Depends(current_user), database: Database = Depends(get_database)) -> dict:
    try:
        game = database.game(user["id"], game_id)
    except AccountError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    state = replay([tuple(m) if m else None for m in game["moves"]], game["size"])
    return game | {"board": state["board"].grid, "captures": state["captures"]}


# ---------- Game review ----------


@app.get("/api/analyze/available")
def analysis_available(analyzer: Analyzer = Depends(get_analyzer)) -> dict:
    return {"available": analyzer.available()}


@app.post("/api/analyze")
def analyze_position(
    request: AnalysisRequest,
    analyzer: Analyzer = Depends(get_analyzer),
    database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    """Black's win rate after these moves, the next player's best move, and the win rate after it."""
    moves = [(move.x, move.y) if move else None for move in request.moves]
    size = check_size(request.size, t)
    try:
        replay(moves, size)
    except IllegalMove as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    key = hashlib.sha256(json.dumps([analyzer.model.name, size, moves]).encode()).hexdigest()
    cached = database.cached_analysis(key)
    if cached:
        return cached
    try:
        position = analyzer.evaluate(moves, size)
        best_move = position["best_move"]
        after_best = analyzer.evaluate(moves + [best_move], size) if best_move else position
    except EngineUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    result = {
        "black_win_rate": round(position["black_win_rate"], 4),
        "black_lead": round(position["black_lead"], 1),
        "to_move": "B" if len(moves) % 2 == 0 else "W",
        "best_move": list(best_move) if best_move else None,
        "best_move_black_win_rate": round(after_best["black_win_rate"], 4),
    }
    database.save_analysis(key, result)
    return result


# ---------- Pet ----------

def pet_action(action, t: Translate) -> dict:
    try:
        return action()
    except AccountError as error:
        raise HTTPException(status_code=400, detail=t(error.template, **error.values)) from error


@app.get("/api/pet")
def get_pet(user: dict = Depends(current_user), database: Database = Depends(get_database)) -> dict:
    foods = [{"id": food, "price": price, "fullness": full, "mood": mood} for food, (price, full, mood) in FOODS.items()]
    return database.pet(user["id"]) | {"foods": foods}


@app.post("/api/pet/feed")
def feed_pet(
    request: PetFood, user: dict = Depends(current_user), database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    return pet_action(lambda: database.feed_pet(user["id"], request.food), t)


@app.post("/api/pet/play")
def play_with_pet(
    request: PetPlay, user: dict = Depends(current_user), database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    return pet_action(lambda: database.play_with_pet(user["id"], request.play), t)


@app.put("/api/pet/name")
def rename_pet(
    request: PetName, user: dict = Depends(current_user), database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    return pet_action(lambda: database.rename_pet(user["id"], request.name), t)


# ---------- 定式 (joseki) ----------

def stones_on(board: Board) -> dict:
    """Where each color's stones are, for a small picture of a position."""
    points = [(x, y, point) for y, row in enumerate(board.grid) for x, point in enumerate(row)]
    return {
        "black": [[x, y] for x, y, point in points if point == BLACK],
        "white": [[x, y] for x, y, point in points if point == WHITE],
    }


def joseki_preview(joseki) -> dict:
    """The corner after the whole joseki is played."""
    board = replay([tuple(step["move"]) for step in joseki.moves])["board"]
    return {"view": JOSEKI_VIEW} | stones_on(board)


@app.get("/api/joseki")
def list_joseki(t: Translate = Depends(translator)) -> dict:
    return {
        "levels": [
            {"id": level, "count": sum(j.level == level for j in JOSEKI.values())} for level in JOSEKI_LEVELS
        ],
        "families": [
            {
                "id": family, "name": t(name), "count": sum(j.family == family for j in JOSEKI.values()),
                # Where the corner stone of this starting point sits, for its picture.
                "stone": next((list(j.moves[0]["move"]) for j in JOSEKI.values() if j.family == family), None),
            }
            for family, (name, _) in FAMILIES.items()
        ],
        "joseki": [
            {
                "id": j.key, "name": t(j.name[0]), "family": j.family, "level": j.level, "moves": len(j.moves),
                "preview": joseki_preview(j),
            }
            for j in JOSEKI.values()
        ],
    }


@app.get("/api/joseki/{key}")
def get_joseki(key: str, t: Translate = Depends(translator)) -> dict:
    if key not in JOSEKI:
        raise HTTPException(status_code=404, detail=t("No such joseki."))
    joseki = JOSEKI[key]
    family_name, family_intro = FAMILIES[joseki.family]
    return {
        "id": joseki.key,
        "name": t(joseki.name[0]),
        "family": t(family_name),
        "level": joseki.level,
        "introduction": t(family_intro),
        "idea": t(joseki.idea[0]),
        "summary": t(joseki.summary[0]),
        "view": JOSEKI_VIEW,
        "moves": [
            {
                "move": list(step["move"]),
                "color": "B" if index % 2 == 0 else "W",
                "alternatives": [list(point) for point in step["alternatives"]],
                "note": t(joseki.notes[index][0]) if index < len(joseki.notes) else "",
            }
            for index, step in enumerate(joseki.moves)
        ],
    }


JOSEKI_QUIZ_QUESTIONS = 10


@app.get("/api/joseki-quiz")
def joseki_quiz(t: Translate = Depends(translator)) -> dict:
    """Ten "find the next move" questions, each from a different joseki, for joseki Speed mode."""
    questions = []
    for joseki in random.sample(list(JOSEKI.values()), JOSEKI_QUIZ_QUESTIONS):
        step = random.randrange(1, len(joseki.moves))
        board = Board(19)
        for index, earlier in enumerate(joseki.moves[:step]):
            board.play(*earlier["move"], BLACK if index % 2 == 0 else WHITE)
        questions.append({
            "joseki": joseki.key,
            "name": t(joseki.name[0]),
            "view": JOSEKI_VIEW,
            "board": board.grid,
            "color": "B" if step % 2 == 0 else "W",
            "answer": list(joseki.moves[step]["move"]),
            "alternatives": [list(point) for point in joseki.moves[step]["alternatives"]],
        })
    return {"questions": questions}


# ---------- Games between two people ----------

# The network judging and counting games between people plays like a strong human.
MATCH_JUDGE_LEVEL = "9d"
# One change to a game at a time: two requests at once (a double click, or both players acting
# together) must not both read the old game and then overwrite each other.
MATCH_LOCK = threading.Lock()


class NewMatch(BaseModel):
    size: int = 19
    time_control: str = Field(default="regular", pattern="^(|blitz|regular|slow)$")


class JoinMatch(BaseModel):
    code: str = Field(max_length=20)


class MatchMove(BaseModel):
    move: Move | None  # None is a pass


def find_match(match_id: int, user: dict, database: Database, t: Translate) -> dict:
    match = database.match(match_id)
    if match is None or user["id"] not in (match["black_id"], match["white_id"]):
        raise HTTPException(status_code=404, detail=t("That game was not found."))
    return match


def player_color(match: dict, user: dict) -> str:
    return "B" if user["id"] == match["black_id"] else "W"


RESULT_TEXTS = {
    ("B", "resign"): "Black wins by resignation.",
    ("W", "resign"): "White wins by resignation.",
    ("B", "time"): "Black wins on time.",
    ("W", "time"): "White wins on time.",
    ("B", "count"): "Black wins by {points} points.",
    ("W", "count"): "White wins by {points} points.",
    ("", "count"): "The game is a tie.",
}


def match_result_text(match: dict, t: Translate) -> str:
    text = RESULT_TEXTS.get((match["winner"], match["reason"]))
    return t(text, points=f"{match['margin']:g}") if text else ""


def finish_match(match: dict, winner: str, reason: str, database: Database, t: Translate,
                 margin: float = 0, ownership=None) -> None:
    match.update(status="ended", winner=winner, reason=reason, margin=margin, ownership=ownership)
    database.update_match(match)
    database.save_finished_match(match, match_result_text(match, t))


def check_time(match: dict, database: Database, t: Translate) -> None:
    """End the game if the player to move has run out of time."""
    if match["status"] != "playing" or not match["clock"]:
        return
    mover = turn_color(match["moves"])
    elapsed = time.time() - match["turn_started_at"]
    _, ran_out = spend(match["clock"][SIDES[mover]], elapsed, match["time_control"])
    if ran_out:
        finish_match(match, "W" if mover == "B" else "B", "time", database, t)


def count_match(match: dict, engine: KataGo, database: Database, t: Translate) -> None:
    """Count by Chinese rules. KataGo decides which stones are dead; without it, every stone counts."""
    moves, size = match["moves"], match["size"]
    try:
        ownership = engine.judge(MATCH_JUDGE_LEVEL, moves, size)["ownership"]
        score = engine.count(MATCH_JUDGE_LEVEL, moves, size)
        margin = float(score[2:]) if score[0] == "B" else -float(score[2:])
    except EngineUnavailable:
        ownership = None
        points = area_score(replay(moves, size)["board"])
        margin = points["B"] - points["W"] - KOMI
    winner = "B" if margin > 0 else "W" if margin < 0 else ""
    finish_match(match, winner, "count", database, t, abs(margin), ownership)


def player_info(user_id: int | None, database: Database) -> dict | None:
    if user_id is None:
        return None
    return {"name": database.display_name(user_id), "rank": database.profile(user_id)["rank"]}


def match_view(match: dict, user: dict, database: Database, t: Translate) -> dict:
    """Everything a player's page needs to draw the game."""
    state = replay(match["moves"], match["size"])
    elapsed = time.time() - match["turn_started_at"] if match["status"] == "playing" else 0
    control = TIME_CONTROLS[match["time_control"]]
    return {
        "id": match["id"],
        "code": match["code"],
        "size": match["size"],
        "time_control": match["time_control"],
        "byoyomi_seconds": control["period"],
        "status": match["status"],
        "my_color": player_color(match, user),
        "black": player_info(match["black_id"], database),
        "white": player_info(match["white_id"], database),
        "moves": [list(move) if move else None for move in match["moves"]],
        "turn": turn_color(match["moves"]),
        "board": state["board"].grid,
        "captures": state["captures"],
        "count_after": COUNT_AFTER_MOVES[match["size"]],
        # The clocks as they were when the current turn began, and the time used since then.
        "clock": match["clock"],
        "turn_elapsed": elapsed,
        "winner": match["winner"],
        "reason": match["reason"],
        "margin": match["margin"],
        "result": match_result_text(match, t),
        "ownership": match["ownership"],
    }


@app.post("/api/matches")
def create_match(
    request: NewMatch, user: dict = Depends(current_user), database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    size = check_size(request.size, t)
    match = database.create_match(user["id"], size, request.time_control, new_clock(request.time_control))
    return match_view(match, user, database, t)


@app.post("/api/matches/join")
def join_match(
    request: JoinMatch, user: dict = Depends(current_user), database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    with MATCH_LOCK:
        match = database.match_by_code(normalize_code(request.code))
        if match is None:
            raise HTTPException(status_code=404, detail=t("No game has that invite code. Check the code and try again."))
        if user["id"] in (match["black_id"], match["white_id"]):
            return match_view(match, user, database, t)  # opening your own game again
        if match["status"] != "waiting" or not database.join_match(match["id"], user["id"]):
            raise HTTPException(status_code=409, detail=t("Someone else has already joined that game."))
        return match_view(database.match(match["id"]), user, database, t)


@app.get("/api/matches")
def list_open_matches(
    user: dict = Depends(current_user), database: Database = Depends(get_database), t: Translate = Depends(translator)
) -> list[dict]:
    with MATCH_LOCK:
        matches = database.open_matches(user["id"])
        for match in matches:
            check_time(match, database, t)
    return [match_view(match, user, database, t) for match in matches if match["status"] != "ended"]


@app.get("/api/matches/{match_id}")
def get_match(
    match_id: int, user: dict = Depends(current_user), database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    with MATCH_LOCK:
        match = find_match(match_id, user, database, t)
        check_time(match, database, t)
    return match_view(match, user, database, t)


def playable_match(match_id: int, user: dict, database: Database, t: Translate) -> dict:
    """The game, if it is still being played (call while holding MATCH_LOCK)."""
    match = find_match(match_id, user, database, t)
    check_time(match, database, t)
    if match["status"] == "waiting":
        raise HTTPException(status_code=409, detail=t("Your opponent has not joined yet."))
    if match["status"] == "ended":
        raise HTTPException(status_code=409, detail=t("This game is over."))
    return match


@app.post("/api/matches/{match_id}/move")
def play_match_move(
    match_id: int, request: MatchMove, user: dict = Depends(current_user),
    database: Database = Depends(get_database), engine: KataGo = Depends(get_engine), t: Translate = Depends(translator),
) -> dict:
    with MATCH_LOCK:
        match = playable_match(match_id, user, database, t)
        color = player_color(match, user)
        if turn_color(match["moves"]) != color:
            raise HTTPException(status_code=409, detail=t("It is your opponent's turn."))
        move = (request.move.x, request.move.y) if request.move else None
        moves = match["moves"] + [move]
        try:
            replay(moves, match["size"])
        except IllegalMove as error:
            raise HTTPException(status_code=422, detail=t(str(error))) from error
        now = time.time()
        if match["clock"]:
            side = SIDES[color]
            match["clock"][side], _ = spend(match["clock"][side], now - match["turn_started_at"], match["time_control"])
        match["moves"] = moves
        match["turn_started_at"] = now
        if two_passes(moves):
            count_match(match, engine, database, t)
        else:
            database.update_match(match)
    return match_view(match, user, database, t)


@app.post("/api/matches/{match_id}/resign")
def resign_match(
    match_id: int, user: dict = Depends(current_user), database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    with MATCH_LOCK:
        match = playable_match(match_id, user, database, t)
        finish_match(match, "W" if player_color(match, user) == "B" else "B", "resign", database, t)
    return match_view(match, user, database, t)


@app.post("/api/matches/{match_id}/count")
def count_match_now(
    match_id: int, user: dict = Depends(current_user), database: Database = Depends(get_database),
    engine: KataGo = Depends(get_engine), t: Translate = Depends(translator),
) -> dict:
    with MATCH_LOCK:
        match = playable_match(match_id, user, database, t)
        needed = COUNT_AFTER_MOVES[match["size"]]
        if len(match["moves"]) < needed:
            raise HTTPException(status_code=400, detail=t("You can count the game after move {count}.", count=needed))
        count_match(match, engine, database, t)
    return match_view(match, user, database, t)


@app.post("/api/matches/{match_id}/cancel")
def cancel_match(
    match_id: int, user: dict = Depends(current_user), database: Database = Depends(get_database),
    t: Translate = Depends(translator),
) -> dict:
    """Take back an invitation nobody has used yet."""
    with MATCH_LOCK:
        match = find_match(match_id, user, database, t)
        if match["status"] != "waiting":
            raise HTTPException(status_code=409, detail=t("That game has already started."))
        match.update(status="ended", reason="cancelled")
        database.update_match(match)
    return {"cancelled": True}


@app.post("/api/matches/{match_id}/judge")
def judge_match(
    match_id: int, user: dict = Depends(current_user), database: Database = Depends(get_database),
    engine: KataGo = Depends(get_engine), t: Translate = Depends(translator),
) -> dict:
    """形势判断 for one player: it is shown only to whoever asked and does not change the game."""
    match = find_match(match_id, user, database, t)
    try:
        estimate = engine.judge(MATCH_JUDGE_LEVEL, match["moves"], match["size"])
    except EngineUnavailable as error:
        raise HTTPException(status_code=503, detail=t(str(error))) from error
    return neutral_judgement(estimate, t)


def neutral_judgement(estimate: dict, t: Translate) -> dict:
    """形势判断 in words about Black and White (for games where neither side is "you")."""
    lead = round(estimate["black_lead"] * 2) / 2
    if abs(lead) < 0.5:
        summary = t("The game is about even.")
    elif lead > 0:
        summary = t("Black leads by about {points} points.", points=abs(lead))
    else:
        summary = t("White leads by about {points} points.", points=abs(lead))
    chance = round(estimate["black_win_chance"] * 100)
    return {
        "summary": t("{summary} Black's chance of winning: about {chance}%. (Komi of 7.5 is counted.)",
                     summary=summary, chance=chance),
        "ownership": estimate["ownership"],
    }


# ---------- Famous professional games ----------

FULL_VIEW = {"x0": 0, "y0": 0, "x1": 18, "y1": 18}
# The final position of each pro game, worked out once, for the pictures in the list.
PRO_GAME_PREVIEWS = {
    game_id: {"view": FULL_VIEW} | stones_on(replay([tuple(move) for move in game["moves"]])["board"])
    for game_id, game in PRO_GAMES.items()
}


# Famous moves for the welcome page, one at random each visit (Lingxi's choice, 2026-12-03).
FAMOUS_MOMENTS = [
    {
        "game": "alphago-leesedol-2", "move": 37,
        "title": "AlphaGo's move 37",
        "story": "Game 2 against Lee Sedol, 2016. A shoulder hit on the fifth line that commentators first thought "
                 "was a mistake.",
    },
    {
        "game": "alphago-leesedol-4", "move": 78,
        "title": "Lee Sedol's move 78",
        "story": "Game 4 against AlphaGo, 2016. Called the \"divine move\", it won Lee Sedol's only game of the match.",
    },
]


@app.get("/api/famous-moments")
def list_famous_moments(t: Translate = Depends(translator)) -> list[dict]:
    """Each famous move: the position just after it, where it was played, and why it is famous."""
    moments = []
    for moment in FAMOUS_MOMENTS:
        if moment["game"] not in PRO_GAMES:
            continue
        moves = [tuple(move) for move in PRO_GAMES[moment["game"]]["moves"][: moment["move"]]]
        moments.append({
            "game": moment["game"],
            "move": moment["move"],
            "point": list(moves[-1]),
            "preview": {"view": FULL_VIEW} | stones_on(replay(moves)["board"]),
            "title": t(moment["title"]),
            "story": t(moment["story"]),
        })
    return moments


@app.get("/api/pro-games")
def list_pro_games() -> list[dict]:
    return [
        {key: value for key, value in game.items() if key != "moves"}
        | {"move_count": len(game["moves"]), "preview": PRO_GAME_PREVIEWS[game_id]}
        for game_id, game in PRO_GAMES.items()
    ]


class ProProgress(BaseModel):
    step: int = Field(ge=0)


@app.get("/api/pro-games/progress")
def get_pro_progress(user: dict = Depends(current_user), database: Database = Depends(get_database)) -> dict:
    return database.pro_progress(user["id"])


@app.put("/api/pro-games/{game_id}/progress")
def save_pro_progress(
    game_id: str, progress: ProProgress, user: dict = Depends(current_user),
    database: Database = Depends(get_database), t: Translate = Depends(translator),
) -> dict:
    if game_id not in PRO_GAMES:
        raise HTTPException(status_code=404, detail=t("That game was not found."))
    database.save_pro_progress(user["id"], game_id, min(progress.step, len(PRO_GAMES[game_id]["moves"])))
    return database.pro_progress(user["id"])[game_id]


@app.get("/api/pro-games/{game_id}")
def get_pro_game(game_id: str, t: Translate = Depends(translator)) -> dict:
    if game_id not in PRO_GAMES:
        raise HTTPException(status_code=404, detail=t("That game was not found."))
    return PRO_GAMES[game_id] | {"size": 19}


@app.post("/api/review/judge")
def judge_review_position(
    request: GamePosition, engine: KataGo = Depends(get_engine), t: Translate = Depends(translator)
) -> dict:
    """形势判断 for any position in a review (your own game, a pro game, or a Research line)."""
    moves = [(move.x, move.y) if move else None for move in request.moves]
    size = check_size(request.size, t)
    try:
        replay(moves, size)
        estimate = engine.judge(MATCH_JUDGE_LEVEL, moves, size)
    except IllegalMove as error:
        raise HTTPException(status_code=422, detail=t(str(error))) from error
    except EngineUnavailable as error:
        raise HTTPException(status_code=503, detail=t(str(error))) from error
    return neutral_judgement(estimate, t)


class HelperTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class HelperQuestion(BaseModel):
    conversation: list[HelperTurn] = Field(min_length=1, max_length=40)


def get_helper() -> Helper:
    return HELPER


@app.post("/api/helper")
def ask_helper(
    question: HelperQuestion, request: Request, helper: Helper = Depends(get_helper), t: Translate = Depends(translator)
) -> dict:
    """The question robot: a beginner asks about Go and gets a short answer."""
    turns = question.conversation
    roles_alternate = all(turn.role == ("user" if index % 2 == 0 else "assistant") for index, turn in enumerate(turns))
    if not roles_alternate or turns[-1].role != "user":
        raise HTTPException(status_code=422, detail=t(NO_QUESTION))
    asked = turns[-1].content.strip()
    if not asked:
        raise HTTPException(status_code=422, detail=t(NO_QUESTION))
    if len(asked) > MAX_QUESTION_CHARS:
        raise HTTPException(status_code=422, detail=t(TOO_LONG, count=MAX_QUESTION_CHARS))
    # Behind ngrok every visitor arrives from 127.0.0.1, so use the address ngrok forwards.
    visitor = request.headers.get("x-forwarded-for", request.client.host if request.client else "").split(",")[0]
    if not helper.allow(visitor.strip()):
        raise HTTPException(status_code=429, detail=t(TOO_MANY))
    try:
        answer = helper.answer([{"role": turn.role, "content": turn.content} for turn in turns])
    except HelperUnavailable as error:
        raise HTTPException(status_code=503, detail=t(str(error))) from error
    return {"answer": answer}
