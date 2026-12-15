"""Generate 死活题 and keep only the ones the solver proves correct.

Run from the project folder:
    .venv/bin/python -m scripts.generate_problems

Every kept problem has exactly one correct first move (races may have several
equivalent ones), and Black loses if Black passes instead. Problems that are
the same shape rotated, mirrored, moved along the edge, or with colors
swapped count as duplicates.
"""

import hashlib
import json
import random
from pathlib import Path

from gomind.rules import BLACK, EMPTY, WHITE, Board, opponent
from gomind.solver import PASS, Position, Solver, Task, black_wins, build_tree, main_line, play, winning_black_moves

OUTPUT = Path(__file__).resolve().parent.parent / "gomind" / "data" / "problems.json"
SIZE = 19
SEED = 124
ATTEMPTS = 20000  # per category

# How many generated problems of each category each level gets (9级 is the easiest).
LEVEL_QUOTAS = {
    "9k": {"capture": 30, "escape": 20},
    "8k": {"capture": 10, "escape": 20, "ladder": 20},
    "7k": {"escape": 10, "ladder": 20, "net": 20},
    "6k": {"ladder": 10, "net": 20, "snapback": 20},
    "5k": {"net": 4, "snapback": 20, "false_eye": 10, "race": 10, "vital_point": 6},
    "4k": {"snapback": 10, "false_eye": 10, "vital_point": 20, "race": 10},
}
# 3级 and up come from the classical collections (scripts/import_classical.py).


# ---------- Shapes and symmetry ----------

def neighbors(x, y):
    return [(nx, ny) for nx, ny in [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)] if 0 <= nx < SIZE and 0 <= ny < SIZE]


def surrounding(x, y):
    """The up-to-eight points around (x, y), including diagonals."""
    return [
        (x + dx, y + dy)
        for dx in (-1, 0, 1)
        for dy in (-1, 0, 1)
        if (dx or dy) and 0 <= x + dx < SIZE and 0 <= y + dy < SIZE
    ]


def transform(point, symmetry):
    x, y = point
    if symmetry & 1:
        x = SIZE - 1 - x
    if symmetry & 2:
        y = SIZE - 1 - y
    if symmetry & 4:
        x, y = y, x
    return x, y


def canonical_shape(board: Board) -> str:
    """A name for the shape that ignores rotation, mirroring, color, and small shifts."""
    stones = [(x, y, board.get(x, y)) for y in range(SIZE) for x in range(SIZE) if board.get(x, y) != EMPTY]
    names = []
    for symmetry in range(8):
        for swap in (False, True):
            moved = [(*transform((x, y), symmetry), opponent(color) if swap else color) for x, y, color in stones]
            min_x = min(x for x, _, _ in moved)
            min_y = min(y for _, y, _ in moved)
            max_x = max(x for x, _, _ in moved)
            max_y = max(y for _, y, _ in moved)
            edges = tuple(min(distance, 3) for distance in (min_x, min_y, SIZE - 1 - max_x, SIZE - 1 - max_y))
            cells = sorted((x - min_x, y - min_y, color) for x, y, color in moved)
            names.append(repr((edges, cells)))
    return min(names)


def random_polyomino(rng, start, size, blocked=frozenset()):
    shape = {start}
    while len(shape) < size:
        frontier = [n for point in shape for n in neighbors(*point) if n not in shape and n not in blocked]
        if not frontier:
            break
        shape.add(rng.choice(frontier))
    return shape


def liberties_of(board, points):
    return {n for point in points for n in neighbors(*point) if board.get(*n) == EMPTY}


def no_other_group_in_atari(board: Board, target) -> bool:
    target_group, _ = board.group_and_liberties(*target)
    for y in range(SIZE):
        for x in range(SIZE):
            if board.get(x, y) != EMPTY and (x, y) not in target_group:
                if len(board.group_and_liberties(x, y)[1]) <= 1:
                    return False
    return True


# ---------- Candidate positions ----------

def random_anchor(rng):
    kind = rng.choice(["corner", "edge", "edge", "center"])
    if kind == "corner":
        return rng.randint(1, 4), rng.randint(1, 4)
    if kind == "edge":
        return rng.randint(6, 12), rng.randint(0, 3)
    return rng.randint(6, 12), rng.randint(6, 12)


