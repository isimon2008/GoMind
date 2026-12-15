import pytest

from gomind.rules import BLACK, WHITE, Board, IllegalMove, area_score


def test_stone_with_no_liberties_is_captured():
    board = Board()
    for x, y in [(2, 3), (4, 3), (3, 2)]:
        board.play(x, y, BLACK)
    board.play(3, 3, WHITE)
    captured = board.play(3, 4, BLACK)
    assert captured == [(3, 3)]
    assert board.get(3, 3) == "."


def test_corner_stone_has_two_liberties():
    board = Board()
    board.play(0, 0, WHITE)
    _, liberties = board.group_and_liberties(0, 0)
    assert liberties == {(1, 0), (0, 1)}


def test_cannot_play_on_occupied_point():
    board = Board()
    board.play(5, 5, BLACK)
    with pytest.raises(IllegalMove):
        board.play(5, 5, WHITE)


def test_suicide_is_illegal_and_leaves_board_unchanged():
    board = Board()
    board.play(1, 0, WHITE)
    board.play(0, 1, WHITE)
    with pytest.raises(IllegalMove):
        board.play(0, 0, BLACK)
    assert board.get(0, 0) == "."


def test_ko_point_cannot_be_retaken():
    board = Board()
    with pytest.raises(IllegalMove):
        board.play(2, 1, BLACK, ko_point=(2, 1))


def test_area_score_counts_stones_and_surrounded_points():
    board = Board(5)
    for y in range(5):
        board.play(2, y, BLACK)
        board.play(3, y, WHITE)
    score = area_score(board)
    assert score == {BLACK: 15, WHITE: 10}


def test_a_group_touching_the_capturing_stone_twice_is_counted_once():
    # White's three corner stones touch the corner point from two sides.
    board = Board(9)
    for x, y, color in [(7, 8, WHITE), (7, 7, WHITE), (8, 7, WHITE), (6, 8, BLACK), (6, 7, BLACK), (7, 6, BLACK), (8, 6, BLACK)]:
        board.grid[y][x] = color
    captured = board.play(8, 8, BLACK)
    assert sorted(captured) == [(7, 7), (7, 8), (8, 7)]
