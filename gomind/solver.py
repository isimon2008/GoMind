"""A small life-and-death solver that reads out every variation of a local fight.

The fight is always about one target group: the attacker wins if the stone
at `target` is captured, the defender wins if it survives. Three modes keep
the search small enough to finish:

- "tactic": capturing races against a weak group (capture, ladder, net,
  snapback, escape). A target with three or more liberties counts as escaped.
- "enclosed": a group surrounded by a wall (live, kill, vital point, false eye).
  Moves are limited to the enclosed region; two real eyes means alive.
- "race": two groups next to each other fight by filling liberties.
"""

from dataclasses import dataclass, field

from gomind.rules import BLACK, EMPTY, WHITE, Board, IllegalMove, opponent

PASS = None


@dataclass(frozen=True)
class Task:
    mode: str
    attacker: str
    target: tuple[int, int]
    region: frozenset = frozenset()
    protect: tuple[int, int] | None = None
    max_depth: int = 80


@dataclass
class Position:
    board: Board
    to_move: str
    ko: tuple[int, int] | None = None
    passes: int = 0

    def key(self) -> tuple:
        return ("".join("".join(row) for row in self.board.grid), self.to_move, self.ko, self.passes)


def play(position: Position, move: tuple[int, int] | None) -> Position | None:
    """Return the position after `move`, or None if the move is illegal (including ko)."""
    if move is PASS:
        return Position(position.board, opponent(position.to_move), None, position.passes + 1)
    if move == position.ko:
        return None
    board = position.board.copy()
    try:
        captured = board.play(*move, position.to_move)
    except IllegalMove:
        return None
    ko = None
    if len(captured) == 1:
        group, liberties = board.group_and_liberties(*move)
        if len(group) == 1 and len(liberties) == 1:
            ko = captured[0]
    return Position(board, opponent(position.to_move), ko, 0)


def has_two_real_eyes(board: Board, point: tuple[int, int]) -> bool:
    """True if the group has two empty points surrounded only by that same group."""
    group, liberties = board.group_and_liberties(*point)
    eyes = [lib for lib in liberties if all(n in group for n in board.neighbors(*lib))]
    return len(eyes) >= 2


@dataclass
class Solver:
    task: Task
    start_grid: list | None = None
    memo: dict = field(default_factory=dict)
    hit_depth_limit: bool = False

    @property
    def defender(self) -> str:
        return opponent(self.task.attacker)

    def candidates(self, position: Position) -> list:
        """Moves worth trying. In tactics, moves away from the target's liberties
        (like a net) are only tried in the problem's starting position."""
        board, task = position.board, self.task
        if task.mode == "enclosed":
            moves = [p for p in sorted(task.region) if board.get(*p) == EMPTY]
            return moves + [PASS]

        _, target_liberties = board.group_and_liberties(*task.target)
        if task.mode == "race":
            points = set(target_liberties)
            if task.protect and board.get(*task.protect) == task.attacker:
                points |= board.group_and_liberties(*task.protect)[1]
            return sorted(points) + [PASS]

        if position.to_move == task.attacker:
            points = set(target_liberties)
            if position.board.grid == self.start_grid:
                for liberty in target_liberties:
                    points |= {n for n in board.neighbors(*liberty) if board.get(*n) == EMPTY}
            return sorted(points)

        points = set(target_liberties)
        target_group, _ = board.group_and_liberties(*task.target)
        for x, y in target_group:
            for neighbor in board.neighbors(x, y):
                if board.get(*neighbor) == task.attacker:
                    _, liberties = board.group_and_liberties(*neighbor)
                    if len(liberties) <= 2:
                        points |= liberties
        return sorted(points) or [PASS]

    def decided(self, position: Position) -> bool | None:
        """Return True/False if the attacker has already won/lost, else None."""
        board, task = position.board, self.task
        if board.get(*task.target) != self.defender:
            return True
        if task.protect and board.get(*task.protect) != task.attacker:
            return False
        if position.passes >= 2:
            return False
        if task.mode == "enclosed" and has_two_real_eyes(board, task.target):
            return False
        if task.mode == "tactic":
            _, liberties = board.group_and_liberties(*task.target)
            if len(liberties) >= 3:
                return False
        return None

    def attacker_wins(self, position: Position, depth: int = 0) -> tuple[bool, int]:
        """Return (does the attacker win with best play, how many moves until it is decided)."""
        result = self.decided(position)
        if result is not None:
            return result, 0
        if depth >= self.task.max_depth:
            self.hit_depth_limit = True
            return False, 0
        key = position.key()
        if key in self.memo:
            return self.memo[key]

        attacker_to_move = position.to_move == self.task.attacker
        best = None
        for move in self.candidates(position):
            child = play(position, move)
            if child is None:
                continue
            wins, length = self.attacker_wins(child, depth + 1)
            outcome = (wins, length + 1)
            if attacker_to_move:
                # Attacker wants a win, as fast as possible.
                if best is None or (wins and (not best[0] or outcome[1] < best[1])):
                    best = outcome
                if wins and outcome[1] == 1:
                    break
            else:
                # Defender wants a loss for the attacker, or to resist as long as possible.
                if best is None or (not wins and best[0]) or (wins == best[0] and wins and outcome[1] > best[1]):
                    best = outcome
                if not wins:
                    break
        if best is None:
            best = (False, 0)
        self.memo[key] = best
        return best


