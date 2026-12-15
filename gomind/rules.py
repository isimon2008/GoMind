"""Go rules: placing stones, liberties, captures, and illegal moves."""

from dataclasses import dataclass, field

EMPTY = "."
BLACK = "B"
WHITE = "W"


class IllegalMove(Exception):
    """Raised when a move breaks the rules; the message explains why."""


def opponent(color: str) -> str:
    return WHITE if color == BLACK else BLACK


@dataclass
class Board:
    size: int = 19
    grid: list[list[str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.grid:
            self.grid = [[EMPTY] * self.size for _ in range(self.size)]

    def copy(self) -> "Board":
        return Board(self.size, [row[:] for row in self.grid])

    def get(self, x: int, y: int) -> str:
        return self.grid[y][x]

    def on_board(self, x: int, y: int) -> bool:
        return 0 <= x < self.size and 0 <= y < self.size

    def neighbors(self, x: int, y: int) -> list[tuple[int, int]]:
        candidates = [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]
        return [(nx, ny) for nx, ny in candidates if self.on_board(nx, ny)]

    def group_and_liberties(self, x: int, y: int) -> tuple[set, set]:
        """Return the connected stones containing (x, y) and their empty neighbors."""
        color = self.get(x, y)
        group, liberties, to_visit = {(x, y)}, set(), [(x, y)]
        while to_visit:
            cx, cy = to_visit.pop()
            for nx, ny in self.neighbors(cx, cy):
                neighbor = self.get(nx, ny)
                if neighbor == EMPTY:
                    liberties.add((nx, ny))
                elif neighbor == color and (nx, ny) not in group:
                    group.add((nx, ny))
                    to_visit.append((nx, ny))
        return group, liberties

    def play(self, x: int, y: int, color: str, ko_point: tuple[int, int] | None = None) -> list[tuple[int, int]]:
        """Place a stone, remove captured enemy stones, and return what was captured.

        `ko_point` is the point the player may not retake on this move because of ko.
        """
        if not self.on_board(x, y):
            raise IllegalMove("That point is off the board.")
        if (x, y) == ko_point:
            raise IllegalMove("Ko: you cannot take back right away. Play somewhere else first.")
        if self.get(x, y) != EMPTY:
            raise IllegalMove("That point already has a stone on it.")

        self.grid[y][x] = color
        captured = []
        for nx, ny in self.neighbors(x, y):
            if self.get(nx, ny) == opponent(color) and (nx, ny) not in captured:  # a group touching twice counts once
                group, liberties = self.group_and_liberties(nx, ny)
                if not liberties:
                    captured.extend(group)
        for cx, cy in captured:
            self.grid[cy][cx] = EMPTY

        if not captured and not self.group_and_liberties(x, y)[1]:
            self.grid[y][x] = EMPTY
            raise IllegalMove("Suicide: your stone would have no liberties.")
        return captured


def territory(board: Board) -> dict:
    """The empty points each side surrounds on its own, as {color: set of (x, y)}."""
    owned = {BLACK: set(), WHITE: set()}
    seen = set()
    for y in range(board.size):
        for x in range(board.size):
            if board.get(x, y) != EMPTY or (x, y) in seen:
                continue
            region, borders, to_visit = {(x, y)}, set(), [(x, y)]
            while to_visit:
                for neighbor in board.neighbors(*to_visit.pop()):
                    color = board.get(*neighbor)
                    if color == EMPTY and neighbor not in region:
                        region.add(neighbor)
                        to_visit.append(neighbor)
                    elif color != EMPTY:
                        borders.add(color)
            seen |= region
            if len(borders) == 1:
                owned[borders.pop()] |= region
    return owned


def area_score(board: Board) -> dict:
    """Chinese (area) scoring: each side's stones plus the empty points only it surrounds."""
    owned = territory(board)
    stones = [point for row in board.grid for point in row]
    return {color: stones.count(color) + len(owned[color]) for color in (BLACK, WHITE)}
