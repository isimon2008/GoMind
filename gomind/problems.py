"""死活题 (life-and-death problems): loading, rule introductions, and answer checking.

Problems up to 4级 are made by scripts/generate_problems.py (data/problems.json);
3级 and up come from classical collections via scripts/import_classical.py
(data/classical.json). Each one has a solution tree: for every correct Black
move, White's reply and the next step; for wrong moves, White's refutation.
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from gomind.mistakes import explain_wrong_move
from gomind.rules import BLACK, EMPTY, WHITE, Board, IllegalMove
from gomind.solver import main_line

DATA_FILES = [Path(__file__).parent / "data" / name for name in ("problems.json", "classical.json")]
COLUMN_LETTERS = "ABCDEFGHJKLMNOPQRST"  # Go skips the letter I
LEVELS = [f"{n}k" for n in range(9, 0, -1)] + [f"{n}d" for n in range(1, 10)]


@dataclass(frozen=True)
class Category:
    category_id: str
    name: str
    chinese_name: str
    introduction: str
    lesson: str


CATEGORIES = {
    category.category_id: category
    for category in [
        Category(
            "capture",
            "Capture",
            "吃子",
            "Every stone needs liberties: the empty points right above, below, left and right of it. "
            "Stones touching along a line form one group and share their liberties. A group with only "
            "one liberty left is in atari. Fill that last liberty and the whole group is captured.",
            "You filled the last liberty, so the stones were captured and removed.",
        ),
        Category(
            "escape",
            "Escape atari",
            "逃子",
            "Your marked stones are in atari: they have only one liberty left, and White will capture them "
            "next move. Save them by adding a stone that gives the group more liberties, or by capturing "
            "a White stone that is surrounding them.",
            "Your group now has enough liberties that White cannot capture it.",
        ),
        Category(
            "ladder",
            "Ladder",
            "征子",
            "A ladder chases a group with two liberties. Each move puts it back in atari from the side "
            "that pushes it toward the edge or toward your stones. It zigzags across the board until "
            "the group runs out of liberties.",
            "The ladder worked: every atari pushed the stones until they had nowhere to go.",
        ),
        Category(
            "net",
            "Net",
            "枷吃",
            "Sometimes a ladder fails because a stone of the opponent's is in the way. A net "
            "doesn't chase. It plays a loose move that surrounds the stone from a distance, so every "
            "escape route is already blocked.",
            "The net closed every escape route, so the stones could not get out.",
        ),
        Category(
            "snapback",
            "Snapback",
            "倒扑",
            "In a snapback you deliberately put a stone where it can be captured. When the "
            "opponent captures it, their group is left with just one liberty: the point where your "
            "stone was. Play there again and you capture the whole group.",
            "Snapback! Your sacrificed stone came back and captured more stones.",
        ),
        Category(
            "false_eye",
            "False eye",
            "假眼",
            "A group needs two separate eyes to live. An eye is false if the stones around it are "
            "not connected, because the opponent can cut them and capture part of the group. "
            "Look for the point that cuts the stones around an eye.",
            "Your cut made the eye false, so White can no longer make two real eyes.",
        ),
        Category(
            "vital_point",
            "Eye-shape vital point",
            "眼形要点",
            "Whether a group lives often depends on the shape of its eye space. Inside each shape there "
            "is a vital point: the point that splits the space into two eyes. If the owner plays "
            "there, the group lives; if the opponent plays there first, it dies. The same point is vital "
            "for both sides.",
            "You found the vital point of the eye shape.",
        ),
        Category(
            "race",
            "Capturing race",
            "对杀",
            "In a capturing race two groups touch and neither can escape. The one that runs out of "
            "liberties first is captured. Count each group's liberties, then fill the opponent's outside "
            "liberties first.",
            "You filled White's liberties first and won the race.",
        ),
        Category(
            "qjzm",
            "Classical: Gokyo Shumyo",
            "棋经众妙",
            "This problem comes from Gokyo Shumyo (1812), a classic collection still used to train strong amateurs. "
            "There is no hint about the type: read the position, decide whether Black should live, kill, "
            "or win a fight, and look for the move that makes it work. Think through White's best reply "
            "before you play.",
            "That's the classic solution.",
        ),
        Category(
            "xxqj",
            "Classical: Xuanxuan Qijing",
            "玄玄棋经",
            "This problem comes from Xuanxuan Qijing (1349), one of the oldest and most famous Chinese Go books. "
            "Its problems are dan level and often need a surprising first move, like a sacrifice or a "
            "placement. Read the whole sequence, including White's strongest answers, before you play.",
            "That's the solution from Xuanxuan Qijing.",
        ),
    ]
}

# Whole problem books, as opposed to one technique each.
CLASSICAL_CATEGORIES = ("qjzm", "xxqj")

GOALS = {
    "capture": "Black to capture the marked stones",
    "escape": "Black to save the marked stones",
    "live": "Black to live",
    "kill": "Black to kill",
    "race": "Black to win the capturing race",
    "play": "Black to play",
}


@dataclass(frozen=True)
class Problem:
    problem_id: int
    level: str
    category: str
    goal: str
    rows: tuple[str, ...]
    marks: tuple[tuple[int, int], ...]
    tree: dict

    def starting_board(self) -> Board:
        return Board(len(self.rows), [list(row) for row in self.rows])

    def goal_text(self) -> str:
        return GOALS[self.goal]


def load_problems() -> list[Problem]:
    raw_problems = [raw for path in DATA_FILES for raw in json.loads(path.read_text())]
    return [
        Problem(
            problem_id=raw["id"],
            level=raw["level"],
            category=raw["category"],
            goal=raw["goal"],
            rows=tuple(raw["board"]),
            marks=tuple(tuple(point) for point in raw["marks"]),
            tree=raw["tree"],
        )
        for raw in raw_problems
    ]


PROBLEMS = load_problems()
PROBLEMS_BY_ID = {problem.problem_id: problem for problem in PROBLEMS}


def daily_problem(level: str, day: str) -> Problem:
    """Today's 死活题: one problem per level per day, the same for everyone who asks on that day."""
    choices = [problem for problem in PROBLEMS if problem.level == level]
    digest = hashlib.sha256(f"{day}/{level}".encode()).digest()
    return choices[int.from_bytes(digest[:8], "big") % len(choices)]