def black_wins(solver: Solver, position: Position) -> bool:
    wins, _ = solver.attacker_wins(position)
    return wins if solver.task.attacker == BLACK else not wins


def move_key(move: tuple[int, int]) -> str:
    return f"{move[0]},{move[1]}"


def winning_black_moves(solver: Solver, position: Position) -> list:
    winners = []
    for move in solver.candidates(position):
        if move is PASS:
            continue
        child = play(position, move)
        if child is not None and black_wins(solver, child):
            winners.append(move)
    return winners


def white_threats(solver: Solver, position: Position) -> list:
    """White moves that Black must answer: if Black passed afterwards, White would succeed."""
    threats = []
    for move in solver.candidates(position):
        if move is PASS:
            continue
        child = play(position, move)
        if child is None:
            continue
        # Black passes; White moves again (not counted as a second pass).
        if not black_wins(solver, Position(child.board, WHITE)):
            _, length = solver.attacker_wins(child)
            threats.append((length, move, child))
    return threats


def build_tree(solver: Solver, position: Position, depth: int = 0) -> dict:
    """Black-to-move node: every winning Black move with White's strongest reply."""
    node = {"moves": {}, "refutations": {}}
    for move in solver.candidates(position):
        child = None if move is PASS else play(position, move)
        if move is not PASS and child is None:
            continue
        if move is not PASS and black_wins(solver, child):
            entry = {"reply": None, "next": None}
            if solver.decided(child) is None and depth < 20:
                threats = white_threats(solver, child)
                if threats:
                    # Among White's threats, play the one that resists longest.
                    _, reply, after_reply = max(threats, key=lambda threat: threat[0])
                    entry = {"reply": list(reply), "next": build_tree(solver, after_reply, depth + 1)}
            node["moves"][move_key(move)] = entry
        else:
            after = play(position, PASS) if move is PASS else child
            node["refutations"]["pass" if move is PASS else move_key(move)] = refutation(solver, after)
    if "pass" not in node["refutations"]:
        node["refutations"]["pass"] = refutation(solver, play(position, PASS))
    return node


def refutation(solver: Solver, position: Position) -> list | None:
    """White's best answer to a wrong Black move."""
    best = None
    for move in solver.candidates(position):
        if move is PASS:
            continue
        child = play(position, move)
        if child is None:
            continue
        if not black_wins(solver, child):
            return list(move)
        best = best or list(move)
    return best


def main_line(tree: dict) -> list:
    """The first correct line through the tree, as alternating Black/White moves."""
    line, node = [], tree
    while node and node["moves"]:
        key, entry = next(iter(node["moves"].items()))
        line.append([int(part) for part in key.split(",")])
        if entry["reply"] is None:
            break
        line.append(entry["reply"])
        node = entry["next"]
    return line


__all__ = ["BLACK", "WHITE", "Task", "Position", "Solver", "build_tree", "main_line", "winning_black_moves"]
