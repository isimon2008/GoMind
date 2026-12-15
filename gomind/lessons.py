"""The rules course for new players: one short step per rule, each with a task.

Boards are small diagrams placed at `origin` on the board (X black, O white,
. empty). Points are named in Go coordinates, like "D16".

Task types:
- "quiz": choose the right answer from `options`.
- "place_any": place a stone anywhere; White answers.
- "click_points": click every point in `targets` (for example, every liberty).
- "capture": capture the marked white stones.
- "escape": give the marked black stones at least three liberties.
- "live": give the marked black group two real eyes.
- "try_illegal": try the marked point and see why it is not allowed.
- "problem": solve a 死活题-style position (White answers), with live help.
"""

from dataclasses import dataclass

from gomind.problems import COLUMN_LETTERS
from gomind.rules import BLACK, EMPTY, WHITE, Board, IllegalMove, area_score
from gomind.solver import has_two_real_eyes
from gomind.techniques import TECHNIQUE_PROBLEMS


def point_from_name(name: str, size: int) -> tuple[int, int]:
    return COLUMN_LETTERS.index(name[0]), size - int(name[1:])


def point_name(point: tuple[int, int], size: int) -> str:
    return f"{COLUMN_LETTERS[point[0]]}{size - point[1]}"


@dataclass(frozen=True)
class Lesson:
    lesson_id: int
    rule: int
    title: str
    text: str
    task: str
    prompt: str
    success: str
    hint: str = ""
    diagram: str = ""
    origin: tuple[int, int] = (0, 0)
    size: int = 19
    marks: tuple[str, ...] = ()
    targets: tuple[str, ...] = ()
    options: tuple[str, ...] = ()
    answer: int = -1
    ko_point: str | None = None
    course: str = "rules"
    section: str = ""
    problem: str | int | None = None  # a technique key or a 死活题 id, for "problem" steps
    click_message: str = "Yes, that's a liberty."
    why: str = ""  # one line on how the rule helps you win

    def starting_board(self) -> Board:
        board = Board(self.size)
        x0, y0 = self.origin
        for y, row in enumerate(self.diagram.strip().splitlines()):
            for x, symbol in enumerate(row.split()):
                board.grid[y0 + y][x0 + x] = {"X": BLACK, "O": WHITE, ".": EMPTY}[symbol]
        return board

    def points(self, names: tuple[str, ...]) -> set[tuple[int, int]]:
        return {point_from_name(name, self.size) for name in names}


# The 15 basic rules (Chinese rules, 19×19 board), in lesson order, shown together on the "All rules" page.
RULES = [
    ("Board", "A standard Go board has 19 horizontal lines and 19 vertical lines, creating 361 "
     "intersections. Stones are placed on intersections, not inside squares."),
    ("Stones", "There are black and white stones. Black plays first, and players take turns placing "
     "one stone at a time."),
    ("Stones cannot move", "Once placed, a stone cannot be moved. It can only be removed when captured."),
    ("Liberties", "A liberty is an empty intersection directly adjacent to a stone horizontally or "
     "vertically. Diagonal intersections do not count."),
    ("Connected groups", "Stones of the same color connected horizontally or vertically form a group. "
     "All stones in a connected group share their liberties."),
    ("Capturing stones", "When a stone or group has no remaining liberties, it is captured and removed "
     "from the board."),
    ("Atari", "A stone or group with only one liberty is in atari. The opponent may capture it on the "
     "next move unless it escapes or connects to other stones."),
    ("Territory", "Players surround empty intersections to claim territory. However, under Chinese "
     "rules, territory is not counted separately from living stones when calculating the final score."),
    ("Passing", "A player may pass instead of placing a stone. The game usually ends when both players "
     "pass consecutively."),
    ("Chinese scoring", "Each player's score is the total number of intersections occupied by their "
     "living stones plus the number of empty intersections surrounded by their stones. The player "
     "with the higher score wins."),
    ("Komi", "White receives bonus points, usually 7.5 points under modern Chinese rules, to "
     "compensate for Black playing first. The half-point prevents a tie."),
    ("Suicide rule", "You cannot place a stone where your own group would have no liberties, unless "
     "the move captures opposing stones and creates liberties."),
    ("Ko rule", "You cannot immediately make a move that recreates the exact board position from "
     "before the opponent's last move."),
    ("Living groups", "A group is considered alive if it cannot be captured through reasonable play. "
     "A group with two genuine eyes is generally alive because the opponent cannot capture it by "
     "filling both eyes without violating the suicide rule. An eye is an empty intersection surrounded "
     "by stones of the same color, with the surrounding group connected."),
    ("Dead groups", "A group is dead if it cannot avoid capture through reasonable play. Dead stones "
     "are removed during scoring after both players agree on their status."),
]