def point_from_name(name: str, size: int = 19) -> tuple[int, int]:
    """Convert a name like "C19" into (x, y) with (0, 0) at the top-left."""
    return COLUMN_LETTERS.index(name[0]), size - int(name[1:])


def point_label(point: tuple[int, int], size: int = 19) -> str:
    """The name of a point, like "C19": the opposite of point_from_name."""
    return f"{COLUMN_LETTERS[point[0]]}{size - point[1]}"


def move_key(move: tuple[int, int]) -> str:
    return f"{move[0]},{move[1]}"


def english(text: str, **values) -> str:
    return text.format(**values) if values else text


def check_problem_moves(problem: Problem, player_moves: list[tuple[int, int]], translate=english,
                        white_answer=None) -> dict:
    """Replay Black's moves so far through the solution tree.

    Returns a status: "continue" (White answered, Black plays again),
    "solved", "failed" (White refuted a wrong move), or "illegal".
    `white_answer(grid, move, allowed)` finds White's answer to a wrong move the
    book gives none for (KataGo), or returns None.
    """
    board = problem.starting_board()
    node = problem.tree
    lesson = translate(CATEGORIES[problem.category].lesson)

    for move_number, move in enumerate(player_moves):
        before = board.copy()
        try:
            board.play(*move, BLACK)
        except IllegalMove as error:
            return {"status": "illegal", "message": translate(str(error)), "board": board.grid, "reply": None}

        entry = node["moves"].get(move_key(move))
        if entry is None:
            refutations = node["refutations"]
            book_reply = refutations.get(move_key(move), refutations.get("pass"))
            reply, captured, ownership = book_reply, [], None
            try:
                captured = board.play(*reply, WHITE) if reply else []
            except IllegalMove:  # the usual answer is taken or would be suicide after this move
                reply = None
            answer = white_answer(before.grid, move, empty_points_in_view(problem, board)) \
                if book_reply is None and white_answer else None
            if answer:
                reply, captured, board, ownership = list(answer["reply"]), answer["captured"], answer["board"], answer["ownership"]
            why = explain_wrong_move(problem.goal, problem.marks, before, board, move, reply and tuple(reply), captured,
                                     translate, lambda point: point_label(point, board.size), ownership)
            return {"status": "failed", "board": board.grid, "reply": reply, "why": why}

        if entry["reply"]:
            board.play(*entry["reply"], WHITE)
        if entry["next"] is None:
            return {"status": "solved", "message": lesson, "board": board.grid, "reply": None}
        if move_number == len(player_moves) - 1:
            return {"status": "continue", "board": board.grid, "reply": entry["reply"]}
        node = entry["next"]

    return {"status": "continue", "board": board.grid, "reply": None}


