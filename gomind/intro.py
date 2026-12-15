"""The "What is Go?" introduction: a short 9×9 game that plays itself, with a caption for each idea."""

from gomind.demos import Demo, demo_frames, plain

INTRO_SIZE = 9
INVADER = (1, 6)  # B3, the white stone that gets captured, so its liberties can be shown

GOAL = "The goal of Go: surround more of the board than your opponent. Capturing stones helps you do that."
FINAL_CAPTION = (
    "Count each side's stones plus the empty points it surrounds. Black has {black}. White has {white}, "
    "plus {komi} komi for playing second, which makes {white_total}. Black wins by {margin} points!"
)
INTRO_STEPS = (
    ("", "Go is played on a grid of lines. This is a small 9×9 board. Black plays first, then the players take turns."),
    ("B E5", "Each turn, a player places one stone where two lines cross. Stones never move after that."),
    ("W F5", None),
    ("B E7", "Black is building a wall on the left, and White on the right. Each wall fences in part of the board."),
    ("W F7", None),
    ("B E3", None),
    ("W F3", None),
    ("B E6", None),
    ("W F6", None),
    ("B E4", None),
    ("W B3; liberties B3", "White places a stone inside Black's area. Can it survive there?"),
    ("B B4", "The green dots are the stone's liberties: the empty points right next to it. "
             "Black takes them away one by one."),
    ("W F4", None),
    ("B C3", None),
    ("W F8", None),
    ("B A3", "Only one liberty is left. This is called atari: the stone can be captured on the next move."),
    ("W F2", None),
    ("B B2", "Black fills the last liberty. The white stone has no liberties, so it is captured and taken off the board."),
    ("W F9", "The players finish closing their walls, so no gaps are left."),
    ("B E8", None),
    ("W F1", None),
    ("B E2", None),
    ("W H3", None),
    ("B E9", None),
    ("W H7", None),
    ("B E1", None),
    ("pass; pass", "Neither player can gain anything more, so White passes and Black passes. The game is over."),
    ("territory", FINAL_CAPTION),
)
INTRO = Demo(steps=INTRO_STEPS, size=INTRO_SIZE)


def intro_frames(t=plain) -> list[dict]:
    """Every step of the demo game as a board picture with its caption, and the score at the end."""
    return demo_frames(INTRO, t)