# A finished 9×9 game used for the territory, scoring, and komi steps.
FINISHED_GAME = """
. . . . X O . . .
. . . . X O . . .
. . . . X O . . .
. . . . X O . . .
. . . . X O . . .
. . . X O . . . .
. . . X O . . . .
. . . X O . . . .
. . . X O . . . .
"""


def finished_game_numbers() -> dict:
    board = Lesson(0, 0, "", "", "read", "", "", diagram=FINISHED_GAME, size=9).starting_board()
    score = area_score(board)
    stones = sum(row.count(BLACK) for row in board.grid)
    return {"black": score[BLACK], "white": score[WHITE], "black_stones": stones, "black_empty": score[BLACK] - stones}


GAME = finished_game_numbers()
KOMI = 7.5
WHITE_MARGIN = GAME["white"] + KOMI - GAME["black"]

# How to win (territory, passing, scoring, komi) comes right after capturing, so the later rules have a reason.
LESSONS_LIST = [
    Lesson(
        1, 1, "The board",
        "Go is played on a board of lines. A full board has 19 lines across and 19 lines down. You "
        "put stones where the lines cross, not inside the squares.",
        "quiz", "How many intersections does a 19×19 board have?",
        "Right: 19 × 19 = 361 intersections.",
        hint="Multiply the number of lines across by the number of lines down.",
        options=("324", "361", "400"), answer=1,
        why="Every point you surround on this board counts at the end, so this is the space you are "
        "playing for.",
    ),
    Lesson(
        2, 2, "Stones and turns",
        "One player has the black stones, and the other has the white stones. Black goes first. "
        "Then you take turns, one stone each time.",
        "place_any", "You are Black, so you go first. Click any intersection to place your stone.",
        "White answered with a stone of its own. That's how a game goes: one stone each, taking turns.",
        why="Each turn is only one stone, so making every stone do something useful is how you get "
        "ahead.",
    ),
    Lesson(
        3, 3, "Stones don't move",
        "Once you put a stone down, it stays there. It never slides or jumps. The only way it "
        "leaves the board is by being captured.",
        "quiz", "You placed a stone in a bad spot. What can you do?",
        "Right: stones never move. Choose each move carefully!",
        hint="Read the rule above again.",
        options=("Move it to a better point", "Nothing: it stays until it is captured", "Take it back next turn"),
        answer=1,
        why="You can't fix a bad move later, so think before you place a stone.",
    ),
    Lesson(
        4, 4, "Liberties",
        "The empty points right next to a stone, up, down, left, and right, are its liberties. "
        "Think of them as its breathing room. Diagonal points do not count.",
        "click_points", "Click every liberty of the black stone.",
        "Right: a stone in the open has four liberties.",
        hint="Diagonal points are not liberties. Only up, down, left, and right count.",
        diagram="X", origin=(9, 9), targets=("J10", "L10", "K11", "K9"),
        why="A stone with no liberties is captured. Counting liberties tells you which stones are in "
        "danger.",
    ),
    Lesson(
        5, 4, "Liberties on the edge",
        "The edge of the board cuts off breathing room. A stone on the side has only 3 liberties. A"
        " stone in the corner has only 2.",
        "click_points", "Click every liberty of the black stone in the corner.",
        "Right: in the corner a stone has only two liberties, so it is easier to capture.",
        hint="There is nothing beyond the edge of the board.",
        diagram="X", targets=("B19", "A18"),
        why="Stones near the edge are easier to capture, so be careful there, and push your opponent's "
        "stones toward it.",
    ),
    Lesson(
        6, 5, "Connected groups",
        "Stones of the same color that touch along a line, not diagonally, are connected. They "
        "become one group and share all their liberties.",
        "click_points", "These three black stones are one group. Click all of the group's liberties.",
        "Right: the group shares all seven liberties. Connected stones are stronger together.",
        hint="Check the empty points next to every stone in the group.",
        diagram="""
            . . . . . .
            . . . . . .
            . . . . . .
            . . . X X .
            . . . . X .
        """,
        targets=("D17", "E17", "C16", "F16", "D15", "F15", "E14"),
        why="Connected stones are harder to capture, so keeping your stones together makes them strong.",
    ),
    Lesson(
        7, 6, "Capturing a stone",
        "When you fill a stone's last liberty, it is captured. You take it off the board.",
        "capture", "The white stone has one liberty left. You are Black: capture it!",
        "Correct! The white stone had no liberties left, so it was captured.",
        hint="Look for the one empty point that touches the white stone.",
        diagram="""
            . . . . .
            . . . X .
            . . X O X
        """,
        origin=(0, 1), marks=("D16",),
        why="Capturing stones breaks your opponent's walls and opens up space for you.",
    ),
    Lesson(
        8, 6, "Capturing a group",
        "A group is captured all at once. When its last shared liberty is filled, every stone in it"
        " comes off the board.",
        "capture", "Capture both white stones.",
        "Correct! Both stones shared one last liberty, so they were captured together.",
        hint="Find the one empty point touching either white stone.",
        diagram="""
            . . . . . .
            . . . X X .
            . . X O O X
            . . . . X .
        """,
        origin=(0, 1), marks=("D16", "E16"),
        why="One move can capture many stones, so watch the liberties of whole groups, not just single "
        "stones.",
    ),
    Lesson(
        9, 7, "Atari",
        "When a stone or group has only one liberty left, it is in atari. Your opponent can capture"
        " it on the next move. To save it, give it more liberties by extending or connecting.",
        "escape", "Your black stone is in atari. Save it by giving it more liberties.",
        "Saved! Your stones now have three liberties, so White cannot capture them next move.",
        hint="Extend from the stone toward its one empty neighbor.",
        diagram="""
            . . . . .
            . . . O .
            . . O X O
            . . . . .
        """,
        origin=(0, 1), marks=("D16",),
        why="Spotting atari early, yours or your opponent's, is the quickest way to win stones or save "
        "them.",
    ),
    Lesson(
        14, 8, "Territory",
        "Empty points that only your stones surround are your territory. At the end of the game, "
        "your territory and your stones on the board are counted together.",
        "quiz", "This 9×9 game is finished. How many empty points has Black surrounded?",
        f"Right: Black surrounds {GAME['black_empty']} empty points.",
        hint="Count the empty points on Black's side, row by row.",
        diagram=FINISHED_GAME, size=9,
        options=(str(GAME["black_empty"] - 4), str(GAME["black_empty"]), str(GAME["black_empty"] + 5)), answer=1,
        why="This is how you win Go: whoever surrounds more of the board wins.",
    ),
    Lesson(
        17, 9, "Passing",
        "If there is nothing useful left to play, you can pass instead of placing a stone. When "
        "both players pass, one after the other, the game ends.",
        "quiz", "When does a game of Go usually end?",
        "Right: when both players pass in a row, nothing useful is left to play.",
        hint="Read the rule above again.",
        options=("When the board is full", "When both players pass in a row", "After 100 moves"), answer=1,
        why="Passing when the borders are closed ends the game, so the points can be counted.",
    ),
    Lesson(
        18, 10, "Chinese scoring",
        "To score, count your stones on the board plus the empty points you surround. The player "
        "with more points wins.",
        "quiz",
        f"In this finished game Black has {GAME['black_stones']} stones and surrounds "
        f"{GAME['black_empty']} empty points. What is Black's score?",
        f"Right: {GAME['black_stones']} + {GAME['black_empty']} = {GAME['black']}.",
        hint="Add Black's stones and Black's empty points.",
        diagram=FINISHED_GAME, size=9,
        options=(str(GAME["black_empty"]), str(GAME["black"]), str(GAME["black"] + 9)), answer=1,
        why="Every stone and every surrounded point counts, so build territory and keep your stones "
        "alive.",
    ),
    Lesson(
        19, 11, "Komi",
        f"Black goes first, which is an advantage. To make it fair, White gets {KOMI} extra points, "
        "called komi. The half point means there is never a tie.",
        "quiz",
        f"Black scores {GAME['black']} and White scores {GAME['white']}. With {KOMI} komi, who wins?",
        f"Right: White has {GAME['white']} + {KOMI} = {GAME['white'] + KOMI}, so White wins by {WHITE_MARGIN}.",
        hint="Add the komi to White's score, then compare.",
        diagram=FINISHED_GAME, size=9,
        options=(f"Black by {GAME['black'] - GAME['white']}", f"White by {WHITE_MARGIN}", "It's a tie"), answer=1,
        why="When you count a game, always add komi to White's score before deciding who won.",
    ),
    Lesson(
        10, 12, "No suicide",
        "You can't place a stone where it would have no liberties right away. That is called "
        "suicide, and it isn't allowed.",
        "try_illegal", "Try to play Black at the marked point and see what happens.",
        "Not allowed: a stone there would have no liberties and would capture nothing. That's suicide.",
        hint="Click the marked point inside the white stones.",
        diagram="""
            . . . . .
            . . O . .
            . O . O .
            . . O . .
        """,
        marks=("C17",), targets=("C17",),
        why="Points that your opponent has completely surrounded are off limits to you. This is what "
        "makes eyes work later.",
    ),
    Lesson(
        11, 12, "The exception: capturing",
        "There is one exception. If your stone captures something, it is allowed, even inside your "
        "opponent's shape. The captured stones leave empty points, and those become your liberties.",
        "capture", "The white stone on the top edge is in atari. Capture it by playing inside White's shape.",
        "Correct! Your stone had no liberties when you placed it, but it captured, so it is allowed.",
        hint="The white stone's last liberty is the point surrounded by white stones.",
        diagram="""
            . X O X .
            . O . O .
            . . O . .
        """,
        marks=("C19",),
        why="Before giving up on a point, check whether playing there would capture something.",
    ),
    Lesson(
        12, 13, "Ko: capturing back and forth",
        "Sometimes the two players could capture one stone back and forth, again and again. This "
        "shape is called ko.",
        "capture", "Capture the white stone in the middle.",
        "Correct! But now White could capture your new stone right back, and the board would repeat. "
        "The next step shows the rule that stops this.",
        hint="The white stone in the middle has one liberty.",
        diagram="""
            . X O .
            X O . O
            . X O .
        """,
        marks=("B18",),
        why="Ko comes up in real games. The next lesson shows the rule that settles it.",
    ),
    Lesson(
        13, 13, "The ko rule",
        "In a ko, you can't take back right away. First you must play somewhere else. This is "
        "called a ko threat. After your opponent answers it, you may take back.",
        "try_illegal", "White just captured your stone at C18 by playing B18. Try to take back at C18.",
        "Not allowed yet: taking back now would repeat the position. Play elsewhere first, then you may take back.",
        hint="Click C18, where your stone was just captured.",
        diagram="""
            . X O .
            X O . O
            . X O .
        """,
        targets=("C18",), ko_point="C18",
        why="A good ko threat forces your opponent to answer, and that wins you the chance to take "
        "back.",
    ),
    Lesson(
        15, 14, "Living groups",
        "A group with two separate eyes can never be captured. An eye is an empty point surrounded "
        "by your group. Your opponent can't fill both eyes, because each move would be suicide.",
        "live", "Black has three empty points inside. Play one move that makes two separate eyes.",
        "Alive! Your group has two eyes, and White can never fill both.",
        hint="Play in the middle of the three empty points to split them.",
        diagram="""
            X . . . X O
            X X X X X O
            O O O O O O
        """,
        marks=("A19",),
        why="Living groups keep their territory. Making two eyes is how you keep your stones safe.",
    ),
    Lesson(
        16, 15, "Dead groups",
        "A group that can't make two eyes will be captured sooner or later. It is called dead. At "
        "the end of the game, dead stones are taken off the board without playing it out.",
        "quiz", "The white group in the corner has only one eye and is surrounded. Is it alive or dead?",
        "Right: with one eye, Black can fill the outside liberties and then the eye. It is dead.",
        hint="How many eyes does a group need to live?",
        diagram="""
            . O X . .
            O O X . .
            X X X . .
        """,
        options=("Alive", "Dead"), answer=1,
        why="Don't waste moves on a group that is already dead, and don't let your own groups die.",
    ),
]