def tree_points(node: dict | None) -> set:
    """Every point that appears in a solution tree: correct moves, replies, and refutations."""
    points = set()
    if not node:
        return points
    for key, entry in node["moves"].items():
        points.add(tuple(int(part) for part in key.split(",")))
        if entry["reply"]:
            points.add(tuple(entry["reply"]))
        points |= tree_points(entry["next"])
    points |= {tuple(reply) for reply in node["refutations"].values() if reply}
    return points


def zoom_view(points: set, size: int = 19, margin: int = 2, smallest: int = 9) -> dict:
    """A square part of the board around these points, so small problems are shown big."""
    if not points:
        return {"x0": 0, "y0": 0, "x1": size - 1, "y1": size - 1}
    xs = [x for x, _ in points]
    ys = [y for _, y in points]
    side = min(size, max(smallest, max(xs) - min(xs) + 1 + 2 * margin, max(ys) - min(ys) + 1 + 2 * margin))

    def start(low: int, high: int) -> int:
        middle = (low + high) / 2
        return int(max(0, min(size - side, round(middle - (side - 1) / 2))))

    x0, y0 = start(min(xs), max(xs)), start(min(ys), max(ys))
    return {"x0": x0, "y0": y0, "x1": x0 + side - 1, "y1": y0 + side - 1}


def empty_points_in_view(problem: Problem, board: Board) -> set:
    """The empty points in the part of the board the problem shows: where White may answer."""
    view = problem_view(problem)
    return {(x, y) for y in range(view["y0"], view["y1"] + 1) for x in range(view["x0"], view["x1"] + 1)
            if board.get(x, y) == EMPTY}


def problem_view(problem: Problem) -> dict:
    stones = {(x, y) for y, row in enumerate(problem.rows) for x, point in enumerate(row) if point != EMPTY}
    return zoom_view(stones | tree_points(problem.tree))


def problem_preview(problem: Problem) -> dict:
    """The stones inside the problem's view, for a small picture in the problem list."""
    view = problem_view(problem)
    stones = {BLACK: [], WHITE: []}
    for y in range(view["y0"], view["y1"] + 1):
        for x in range(view["x0"], view["x1"] + 1):
            point = problem.rows[y][x]
            if point != EMPTY:
                stones[point].append([x, y])
    return {"view": view, "black": stones[BLACK], "white": stones[WHITE]}


def answer_sequence(problem: Problem, translate=english) -> dict:
    """The main line as numbered moves, plus notes for moves played on the same point."""
    moves, notes, first_number_at = [], [], {}
    for index, (x, y) in enumerate(main_line(problem.tree)):
        number = index + 1
        if (x, y) in first_number_at:
            notes.append(translate("{number} is played at {first} (after the capture)", number=number, first=first_number_at[(x, y)]))
            moves.append({"x": x, "y": y, "color": BLACK if index % 2 == 0 else WHITE, "number": number, "repeat": True})
            continue
        first_number_at[(x, y)] = number
        moves.append({"x": x, "y": y, "color": BLACK if index % 2 == 0 else WHITE, "number": number, "repeat": False})
    return {"moves": moves, "notes": notes}
