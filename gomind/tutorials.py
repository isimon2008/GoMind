"""One-minute tutorials for beginners: watch a short animation, then make the key move yourself.

1. "Liberties and capturing": watch a white stone lose its liberties, then capture it.
2. "Atari: save your stone": watch your stone fall into atari, then run away on its last liberty.
3. "No suicide": see a move that is not allowed, then find the similar move that is allowed because it captures.
"""

from collections.abc import Callable
from dataclasses import dataclass

from gomind.demos import Demo, demo_frames, plain
from gomind.rules import BLACK, Board, IllegalMove

TUTORIAL_SIZE = 9


@dataclass(frozen=True)
class Tutorial:
    title: str
    steps: tuple[tuple[str, str], ...]
    answer: tuple[int, int]  # the point the green dot shows after a wrong click
    solved: Callable[[Board, list], bool]  # the board after Black's move, and the stones it captured
    success: str
    not_there: str
    point_taken: str
    show_liberties_after: tuple[int, int] | None = None  # green dots on this group once it's solved
    illegal: str = ""  # said when the beginner clicks an empty point the rules forbid


CAPTURE = Tutorial(
    title="Liberties and capturing",
    steps=(
        ("W E5; liberties E5", "This white stone has 4 liberties, shown by the green dots. Liberties are the empty "
                               "points directly next to a stone. Diagonal points don't count."),
        ("B E6", "Black plays next to it. That point is no longer empty, so White has 3 liberties."),
        ("B F5", "Another black stone, and only 2 liberties are left."),
        ("B E4", "Only 1 liberty is left. One more black stone will capture White."),
        ("", "Your turn! You are Black. Click the last empty point next to the white stone."),
    ),
    answer=(3, 4),  # D5
    solved=lambda board, captured: bool(captured),
    success="Captured! The white stone had no liberties left, so it came off the board. Capturing opens up the "
            "board for you, and at the end of the game, whoever has surrounded more of the board wins.",
    not_there="Try again. A liberty is directly next to the stone: up, down, left, or right. "
              "The green dot shows the one that is left.",
    point_taken="This point already has a stone on it. Stones go on empty points. "
                "The green dot shows the white stone's last liberty.",
)

YOUR_STONE = (4, 4)  # E5

ATARI = Tutorial(
    title="Atari: save your stone",
    steps=(
        ("B E5; liberties E5", "This is your black stone. It has 4 liberties, shown by the green dots."),
        ("W E6", "White plays next to it, so your stone has 3 liberties."),
        ("W F5", "White plays again, and only 2 liberties are left."),
        ("W D5", "Only 1 liberty is left. A stone with one liberty is in atari: if White plays there next, "
                 "your stone is captured."),
        ("", "Your turn! Save your stone: click the point that gives it more liberties."),
    ),
    answer=(4, 5),  # E4
    solved=lambda board, captured: len(board.group_and_liberties(*YOUR_STONE)[1]) >= 2,
    success="Saved! Your two stones now have 3 liberties, so White can't capture them with the next move. "
            "When your stone is in atari, add a stone on its last liberty to run away.",
    not_there="Try again. If you play there, White plays on your stone's last liberty and captures it. "
              "The green dot shows that liberty: play there yourself.",
    point_taken="This point already has a stone on it. Stones go on empty points. "
                "The green dot shows your stone's last liberty.",
    show_liberties_after=YOUR_STONE,
)

SUICIDE_POINT = (2, 3)  # C6: surrounded by White stones that have other liberties
CAPTURING_POINT = (8, 8)  # J1: White's three corner stones have no other liberty

SUICIDE = Tutorial(
    title="No suicide",
    steps=(
        ("W C7; W B6; W D6; W C5", "White's stones surround this empty point. A black stone there would have "
                                   "no liberties at all."),
        ("try B C6", "That is called suicide, and it is not allowed: you can't play where your stone would have "
                     "no liberties."),
        ("W H1; W H2; W J2; B G1; B G2; B H3; B J3; liberties J2",
         "In the corner it looks the same, but White's three stones have only 1 liberty left: the corner point."),
        ("", "Your turn! One of the two empty points inside White's stones is allowed. Click it."),
    ),
    answer=CAPTURING_POINT,
    solved=lambda board, captured: bool(captured),
    success="Captured! Your stone had no liberties of its own, but it took White's last liberty, so White's stones "
            "came off first and yours now has room. A move that captures is never suicide.",
    not_there="Try again. Look at the two empty points that White's stones surround. "
              "The green dot shows the one you can play.",
    point_taken="This point already has a stone on it. Stones go on empty points. "
                "The green dot shows the point you can play.",
    illegal="Not allowed: that's suicide. Your stone would have no liberties, and it captures nothing because "
            "White's stones there still have other liberties. The green dot shows the point you can play.",
)

TUTORIALS = {"capture": CAPTURE, "atari": ATARI, "suicide": SUICIDE}
TEXTS = tuple(text for tutorial in TUTORIALS.values() for text in (
    tutorial.title, tutorial.success, tutorial.not_there, tutorial.point_taken, tutorial.illegal,
    *(caption for _, caption in tutorial.steps)))


def tutorial_frames(tutorial: Tutorial, t=plain) -> list[dict]:
    """The animation, ending on the board where the beginner makes the move."""
    return demo_frames(Demo(steps=tutorial.steps, size=TUTORIAL_SIZE), t)


def check_tutorial_move(tutorial: Tutorial, x: int, y: int, t=plain) -> dict:
    """Play the beginner's stone with the real rules and say whether it did the job."""
    board = Board(TUTORIAL_SIZE)
    board.grid = tutorial_frames(tutorial)[-1]["board"]
    hint = {"correct": False, "liberties": [list(tutorial.answer)]}
    try:
        captured = board.play(x, y, BLACK)
    except IllegalMove:
        empty = tutorial_frames(tutorial)[-1]["board"][y][x] == "."
        return {**hint, "message": t(tutorial.illegal if empty and tutorial.illegal else tutorial.point_taken)}
    if not tutorial.solved(board, captured):
        return {**hint, "message": t(tutorial.not_there)}
    liberties = []
    if tutorial.show_liberties_after:
        liberties = sorted(board.group_and_liberties(*tutorial.show_liberties_after)[1])
    return {
        "correct": True,
        "message": t(tutorial.success),
        "board": board.grid,
        "captured": [list(point) for point in captured],
        "liberties": [list(point) for point in liberties],
    }