# ---------- Techniques course: the knowledge each kind of 死活题 needs ----------

EYES = "Eyes: making and destroying them"
LADDER = "Ladder"
NET = "Net"
SNAPBACK = "Snapback"
RACE = "Capturing race"
SECTIONS = [EYES, LADDER, NET, SNAPBACK, RACE]
LADDER_DIAGRAM = """
    . . . . .
    . . . . .
    . . O X .
    . X X . .
"""

TECHNIQUE_LESSONS = [
    Lesson(
        101, 1, "What is an eye?",
        "An eye is an empty point completely surrounded by one group's stones. The opponent can never play there, "
        "because a stone there would have no liberties.",
        "click_points", "This black group has two eyes. Click both of them.",
        "Right! These two empty points are the group's eyes.",
        hint="Look for the empty points inside the black group.",
        diagram="""
            X . X . X O
            X X X X X O
            O O O O O O
        """,
        targets=("B19", "D19"), course="techniques", section=EYES, click_message="Yes, that's an eye.",
    ),
    Lesson(
        102, 1, "One eye is not enough",
        "A group with only one eye can be captured. First fill all its outside liberties. Then the eye is its last "
        "liberty, and you may play there because your stone captures the whole group.",
        "capture", "The white group's outside liberties are already filled. Capture it by playing in its eye.",
        "Captured! With only one eye, the group had no way to survive.",
        hint="The eye is the white group's last liberty.",
        diagram="""
            . O X
            O O X
            X X X
        """,
        marks=("B19", "A18", "B18"), course="techniques", section=EYES,
    ),
    Lesson(
        103, 1, "Two eyes live",
        "A group with two separate eyes can never be captured: you would have to fill both eyes, but each one is a "
        "point where your stone has no liberties and captures nothing.",
        "try_illegal", "Try to play in one of the white group's eyes.",
        "Not allowed: that would be suicide. A group with two real eyes is alive forever.",
        hint="Click the marked eye.",
        diagram="""
            O . O . O X
            O O O O O X
            X X X X X X
        """,
        marks=("B19",), targets=("B19",), course="techniques", section=EYES,
    ),
    Lesson(
        104, 1, "Making two eyes",
        "To live, a group must split its eye space into two separate eyes. In a row of three empty points (straight "
        "three), the middle point is the vital point: playing there splits the space into two eyes. The shading shows "
        "the eye space, and the line under the board tells you whether the group is alive.",
        "problem", "Black to live: make two eyes.",
        "Alive! The middle point split the space into two separate eyes.",
        course="techniques", section=EYES, problem="straight_three_live",
    ),
    Lesson(
        105, 1, "Destroying eyes",
        "To kill, take the vital point yourself. If White cannot split its space into two eyes, White is dead. The same "
        "point is vital for both sides: whoever plays there first decides life or death.",
        "problem", "Black to kill: take the vital point of White's straight three.",
        "Killed! White's space can now make only one eye.",
        course="techniques", section=EYES, problem="straight_three_kill",
    ),
    Lesson(
        106, 1, "False eyes",
        "An eye only counts if the stones around it are connected. Here one white stone touches the rest only through "
        "the eye itself, so that eye is false: Black can capture the stone and the eye disappears.",
        "click_points", "This white group has a real eye and a false eye. Click the false eye.",
        "Right! That eye depends on a white stone that is not connected to the group.",
        hint="Find the eye next to a white stone that is cut off by black stones.",
        diagram="""
            . O . O X
            O O O X X
            X X X X .
        """,
        targets=("C19",), course="techniques", section=EYES, click_message="Yes, that's the false eye.",
    ),
    Lesson(
        107, 1, "Breaking a false eye",
        "Play in the false eye to capture the stone that is not connected. Then White has only one real eye left.",
        "capture", "Capture the marked white stone by playing in the false eye.",
        "Captured! Now White has only one real eye, so the whole group is dead.",
        hint="The marked stone's only liberty is the false eye.",
        diagram="""
            . O . O X
            O O O X X
            X X X X .
        """,
        marks=("D19",), course="techniques", section=EYES,
    ),
    Lesson(
        108, 1, "Bent three",
        "When three empty points make a corner shape (bent three), the vital point is the corner of the bend.",
        "problem", "Black to kill: find the vital point of White's bent three.",
        "Killed! The bend was the vital point.",
        course="techniques", section=EYES, problem="bent_three_kill",
    ),
    Lesson(
        109, 1, "Square four is dead",
        "Some shapes cannot make two eyes even if the owner plays first. In a square of four points, every point "
        "touches only two others, so any move leaves one eye.",
        "quiz", "White's eye space is a square of four points. Is the white group alive or dead?",
        "Right: square four is dead, even if White plays first.",
        hint="Try to imagine White's move: can any point split the square into two eyes?",
        diagram="""
            . . O X
            . . O X
            O O O X
            X X X X
        """,
        options=("Alive", "Dead"), answer=1, course="techniques", section=EYES,
    ),
    Lesson(
        110, 1, "Straight four is alive",
        "A row of four points has two vital points. If Black takes one, White takes the other and still makes two "
        "eyes, so straight four is alive without another move.",
        "quiz", "White's eye space is a straight row of four points. Is the white group alive or dead?",
        "Right: straight four is alive. Black cannot take both vital points.",
        hint="Count how many points could split the row into two eyes.",
        diagram="""
            O . . . . O X
            O O O O O O X
            X X X X X X X
        """,
        options=("Alive", "Dead"), answer=0, course="techniques", section=EYES,
    ),
    Lesson(
        111, 1, "Pyramid four",
        "In a T shape of four points (pyramid four), the vital point is the center, which touches the other three.",
        "problem", "Black to kill White's pyramid four.",
        "Killed! The center of the pyramid was the vital point.",
        course="techniques", section=EYES, problem="pyramid_four_kill",
    ),
    Lesson(
        112, 1, "Bulky five",
        "Bulky five is a square of four with one extra point. Its vital point is where the square meets the extra "
        "point. After you take it, White may fight back; keep answering until White cannot make two eyes.",
        "problem", "Black to kill White's bulky five.",
        "Killed! You found the vital point and answered White's try.",
        course="techniques", section=EYES, problem="bulky_five_kill",
    ),
    Lesson(
        113, 2, "The ladder",
        "A ladder captures a stone with two liberties. Put it in atari from the side that pushes it toward your own "
        "stones or the edge, so each escape gives it only two liberties again. It zigzags until it runs out of room.",
        "problem", "Black to capture the marked stone with a ladder. Keep giving atari.",
        "Captured! The ladder chased the stone into the corner.",
        course="techniques", section=LADDER, problem="ladder",
    ),
    Lesson(
        114, 2, "Ladder breakers",
        "Before starting a ladder, look along its path. If the opponent has a stone on that path (a ladder breaker), "
        "the escaping stones connect to it and gain liberties, and the ladder fails.",
        "quiz", "There is now a white stone at A17, on the ladder's path. Does the ladder still work?",
        "Right: the white stone breaks the ladder. Look for another way, like a net.",
        hint="Follow the ladder's zigzag toward the corner: does it reach the white stone?",
        diagram="""
            . . . . .
            . . . . .
            O . O X .
            . X X . .
        """,
        options=("Yes", "No"), answer=1, course="techniques", section=LADDER,
    ),
    Lesson(
        115, 3, "The net",
        "When a ladder fails, try a net: a loose move one step away that covers both escape routes. Whichever way the "
        "stone runs, you can answer and it stays trapped.",
        "problem", "The ladder does not work here because of a white stone. Capture the marked stones with a net.",
        "Captured! The net covered every escape route.",
        course="techniques", section=NET, problem=94860130,
    ),
    Lesson(
        116, 4, "Snapback",
        "Sometimes you should put a stone where it can be captured. If capturing it leaves the opponent's group with "
        "only one liberty (the point where your stone was), you play there again and capture more stones.",
        "problem", "Throw in a stone that White must capture, then take back more.",
        "Snapback! Your sacrificed stone came back and captured the group.",
        course="techniques", section=SNAPBACK, problem=198307902,
    ),
    Lesson(
        117, 5, "Capturing race",
        "When two groups touch and neither has eyes, the one with fewer liberties dies. Count the liberties of both "
        "groups. Fill the opponent's outside liberties first, and keep your own; never fill a liberty you share.",
        "problem", "Black to win the capturing race. Count the liberties first.",
        "You won the race by filling White's outside liberties first.",
        course="techniques", section=RACE, problem=247722436,
    ),
]

