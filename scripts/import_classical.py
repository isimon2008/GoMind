"""Turn the classical problem collections (SGF files) into GoMind problems.

Run from the project folder:
    .venv/bin/python -m scripts.import_classical

- 3级–1级 (50 each): all 85 problems of 棋经众妙 (Gokyo Shumyo, 1812) plus the
  easiest problems of 玄玄棋经, sorted from easier to harder.
- 1段–9段 (25 each): the rest of 玄玄棋经 (Xuanxuan Qijing, 1349), spread from
  easier to harder.

Problems where White moves first get their colors swapped, so the player is
always Black. Every line is replayed with the rules; problems with an
illegal move are skipped.
"""

import json
from pathlib import Path

from gomind.rules import BLACK, EMPTY, WHITE, Board, IllegalMove, opponent
from gomind.sgf import Node, parse_collection, sgf_point

DATA = Path(__file__).resolve().parent.parent / "gomind" / "data"
OUTPUT = DATA / "classical.json"
SIZE = 19
# Stable ids: the book's number plus the problem's position in the file.
FIRST_ID = {"qjzm": 300_000_000, "xxqj": 310_000_000}
KYU_PER_LEVEL = 50
DAN_PER_LEVEL = 25
KYU_LEVELS = ["3k", "2k", "1k"]
DAN_LEVELS = [f"{n}d" for n in range(1, 10)]


def move_of(node: Node) -> tuple[str, tuple[int, int] | None] | None:
    for color in (BLACK, WHITE):
        if color in node.properties:
            return color, sgf_point(node.properties[color][0])
    return None


def setup(root: Node):
    """Read the starting stones and who moves first; return them with the node where moves begin."""
    board, player, node = Board(), None, root
    while True:
        for color in (BLACK, WHITE):
            for value in node.properties.get("A" + color, []):
                x, y = sgf_point(value)
                board.grid[y][x] = color
        for value in node.properties.get("PL", []):
            player = {"1": BLACK, "2": WHITE, "B": BLACK, "W": WHITE}.get(value, player)
        if len(node.children) == 1 and move_of(node.children[0]) is None:
            node = node.children[0]
        else:
            return board, player, node


def key(point) -> str:
    return f"{point[0]},{point[1]}"


def build_tree(children: list[Node], player: str, board: Board) -> dict:
    """Player-to-move node from the SGF variations. Moves marked TR are wrong answers."""
    tree = {"moves": {}, "refutations": {}}
    for child in children:
        move = move_of(child)
        if move is None or move[0] != player or move[1] is None:
            continue
        point = move[1]
        after_move = board.copy()
        after_move.play(*point, player)
        reply_node = next((c for c in child.children if move_of(c) and move_of(c)[0] != player), None)
        reply = move_of(reply_node)[1] if reply_node else None
        if "TR" in child.properties:
            tree["refutations"][key(point)] = list(reply) if reply else None
            continue
        entry = {"reply": None, "next": None}
        if reply:
            after_reply = after_move.copy()
            after_reply.play(*reply, opponent(player))
            next_tree = build_tree(reply_node.children, player, after_reply)
            entry = {"reply": list(reply), "next": next_tree if next_tree["moves"] else None}
        tree["moves"][key(point)] = entry
    return tree


def swap_colors(grid):
    swap = {BLACK: WHITE, WHITE: BLACK, EMPTY: EMPTY}
    return [[swap[point] for point in row] for row in grid]


def flip_tree(tree, flip):
    """Mirror every move top-to-bottom when `flip` is True."""
    if tree is None or not flip:
        return tree

    def flip_key(k):
        if k == "pass":
            return k
        x, y = (int(part) for part in k.split(","))
        return f"{x},{SIZE - 1 - y}"

    def flip_point(point):
        return [point[0], SIZE - 1 - point[1]] if point else None

    return {
        "moves": {
            flip_key(k): {"reply": flip_point(entry["reply"]), "next": flip_tree(entry["next"], flip)}
            for k, entry in tree["moves"].items()
        },
        "refutations": {flip_key(k): flip_point(reply) for k, reply in tree["refutations"].items()},
    }


def main_line_length(tree) -> int:
    length, node = 0, tree
    while node and node["moves"]:
        entry = next(iter(node["moves"].values()))
        length += 2 if entry["reply"] else 1
        node = entry["next"]
    return length


def convert(root: Node, category: str):
    board, player, start = setup(root)
    first_move = next((move_of(c) for c in start.children if move_of(c)), None)
    if first_move is None:
        return None
    player = player or first_move[0]
    try:
        tree = build_tree(start.children, player, board)
    except IllegalMove:
        return None
    if not tree["moves"]:
        return None

    marks = [list(sgf_point(value)) for node in (root, start) for value in node.properties.get("TR", [])]
    grid = board.grid if player == BLACK else swap_colors(board.grid)
    stone_rows = [y for y in range(SIZE) for x in range(SIZE) if grid[y][x] != EMPTY]
    flip = sum(stone_rows) / len(stone_rows) > SIZE / 2  # show it near the top of the board
    if flip:
        grid = grid[::-1]
        marks = [[x, SIZE - 1 - y] for x, y in marks]
    tree = flip_tree(tree, flip)
    stones = len(stone_rows)
    return {
        "category": category,
        "goal": "play",
        "board": ["".join(row) for row in grid],
        "marks": marks,
        "tree": tree,
        "difficulty": main_line_length(tree) * 2 + stones / 8,
    }


def load(file: str, category: str) -> list[dict]:
    roots = parse_collection((DATA / "classical" / file).read_text(encoding="latin-1"))
    problems = []
    for index, root in enumerate(roots):
        problem = convert(root, category)
        if problem:
            problems.append({"id": FIRST_ID[category] + index, **problem})
    print(f"{file}: {len(problems)} of {len(roots)} problems usable")
    return sorted(problems, key=lambda problem: problem["difficulty"])


def spread(problems: list[dict], count: int) -> list[dict]:
    """`count` problems evenly spaced from easiest to hardest."""
    step = len(problems) / count
    return [problems[int(index * step)] for index in range(count)]


def main():
    gokyo = load("qjzm-a.sgf", "qjzm")
    xuanxuan = load("xxqj.sgf", "xxqj")
    borrowed = KYU_PER_LEVEL * len(KYU_LEVELS) - len(gokyo)
    kyu = sorted(gokyo + xuanxuan[:borrowed], key=lambda problem: problem["difficulty"])
    dan = spread(xuanxuan[borrowed:], DAN_PER_LEVEL * len(DAN_LEVELS))

    output = []
    for problems, levels, per_level in [(kyu, KYU_LEVELS, KYU_PER_LEVEL), (dan, DAN_LEVELS, DAN_PER_LEVEL)]:
        for index, problem in enumerate(problems):
            problem.pop("difficulty")
            output.append({"level": levels[index // per_level], **problem})
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, separators=(",", ":")))
    print(f"Wrote {len(output)} problems to {OUTPUT}")


if __name__ == "__main__":
    main()