def add_extra_stones(rng, board, around, count):
    for _ in range(count):
        x0, y0 = rng.choice(sorted(around))
        x, y = x0 + rng.randint(-3, 3), y0 + rng.randint(-3, 3)
        if not (0 <= x < SIZE and 0 <= y < SIZE) or board.get(x, y) != EMPTY:
            continue
        touching = [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy)]
        if any(0 <= tx < SIZE and 0 <= ty < SIZE and board.get(tx, ty) != EMPTY for tx, ty in touching):
            board.grid[y][x] = rng.choice([BLACK, WHITE])


def tactic_candidate(rng, defender_color, liberty_count):
    """A group of `defender_color` with exactly `liberty_count` liberties, plus nearby stones."""
    board = Board()
    group = random_polyomino(rng, random_anchor(rng), rng.randint(1, 3))
    for x, y in group:
        board.grid[y][x] = defender_color
    liberties = sorted(liberties_of(board, group))
    if len(liberties) <= liberty_count:
        return None
    rng.shuffle(liberties)
    for x, y in liberties[liberty_count:]:
        board.grid[y][x] = opponent(defender_color)
    add_extra_stones(rng, board, group, rng.randint(0, 4))
    return finish_tactic(board, min(group), liberty_count)


def net_candidate(rng):
    """A white stone escaping diagonally, with a white stone further out that breaks the ladder."""
    board = Board()
    x, y = rng.randint(3, 7), rng.randint(3, 7)
    group = random_polyomino(rng, (x, y), rng.choice([1, 1, 2]), blocked={(x + 1, y), (x, y + 1)})
    for gx, gy in group:
        board.grid[gy][gx] = WHITE
    for lx, ly in liberties_of(board, group):
        if (lx, ly) not in {(x + 1, y), (x, y + 1)}:
            board.grid[ly][lx] = BLACK
    distance = rng.randint(2, 5)
    breaker = (x + distance + rng.randint(-1, 1), y + distance + rng.randint(-1, 1))
    if board.get(*breaker) == EMPTY:
        board.grid[breaker[1]][breaker[0]] = WHITE
    add_extra_stones(rng, board, group, rng.randint(0, 2))
    return finish_tactic(board, (x, y), 2)


def snapback_candidate(rng):
    """A white group that connects out at A unless Black throws in there.

    A touches the group, its other liberty B, and one outside white stone.
    A black stone at A is captured at B, and then the group has only A left.
    """
    board = Board()
    start = (rng.randint(2, 8), rng.choice([0, 0, 1]))
    group = random_polyomino(rng, start, rng.randint(2, 4))
    for gx, gy in group:
        board.grid[gy][gx] = WHITE
    liberties = sorted(liberties_of(board, group))
    choices = []
    for a in liberties:
        for b in neighbors(*a):
            others = [n for n in neighbors(*a) if n != b and n not in group]
            if b in liberties and len(others) == 1 and not any(n in group for n in neighbors(*others[0])):
                choices.append((a, b, others[0]))
    if not choices:
        return None
    a, b, outside = rng.choice(choices)
    board.grid[outside[1]][outside[0]] = WHITE
    previous, tip = a, outside
    for _ in range(2):
        # Extend the outside stone away from A so White really could connect out.
        away = (2 * tip[0] - previous[0], 2 * tip[1] - previous[1])
        if not (0 <= away[0] < SIZE and 0 <= away[1] < SIZE) or board.get(*away) != EMPTY:
            break
        board.grid[away[1]][away[0]] = WHITE
        previous, tip = tip, away
    for point in liberties:
        if point not in (a, b) and point != outside:
            board.grid[point[1]][point[0]] = BLACK
    for point in neighbors(*b):
        if point != a and board.get(*point) == EMPTY:
            board.grid[point[1]][point[0]] = BLACK
    add_extra_stones(rng, board, group, rng.randint(0, 2))
    return finish_tactic(board, min(group), 2)


def finish_tactic(board, target, liberty_count):
    if len(board.group_and_liberties(*target)[1]) != liberty_count:
        return None
    if not no_other_group_in_atari(board, target):
        return None
    return board, target, sorted(board.group_and_liberties(*target)[0])


def turn_point(point, symmetry):
    return list(transform(tuple(point), symmetry))


def turn_key(key, symmetry):
    if key == "pass":
        return key
    x, y = transform(tuple(int(part) for part in key.split(",")), symmetry)
    return f"{x},{y}"


