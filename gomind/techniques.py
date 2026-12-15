"""Positions for the Techniques course, proven by the solver, and the live helpers.

Each technique position becomes a Problem (with its own id) so the course can use
the same answer checking as 死活题. For life-and-death positions we also keep the
solver task, so the page can show the group's status and its eye space after each move.
"""

from dataclasses import dataclass

from gomind.problems import COLUMN_LETTERS, PROBLEMS_BY_ID, Problem
from gomind.rules import BLACK, EMPTY, WHITE, Board, opponent
from gomind.solver import Position, Solver, Task, build_tree

FIRST_ID = 400_000_000


@dataclass(frozen=True)
class Technique:
    key: str
    category: str
    goal: str
    diagram: str
    mode: str
    attacker: str
    target: str  # a stone of the group that lives or dies, like "A18"


TECHNIQUES = [
    Technique("straight_three_live", "vital_point", "live", """
        X . . . X O
        X X X X X O
        O O O O O O
    """, "enclosed", WHITE, "A18"),
    Technique("straight_three_kill", "vital_point", "kill", """
        O . . . O X
        O O O O O X
        X X X X X X
    """, "enclosed", BLACK, "A18"),
    Technique("bent_three_kill", "vital_point", "kill", """
        . . O X
        . O O X
        O O X X
        X X X .
    """, "enclosed", BLACK, "C19"),
    Technique("pyramid_four_kill", "vital_point", "kill", """
        O . . . O X
        O O . O O X
        X O O O X X
        X X X X . .
    """, "enclosed", BLACK, "A19"),
    Technique("bulky_five_kill", "vital_point", "kill", """
        O . . . O X
        O . . O O X
        O O O O X X
        X X X X . .
    """, "enclosed", BLACK, "A19"),
    Technique("ladder", "ladder", "capture", """
        . . . . .
        . . . . .
        . . O X .
        . X X . .
    """, "tactic", BLACK, "C17"),
]


def point_from_name(name: str) -> tuple[int, int]:
    return COLUMN_LETTERS.index(name[0]), 19 - int(name[1:])


def board_from_diagram(diagram: str) -> Board:
    board = Board()
    for y, row in enumerate(diagram.strip().splitlines()):
        for x, symbol in enumerate(row.split()):
            board.grid[y][x] = {"X": BLACK, "O": WHITE, ".": EMPTY}[symbol]
    return board


def eye_space(board: Board, target: tuple[int, int]) -> set:
    """The empty points reachable from the group's liberties: the room it has for eyes."""
    if board.get(*target) == EMPTY:
        return set()
    _, liberties = board.group_and_liberties(*target)
    space, to_visit = set(liberties), list(liberties)
    while to_visit:
        for neighbor in board.neighbors(*to_visit.pop()):
            if board.get(*neighbor) == EMPTY and neighbor not in space:
                space.add(neighbor)
                to_visit.append(neighbor)
    return space


def regions(points: set) -> list[set]:
    """Split empty points into connected areas (each can become at most one eye)."""
    left, areas = set(points), []
    while left:
        area, to_visit = set(), [left.pop()]
        while to_visit:
            x, y = to_visit.pop()
            area.add((x, y))
            for neighbor in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if neighbor in left:
                    left.remove(neighbor)
                    to_visit.append(neighbor)
        areas.append(area)
    return areas


def shape_name(points: set) -> str:
    """The usual name of an eye-space shape (English; translated like other server text)."""
    size = len(points)
    if size == 0:
        return ""
    if len(regions(points)) >= 2:
        return "{count} separate areas"  # called eyes only once the group is known to be alive
    xs = {x for x, _ in points}
    ys = {y for _, y in points}
    width, height = len(xs), len(ys)
    degrees = sorted(sum((x + dx, y + dy) in points for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) for x, y in points)
    in_line = width == 1 or height == 1
    if size == 1:
        return "one point"
    if size == 2:
        return "two points"
    if size == 3:
        return "straight three" if in_line else "bent three"
    if size == 4:
        if in_line:
            return "straight four"
        if width == 2 and height == 2:
            return "square four"
        if degrees == [1, 1, 1, 3]:
            return "pyramid four"
        return "bent four"
    if size == 5:
        if degrees == [1, 1, 1, 1, 4]:
            return "flower five"
        has_square = any({(x + 1, y), (x, y + 1), (x + 1, y + 1)} <= points for x, y in points)
        if {width, height} == {2, 3} and has_square:
            return "bulky five"
        return "five points"
    return "{size} points"


TECHNIQUE_PROBLEMS: dict[str, Problem] = {}
LIFE_TASKS: dict[int, Task] = {}  # problem id → solver task, for life-and-death positions


def build_techniques() -> None:
    for index, technique in enumerate(TECHNIQUES):
        board = board_from_diagram(technique.diagram)
        target = point_from_name(technique.target)
        region = frozenset(eye_space(board, target)) if technique.mode == "enclosed" else frozenset()
        task = Task(technique.mode, technique.attacker, target, region)
        solver = Solver(task, start_grid=board.grid)
        tree = build_tree(solver, Position(board, BLACK))
        marks = sorted(board.group_and_liberties(*target)[0]) if technique.mode == "tactic" else []
        problem = Problem(
            problem_id=FIRST_ID + index,
            level="9k",
            category=technique.category,
            goal=technique.goal,
            rows=tuple("".join(row) for row in board.grid),
            marks=tuple(marks),
            tree=tree,
        )
        TECHNIQUE_PROBLEMS[technique.key] = problem
        PROBLEMS_BY_ID[problem.problem_id] = problem  # reachable by id, but not listed in any level
        if technique.mode == "enclosed":
            LIFE_TASKS[problem.problem_id] = task


def life_status(problem_id: int, grid: list[list[str]]) -> dict | None:
    """Is the group alive, dead, or unsettled right now? And what eye space does it have?"""
    task = LIFE_TASKS.get(problem_id)
    if task is None:
        return None
    board = Board(19, [row[:] for row in grid])
    defender = opponent(task.attacker)
    space = eye_space(board, task.target) if board.get(*task.target) == defender else set()
    region = frozenset(task.region)
    if board.get(*task.target) != defender:
        status = "dead"
    else:
        solver = Solver(Task("enclosed", task.attacker, task.target, region))
        killed_if_attacker_first, _ = solver.attacker_wins(Position(board, task.attacker))
        killed_if_defender_first, _ = solver.attacker_wins(Position(board, defender))
        if not killed_if_attacker_first:
            status = "alive"
        elif killed_if_defender_first:
            status = "dead"
        else:
            status = "unsettled"
    return {
        "status": status,
        "owner": "B" if defender == BLACK else "W",
        "eye_space": sorted([list(point) for point in space]),
        "shape": shape_name(space),
        "size": len(space),
        "count": len(regions(space)),
    }


build_techniques()
