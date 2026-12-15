from gomind.engine import point_from_gtp
from gomind.joseki_book import known_joseki_moves, known_joseki_rate, unknown_joseki_moves


def game(*vertices):
    return [point_from_gtp(v) if v != "pass" else None for v in vertices]


# A beginner joseki: Black's star point Q16, White's low approach R14, Black's knight's
# move O17. White's joseki answer is R11.
STAR_KNIGHT = game("Q16", "R14", "O17")


def test_weak_levels_avoid_the_next_joseki_move():
    assert unknown_joseki_moves(STAR_KNIGHT, "9k") == [point_from_gtp("R11")]


def test_the_same_joseki_is_recognized_in_every_corner():
    # The same shape turned to the bottom-left corner: Q16→D4, R14→C6, O17→F3, R11→C9.
    assert unknown_joseki_moves(game("D4", "C6", "F3"), "7k") == [point_from_gtp("C9")]
    # Mirrored along the diagonal in the same corner: R14 and O17 swap places, R11→L17.
    assert unknown_joseki_moves(game("Q16", "O17", "R14"), "5k") == [point_from_gtp("L17")]


def test_four_kyu_and_up_know_the_basic_joseki():
    assert unknown_joseki_moves(STAR_KNIGHT, "4k") == []
    assert unknown_joseki_moves(STAR_KNIGHT, "3d") == []


def test_four_kyu_still_avoids_advanced_joseki():
    # One-space high approach to the small point, attach and extend (advanced): R16 P16 P17 O17 Q17 ...
    assert unknown_joseki_moves(game("R16", "P16", "P17", "O17", "Q17"), "4k") == [point_from_gtp("O16")]
    assert unknown_joseki_moves(game("R16", "P16", "P17", "O17", "Q17"), "1d") == []


def test_nothing_is_avoided_when_the_corner_left_the_joseki():
    assert unknown_joseki_moves(game("Q16", "R14", "C3"), "9k") == []  # Black played elsewhere
    assert unknown_joseki_moves(game("Q16", "R14", "R12"), "9k") == []  # not a joseki move


def test_small_boards_have_no_joseki():
    assert unknown_joseki_moves(game("Q16", "R14", "O17"), "9k", size=13) == []


def test_stronger_levels_know_the_joseki_move():
    assert known_joseki_moves(STAR_KNIGHT, "4k") == [point_from_gtp("R11")]
    assert known_joseki_moves(STAR_KNIGHT, "9k") == []
    assert known_joseki_rate("9k") == 0 < known_joseki_rate("3k") < known_joseki_rate("2d")