def turn_tree(node, symmetry):
    """The same solution tree with every move turned by `symmetry`."""
    if node is None:
        return None
    return {
        "moves": {
            turn_key(key, symmetry): {
                "reply": turn_point(entry["reply"], symmetry) if entry["reply"] else None,
                "next": turn_tree(entry["next"], symmetry),
            }
            for key, entry in node["moves"].items()
        },
        "refutations": {
            turn_key(key, symmetry): turn_point(reply, symmetry) if reply else None
            for key, reply in node["refutations"].items()
        },
    }


def turn_board(board, symmetry):
    turned = Board()
    for y in range(SIZE):
        for x in range(SIZE):
            tx, ty = transform((x, y), symmetry)
            turned.grid[ty][tx] = board.get(x, y)
    return turned


def enclosed_candidate(rng):
    """A group with an enclosed eye space on the edge, surrounded by a wall."""
    board = Board()
    x0 = rng.choice([0, 4])
    eye_space = random_polyomino(rng, (x0, 0), rng.randint(3, 6))
    if any(y > 2 for _, y in eye_space):
        return None
    wall = {n for point in eye_space for n in surrounding(*point)} - eye_space
    outer = {n for point in wall for n in surrounding(*point)} - wall - eye_space
    defender = rng.choice([BLACK, WHITE])
    for x, y in wall:
        board.grid[y][x] = defender
    for x, y in outer:
        board.grid[y][x] = opponent(defender)
    target = min(wall)
    group, liberties = board.group_and_liberties(*target)
    if group != wall or liberties != eye_space:
        return None
    intruder = rng.choice([None, None, opponent(defender), defender])
    if intruder:
        x, y = rng.choice(sorted(eye_space))
        board.grid[y][x] = intruder
    return board, target, eye_space, defender


def false_eye_candidates():
    """White groups whose two eyes can be made false by cutting under the middle stone."""
    for start in (0, 1, 2, 3):
        for left in (1, 2, 3):
            for right in (1, 2, 3):
                board = Board()
                defender_points = set()
                x = start
                if start:
                    defender_points.add((start - 1, 0))
                eye_space = {(x + i, 0) for i in range(left)}
                middle = x + left
                defender_points.add((middle, 0))
                eye_space |= {(middle + 1 + i, 0) for i in range(right)}
                right_wall = middle + right + 1
                defender_points.add((right_wall, 0))
                cut = (middle, 1)
                for column in range(start - 1 if start else 0, right_wall + 1):
                    if column != middle:
                        defender_points.add((column, 1))
                region = eye_space | {cut}
                outer = {n for point in defender_points | {cut} for n in neighbors(*point)} - defender_points - region
                for px, py in defender_points:
                    board.grid[py][px] = WHITE
                for px, py in outer:
                    board.grid[py][px] = BLACK
                yield board, (0 if start == 0 else start - 1, 1), region


def race_candidates():
    """Two groups side by side on the edge with the same number of liberties."""
    for column in (1, 2, 3, 6):
        for height in (2, 3, 4, 5):
            for liberties in range(1, height + 1):
                for from_top in (True, False):
                    board = Board()
                    black_side, black_col, white_col, white_side = column, column + 1, column + 2, column + 3
                    for row in range(height + 1):
                        board.grid[row][column - 1] = WHITE
                        board.grid[row][white_side + 1] = BLACK
                    for row in range(height):
                        board.grid[row][black_col] = BLACK
                        board.grid[row][white_col] = WHITE
                    board.grid[height][black_side] = WHITE
                    board.grid[height][black_col] = WHITE
                    board.grid[height][white_col] = BLACK
                    board.grid[height][white_side] = BLACK
                    empty_rows = list(range(liberties)) if from_top else list(range(height - liberties, height))
                    for row in range(height):
                        if row not in empty_rows:
                            board.grid[row][black_side] = WHITE
                            board.grid[row][white_side] = BLACK
                    yield board, (white_col, 0), (black_col, 0)


# ---------- Checking and classifying ----------

def solve(board, task, unique=True):
    solver = Solver(task, start_grid=board.grid)
    start = Position(board, BLACK)
    if black_wins(solver, Position(board, WHITE)):
        return None  # Black is already fine without playing; not a real problem.
    winners = winning_black_moves(solver, start)
    if not winners or (unique and len(winners) != 1):
        return None
    tree = build_tree(solver, start)
    if solver.hit_depth_limit:
        return None
    return tree


