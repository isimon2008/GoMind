"""Which joseki the AI knows at each level.

Weak players have never studied joseki, but KataGo's human-like network plays them even at
its 20 kyu profile, and at stronger profiles it often does not play the ones in our lessons.
So before each AI move on a 19×19 board, every corner is compared with the joseki taught in
GoMind (in all 8 orientations). If a corner is following a joseki and White plays next, the
AI avoids the joseki move when its level does not know that joseki, and usually plays it
when it does.
"""

from gomind.joseki import JOSEKI, VIEW

BOARD = 19
# GoMind levels up to 5 kyu know no joseki; 4 kyu to 1 kyu know the beginner and basic ones;
# dan levels know them all.
KNOWN_JOSEKI_LEVELS = {
    **{f"{n}k": set() for n in range(9, 4, -1)},
    **{f"{n}k": {"beginner", "basic"} for n in range(4, 0, -1)},
}
ALL_LEVELS = {"beginner", "basic", "advanced"}
# How often a level plays the joseki move it knows (otherwise KataGo chooses as usual).
PLAY_KNOWN_JOSEKI = {f"{n}k": 0.75 for n in range(4, 0, -1)}
DAN_PLAY_KNOWN_JOSEKI = 0.9
# A joseki has started once the corner has its first stone and the reply to it.
MIN_MOVES_PLAYED = 2


def _orientations() -> list[dict]:
    """The 8 ways to turn and flip the board, each as a map from board point to its point
    in the joseki's own orientation (the top-right corner)."""
    last = BOARD - 1
    turns = [
        lambda x, y: (x, y), lambda x, y: (last - x, y), lambda x, y: (x, last - y), lambda x, y: (last - x, last - y),
        lambda x, y: (y, x), lambda x, y: (last - y, x), lambda x, y: (y, last - x), lambda x, y: (last - y, last - x),
    ]
    points = [(x, y) for y in range(BOARD) for x in range(BOARD)]
    return [{point: turn(*point) for point in points} for turn in turns]


ORIENTATIONS = _orientations()


def _in_view(point) -> bool:
    return VIEW["x0"] <= point[0] <= VIEW["x1"] and VIEW["y0"] <= point[1] <= VIEW["y1"]


def known_levels(level: str) -> set[str]:
    return KNOWN_JOSEKI_LEVELS.get(level, ALL_LEVELS)


def known_joseki_rate(level: str) -> float:
    if level.endswith("d"):
        return DAN_PLAY_KNOWN_JOSEKI
    return PLAY_KNOWN_JOSEKI.get(level, 0.0)


def unknown_joseki_moves(moves: list, level: str, size: int = BOARD) -> list[tuple[int, int]]:
    """Board points where White would continue a joseki this level does not know."""
    known = known_levels(level)
    return next_joseki_moves(moves, [joseki for joseki in JOSEKI.values() if joseki.level not in known], size)


def known_joseki_moves(moves: list, level: str, size: int = BOARD) -> list[tuple[int, int]]:
    """Board points where White would continue a joseki this level knows."""
    known = known_levels(level)
    return next_joseki_moves(moves, [joseki for joseki in JOSEKI.values() if joseki.level in known], size)


def next_joseki_moves(moves: list, joseki_list: list, size: int = BOARD) -> list[tuple[int, int]]:
    """Board points where White would continue one of these joseki in some corner."""
    lines = [[step["move"] for step in joseki.moves] for joseki in joseki_list]
    if size != BOARD or not lines or len(moves) % 2 == 0:
        return []  # small boards have no joseki here, and it is not White's turn
    found = set()
    for orientation in ORIENTATIONS:
        back = {turned: point for point, turned in orientation.items()}
        corner = [(index, orientation[move]) for index, move in enumerate(moves) if move and _in_view(orientation[move])]
        if len(corner) < MIN_MOVES_PLAYED:
            continue
        # Joseki moves alternate colors, and the last one must be Black's so White plays next.
        colors = [index % 2 for index, _ in corner]
        if any(a == b for a, b in zip(colors, colors[1:])) or colors[-1] != 0:
            continue
        shape = [point for _, point in corner]
        for line in lines:
            if len(line) > len(shape) and line[:len(shape)] == shape:
                found.add(back[line[len(shape)]])
    return sorted(found)
