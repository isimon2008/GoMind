"""The solver must agree with life-and-death facts every Go player knows."""

from gomind.problems import point_from_name
from gomind.rules import BLACK, WHITE, Board
from gomind.solver import Position, Solver, Task, black_wins, winning_black_moves


def board_from_diagram(diagram: str) -> Board:
    board = Board()
    for y, row in enumerate(diagram.strip().splitlines()):
        for x, symbol in enumerate(row.split()):
            board.grid[y][x] = {"X": BLACK, "O": WHITE, ".": "."}[symbol]
    return board


def black_answers(diagram: str, attacker: str, target: str) -> list:
    board = board_from_diagram(diagram)
    target_point = point_from_name(target)
    region = frozenset((x, y) for y in range(19) for x in range(19) if board.get(x, y) == "." and y < 3 and x < 6)
    solver = Solver(Task("enclosed", attacker, target_point, region))
    return winning_black_moves(solver, Position(board, BLACK))


STRAIGHT_THREE = """
X . . . X O
X X X X X O
O O O O O O
"""

BENT_THREE_IN_CORNER = """
. . X O
. X X O
X X O O
O O O .
"""

WHITE_BULKY_FIVE = """
O . . . O X
O . . O O X
O O O O X X
X X X X . .
"""

STRAIGHT_FOUR = """
X . . . . X O
X X X X X X O
O O O O O O O
"""


def test_straight_three_lives_only_in_the_middle():
    assert black_answers(STRAIGHT_THREE, WHITE, "A18") == [point_from_name("C19")]


def test_bent_three_in_the_corner_lives_at_the_bend():
    assert black_answers(BENT_THREE_IN_CORNER, WHITE, "C19") == [point_from_name("A19")]


def test_bulky_five_is_killed_only_at_the_vital_point():
    assert black_answers(WHITE_BULKY_FIVE, BLACK, "A19") == [point_from_name("C19")]


def test_straight_four_is_alive_even_if_white_moves_first():
    board = board_from_diagram(STRAIGHT_FOUR)
    region = frozenset(point_from_name(name) for name in ["B19", "C19", "D19", "E19"])
    solver = Solver(Task("enclosed", WHITE, point_from_name("A19"), region))
    assert black_wins(solver, Position(board, WHITE))


def test_ladder_captures_a_stone_with_two_liberties():
    board = board_from_diagram("""
        . . . . . .
        . X X . . .
        X O . . . .
        . . . . . .
    """)
    target = point_from_name("B17")
    solver = Solver(Task("tactic", BLACK, target), start_grid=board.grid)
    assert black_wins(solver, Position(board, BLACK))


def test_ladder_breaker_saves_the_stone():
    board = board_from_diagram("""
        . . . . . . . .
        . X X . . . . .
        X O . . . . . .
        . . . . . . . .
        . . . . . . . .
        . . . . . O . .
    """)
    target = point_from_name("B17")
    solver = Solver(Task("tactic", BLACK, target), start_grid=board.grid)
    winners = winning_black_moves(solver, Position(board, BLACK))
    assert point_from_name("B16") not in winners and point_from_name("C17") not in winners
