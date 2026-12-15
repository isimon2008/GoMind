"""Short animations that show a rule happening, played before the player tries it.

A demo is a list of steps. Each step has actions and a caption (None keeps the caption on screen).
Actions, separated by ";":
  "B K10" / "W K10"   play a stone (the real rules capture, and refuse illegal moves)
  "try B K10"         show a move the rules forbid, without playing it
  "liberties K10"     from now on, mark the liberties of the group at K10 with green dots
  "territory"         from now on, mark each side's territory with small squares
  "pass"              a player passes
Captions may use {black}, {white}, {black_stones}, {black_empty}, {white_stones}, {white_empty},
{komi}, {white_total}, and {margin}, filled in from the board at that step.
"""

from dataclasses import dataclass

from gomind.problems import point_from_name, zoom_view
from gomind.rules import BLACK, EMPTY, WHITE, Board, IllegalMove, territory

KOMI = 7.5

# The end of the "What is Go?" game, also used to show territory, passing, scoring, and komi.
FINISHED_9X9 = """
. . . . X O . . .
. . . . X O . . .
. . . . X O . O .
. . . . X O . . .
. . . . X O . . .
. X . . X O . . .
X . X . X O . O .
. X . . X O . . .
. . . . X O . . .
"""


@dataclass(frozen=True)
class Demo:
    steps: tuple[tuple[str, str | None], ...]
    diagram: str = ""
    size: int = 19
    whole_board: bool = False


def plain(text: str, **values) -> str:
    return text.format(**values) if values else text


def starting_board(demo: Demo) -> Board:
    board = Board(demo.size)
    for y, row in enumerate(demo.diagram.strip().splitlines()):
        for x, symbol in enumerate(row.split()):
            board.grid[y][x] = {"X": BLACK, "O": WHITE, ".": EMPTY}[symbol]
    return board


def ko_point_after(board: Board, move: tuple[int, int], captured: list) -> tuple[int, int] | None:
    """After a single-stone capture by a lone stone with one liberty, the opponent may not retake at once."""
    if len(captured) != 1:
        return None
    group, liberties = board.group_and_liberties(*move)
    return captured[0] if len(group) == 1 and liberties == {captured[0]} else None


def score_values(board: Board) -> dict:
    owned = territory(board)
    stones = [point for row in board.grid for point in row]
    values = {
        "black_stones": stones.count(BLACK), "white_stones": stones.count(WHITE),
        "black_empty": len(owned[BLACK]), "white_empty": len(owned[WHITE]), "komi": KOMI,
    }
    values["black"] = values["black_stones"] + values["black_empty"]
    values["white"] = values["white_stones"] + values["white_empty"]
    values["white_total"] = values["white"] + KOMI
    values["margin"] = values["black"] - values["white_total"]
    return values


def demo_frames(demo: Demo, t=plain) -> list[dict]:
    """Every step of a demo as a board picture with its caption."""
    board = starting_board(demo)
    frames, caption, watched, show_territory, ko_point = [], "", None, False, None
    for actions, new_caption in demo.steps:
        moves, tried, captured = [], None, []
        for action in filter(None, (part.strip() for part in actions.split(";"))):
            words = action.split()
            if words[0] in (BLACK, WHITE):
                move = point_from_name(words[1], demo.size)
                taken = board.play(*move, words[0], ko_point)
                ko_point = ko_point_after(board, move, taken)
                moves.append(move)
                captured += taken
            elif words[0] == "try":
                tried = {"point": list(point_from_name(words[2], demo.size)), "color": words[1]}
                try:
                    board.copy().play(*tried["point"], words[1], ko_point)
                except IllegalMove:
                    pass
                else:
                    raise ValueError(f"The demo move {action!r} should be illegal.")
            elif words[0] == "liberties":
                watched = point_from_name(words[1], demo.size)
            elif words[0] == "territory":
                show_territory = True
            elif words[0] == "pass":
                ko_point = None
            else:
                raise ValueError(f"Unknown demo action {action!r}.")
        if new_caption:
            caption = new_caption
        values = score_values(board)
        liberties = []
        if watched and board.get(*watched) != EMPTY:
            liberties = sorted(board.group_and_liberties(*watched)[1])
        frame = {
            "board": [row[:] for row in board.grid],
            "move": list(moves[0]) if len(moves) == 1 else None,  # setting up several stones marks none
            "captured": [list(point) for point in captured],
            "liberties": [list(point) for point in liberties],
            "tried": tried,
            "caption": t(caption, **values),
        }
        if show_territory:
            frame["territory"] = {color: [list(point) for point in sorted(points)]
                                  for color, points in territory(board).items()}
            frame["score"] = {"black": values["black"], "white": values["white"], "komi": KOMI}
        frames.append(frame)
    return frames