LESSONS_LIST_ALL = LESSONS_LIST + TECHNIQUE_LESSONS
LESSONS = {lesson.lesson_id: lesson for lesson in LESSONS_LIST_ALL}
COURSES = {"rules": LESSONS_LIST, "techniques": TECHNIQUE_LESSONS}


def lesson_problem_id(lesson: Lesson) -> int | None:
    if isinstance(lesson.problem, str):
        return TECHNIQUE_PROBLEMS[lesson.problem].problem_id
    return lesson.problem


def english(text: str, **values) -> str:
    return text.format(**values) if values else text


def check_lesson_move(lesson: Lesson, x: int, y: int, translate=english) -> dict:
    """Check a click on the board for this lesson's task. `translate` turns English text into the player's language."""
    t = translate
    board = lesson.starting_board()
    point = (x, y)

    if lesson.task == "click_points":
        if point in lesson.points(lesson.targets):
            return {"correct": True, "message": t(lesson.click_message), "board": board.grid}
        return {"correct": False, "message": t(lesson.hint), "board": board.grid}

    if lesson.task == "try_illegal":
        if point not in lesson.points(lesson.targets):
            return {"correct": False, "message": t(lesson.hint), "board": board.grid}
        ko_point = point_from_name(lesson.ko_point, lesson.size) if lesson.ko_point else None
        try:
            board.play(x, y, BLACK, ko_point)
        except IllegalMove:
            return {"correct": True, "message": t(lesson.success), "board": lesson.starting_board().grid}
        return {"correct": False, "message": t(lesson.hint), "board": board.grid}

    try:
        board.play(x, y, BLACK)
    except IllegalMove as error:
        return {"correct": False, "message": t(str(error)), "board": lesson.starting_board().grid}

    if lesson.task == "place_any":
        reply = next(p for p in [(15, 3), (3, 15), (15, 15), (3, 3)] if board.get(*p) == EMPTY)
        board.play(*reply, WHITE)
        return {"correct": True, "message": t(lesson.success), "board": board.grid, "reply": list(reply)}

    marked = lesson.points(lesson.marks)
    if lesson.task == "capture":
        correct = all(board.get(*p) == EMPTY for p in marked)
    elif lesson.task == "escape":
        correct = len(board.group_and_liberties(*next(iter(marked)))[1]) >= 3
    elif lesson.task == "live":
        correct = has_two_real_eyes(board, next(iter(marked)))
    else:
        correct = False
    if correct:
        return {"correct": True, "message": t(lesson.success), "board": board.grid}
    return {"correct": False, "message": t("Try again. {hint}", hint=t(lesson.hint)), "board": board.grid}


def check_lesson_answer(lesson: Lesson, choice: int, translate=english) -> dict:
    if choice == lesson.answer:
        return {"correct": True, "message": translate(lesson.success)}
    return {"correct": False, "message": translate("Not quite. {hint}", hint=translate(lesson.hint))}