def classify_attack(board, target, line):
    black_moves = line[0::2]
    if len(line) == 1:
        return "capture"
    _, target_liberties = board.group_and_liberties(*target)
    replayed = board.copy()
    sacrificed = set()
    for index, (x, y) in enumerate(line):
        color = BLACK if index % 2 == 0 else WHITE
        captured = replayed.play(x, y, color)
        if color == WHITE and captured:
            sacrificed |= set(captured)
    if any(tuple(move) in sacrificed for move in black_moves[1:]):
        return "snapback"
    if tuple(black_moves[0]) not in target_liberties:
        return "net"
    if len(black_moves) >= 3:
        return "ladder"
    return None


def generate():
    rng = random.Random(SEED)
    found = {category: [] for category in ["capture", "escape", "ladder", "net", "snapback", "false_eye", "vital_point", "race"]}
    seen = set()
    wanted = {category: sum(quota.get(category, 0) for quota in LEVEL_QUOTAS.values()) for category in found}

    def keep(category, board, tree, goal, marks):
        shape = canonical_shape(board)
        if shape in seen or len(found[category]) >= wanted[category] * 2:
            return
        seen.add(shape)
        # Show it in the top-left or top-right, so it is visible right below the introduction.
        symmetry = rng.choice([0, 1])
        found[category].append({
            # Stable id from the shape, so saved progress still points at the same problem after regenerating.
            "id": int(hashlib.sha256(shape.encode()).hexdigest()[:7], 16),
            "category": category,
            "goal": goal,
            "board": ["".join(row) for row in turn_board(board, symmetry).grid],
            "marks": [turn_point(point, symmetry) for point in marks],
            "tree": turn_tree(tree, symmetry),
            "length": len(main_line(tree)),
        })

    for board, target, region in false_eye_candidates():
        tree = solve(board, Task("enclosed", BLACK, target, frozenset(region)))
        if tree:
            keep("false_eye", board, tree, "kill", [])

    for board, target, protect in race_candidates():
        tree = solve(board, Task("race", BLACK, target, protect=protect), unique=False)
        if tree:
            keep("race", board, tree, "race", sorted(board.group_and_liberties(*target)[0]))

    def attack(candidate_maker, wanted_category):
        def attempt():
            candidate = candidate_maker()
            if candidate:
                board, target, marks = candidate
                tree = solve(board, Task("tactic", BLACK, target))
                if tree and classify_attack(board, target, main_line(tree)) == wanted_category:
                    keep(wanted_category, board, tree, "capture", marks)
        return attempt

    def escape():
        candidate = tactic_candidate(rng, BLACK, 1)
        if candidate:
            board, target, marks = candidate
            tree = solve(board, Task("tactic", WHITE, target))
            if tree:
                keep("escape", board, tree, "escape", marks)

    def vital_point():
        candidate = enclosed_candidate(rng)
        if candidate:
            board, target, eye_space, defender = candidate
            tree = solve(board, Task("enclosed", opponent(defender), target, frozenset(eye_space)))
            if tree:
                keep("vital_point", board, tree, "live" if defender == BLACK else "kill", [])

    makers = {
        "capture": attack(lambda: tactic_candidate(rng, WHITE, 1), "capture"),
        "escape": escape,
        "ladder": attack(lambda: tactic_candidate(rng, WHITE, 2), "ladder"),
        "net": attack(lambda: net_candidate(rng), "net"),
        "snapback": attack(lambda: snapback_candidate(rng), "snapback"),
        "vital_point": vital_point,
    }
    for category, attempt in makers.items():
        for _ in range(ATTEMPTS):
            if len(found[category]) >= wanted[category] * 2:
                break
            attempt()
    return found


def assign_levels(found):
    """Give easier (shorter) problems of each category to easier levels."""
    for problems in found.values():
        problems.sort(key=lambda problem: problem["length"])
    problems_out = []
    used = {category: 0 for category in found}
    for level, quota in LEVEL_QUOTAS.items():
        for category, count in quota.items():
            for _ in range(count):
                pool = found[category]
                if used[category] >= len(pool):
                    print(f"Not enough {category} problems for {level}")
                    continue
                problem = dict(pool[used[category]])
                used[category] += 1
                problem.pop("length")
                problems_out.append({"level": level, **problem})
    return problems_out


def main():
    found = generate()
    for category, problems in found.items():
        print(f"{category}: {len(problems)} found")
    problems = assign_levels(found)
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(problems, ensure_ascii=False, separators=(",", ":")))
    print(f"Wrote {len(problems)} problems to {OUTPUT}")


if __name__ == "__main__":
    main()