def demo_view(demo: Demo, frames: list[dict]) -> dict | None:
    """Zoom in on the part of the board the demo uses; None shows the whole board."""
    if demo.whole_board or demo.size != 19:
        return None
    points = set()
    for frame in frames:
        points |= {(x, y) for y, row in enumerate(frame["board"]) for x, point in enumerate(row) if point != EMPTY}
        points |= {tuple(point) for point in frame["liberties"] + frame["captured"]}
        if frame["tried"]:
            points.add(tuple(frame["tried"]["point"]))
    return zoom_view(points)


KO_SHAPE = "B K11; B J10; B K9; W L11; W K10; W M10; W L9"

# Lesson id → its demo.
DEMOS = {
    1: Demo(whole_board=True, steps=(
        ("", "This is a full Go board: 19 lines across and 19 lines down."),
        ("B K10", "Stones are placed on the intersections, where two lines cross, not inside the squares."),
        ("", "The small dots are star points. They are only landmarks to help you find your way around."),
    )),
    2: Demo(whole_board=True, steps=(
        ("", "A game starts with an empty board."),
        ("B Q16", "Black always plays first."),
        ("W D4", "Then White places one stone."),
        ("B Q4", "Then Black again."),
        ("W D16", "One stone each, taking turns, for the whole game."),
    )),
    3: Demo(steps=(
        ("B K10", "Black places a stone. It will stay right here."),
        ("W K11", "White plays next to it. The black stone cannot slide away."),
        ("W J10", None),
        ("W L10", None),
        ("W K9", "When White fills the last empty point around it, the black stone is captured. "
                 "That is the only way a stone ever leaves the board."),
    )),
    4: Demo(steps=(
        ("B K10; liberties K10", "This black stone has 4 liberties, shown as green dots: the empty points "
                                 "directly up, down, left, and right."),
        ("", "Diagonal points are not liberties. Only straight lines count."),
        ("W K11", "White plays on one liberty. Now Black has 3."),
        ("W L10", "2 liberties left."),
        ("W K9", "Only 1 left. One more white stone would capture it."),
    )),
    5: Demo(steps=(
        ("B E19; liberties E19", "On the edge, a stone has only 3 liberties. There is nothing beyond the edge."),
        ("B A19; liberties A19", "In the corner, a stone has only 2 liberties, so it is the easiest to capture."),
        ("B D16; liberties D16", "Away from the edge, a stone has all 4."),
    )),
    6: Demo(steps=(
        ("B K10; liberties K10", "One stone has 4 liberties."),
        ("B K9", "Add a stone right next to it. Now they are one group and share 6 liberties."),
        ("B L9", "Three connected stones share 7 liberties. Connected stones are stronger together."),
        ("B M10", "This new stone touches the group only diagonally, so it is not part of it. "
                  "The group still has 7 liberties."),
    )),
    7: Demo(steps=(
        ("W K10; liberties K10", "This white stone has 4 liberties."),
        ("B K11", "Black takes them away one by one."),
        ("B J10", None),
        ("B L10", "Now White has only 1 liberty left."),
        ("B K9", "Black fills the last liberty. The white stone has none left, so it is captured "
                 "and taken off the board."),
    )),
    8: Demo(steps=(
        ("W K10; W L10; liberties K10", "These two white stones are one group. They share 6 liberties."),
        ("B K11", "Black fills the group's liberties one by one."),
        ("B L11", None),
        ("B J10", None),
        ("B M10", None),
        ("B K9", "One liberty is left for the whole group."),
        ("B L9", "Black fills the last shared liberty, and both stones are captured together."),
    )),
    9: Demo(steps=(
        ("W K11; W J10; W L10; B K10; liberties K10",
         "This black stone has only 1 liberty left. That is called atari: White could capture it next move."),
        ("B K9", "Black escapes by extending. Together the two stones have 3 liberties, so they are safe for now."),
    )),
    10: Demo(steps=(
        ("W K11; W J10; W L10; W K9", "White has surrounded the empty point in the middle."),
        ("try B K10", "Black cannot play there. The stone would have no liberties and would capture nothing. "
                      "That is called suicide, and it is not allowed."),
    )),
    11: Demo(steps=(
        ("W K11; W J10; W L10; W K9; B K12; B J11; B L11; liberties K11",
         "The white stone at K11 is surrounded by black stones. Its only liberty is the point inside White's shape."),
        ("B K10", "Black plays inside. That stone would have no liberties, but it captures K11 first, "
                  "so the move is allowed."),
    )),
    12: Demo(steps=(
        (KO_SHAPE + "; liberties K10", "This white stone has only 1 liberty."),
        ("B L10; liberties L10", "Black captures it. But look: Black's new stone also has only 1 liberty."),
        ("try W K10", "If White could capture right back, the board would be the same as before, and the "
                      "players could repeat this forever. This shape is called ko."),
    )),
    13: Demo(steps=(
        (KO_SHAPE, "Here is a ko."),
        ("B L10", "Black captures."),
        ("try W K10", "White may not take back right away, because that would repeat the position."),
        ("W O13", "So White plays somewhere else first. This is called a ko threat."),
        ("B O12", "Black answers it."),
        ("W K10", "Now White is allowed to take back."),
        ("try B L10", "And now Black must wait and play somewhere else first. That is the ko rule."),
    )),
    14: Demo(diagram=FINISHED_9X9, size=9, steps=(
        ("", "This 9×9 game is finished. Each side has built a wall."),
        ("territory", "The small squares mark territory: empty points that only one color surrounds."),
        ("", "Black surrounds {black_empty} empty points, and White surrounds {white_empty}. "
             "Surrounding more of the board is how you win."),
    )),
    15: Demo(diagram="""
        . X . X O
        X X X X O
        O O O O O
        """, steps=(
        ("liberties A18", "This black group has two separate eyes: the empty points at A19 and C19."),
        ("try W A19", "White cannot play in an eye. The stone would have no liberties and capture nothing."),
        ("try W C19", "The other eye is the same. White can never fill both, so the black group can never "
                      "be captured. It is alive."),
    )),
    16: Demo(diagram="""
        O . O X
        O O O X
        X X . X
        """, steps=(
        ("liberties A19", "This white group has only one eye, at B19. Its liberties are the eye and one point outside."),
        ("B C17", "Black fills the outside liberty first."),
        ("B B19", "Now the eye is White's last liberty. Black plays there and captures the whole group. "
                  "One eye is not enough: the group was dead."),
    )),
    17: Demo(diagram=FINISHED_9X9, size=9, steps=(
        ("", "In this game the walls are closed. A new stone would gain nothing."),
        ("pass", "So instead of placing a stone, White passes."),
        ("pass", "Black passes too."),
        ("territory", "Two passes in a row: the game is over, and the players count their points."),
    )),
    18: Demo(diagram=FINISHED_9X9, size=9, steps=(
        ("", "The game is over. Now we count."),
        ("territory", "Black has {black_stones} stones and surrounds {black_empty} empty points: "
                      "{black_stones} + {black_empty} = {black}."),
        ("", "White has {white_stones} stones and surrounds {white_empty} empty points: "
             "{white_stones} + {white_empty} = {white}."),
    )),
    19: Demo(diagram=FINISHED_9X9, size=9, steps=(
        ("territory", "Without komi, Black has {black} and White has {white}."),
        ("", "Black played first, which is an advantage, so White gets {komi} extra points called komi: "
             "{white} + {komi} = {white_total}."),
        ("", "Black still wins, by {margin} points. The half point means there can never be a tie."),
    )),
}
