"""Why a wrong 死活题 move fails, in two short sentences a beginner can follow.

The first says what Black's move did wrong and where White answered; the second
says what that answer means for Black. The solution tree already says White's
answer wins for White, so the outcome for each goal is always true; the board
after the answer adds the detail.
"""

from gomind.rules import BLACK, EMPTY, WHITE, Board
from gomind.solver import has_two_real_eyes

LOST = 0.4  # KataGo ownership past this, for the other side, counts as lost

MOVE_NO_PRESSURE = "{point} doesn't touch White's stones"
MOVE_OWN_LIBERTY = "{point} only fills your own liberty"
MOVE_CAPTURED = "{point} captures, but it isn't the key move"
MOVE_ATARI = "{point} puts White in atari, but White has an answer"
MOVE_TOOK_LIBERTY = "{point} takes a liberty, but White still has {count}"
WHITE_ANSWERS = "{move}, so White answers at {point} (red dot)."
KATAGO_ANSWERS = "{move}, so White (KataGo) answers at {point} (red dot)."
NO_ANSWER = "This isn't the solution, and the book doesn't show White's answer."
NOT_YET = "This doesn't solve it yet: look for the move that works right now."

YOUR_STONES_LOST = "Now your stones at {point} can't be saved."
YOUR_STONES_ATARI = "Now your stones at {point} are in atari."
YOUR_STONES_SHORT = "Now your stones at {point} have only {count} liberties."
STONES_CAPTURED = "White captures {count} of your stones."
TARGET_CONNECTED = "The marked stones connect to other White stones and escape."
TARGET_FREE = "The marked stones now have {count} liberties and escape."
TARGET_ESCAPES = "The marked stones escape."
ESCAPE_CAPTURED = "Your marked stones are captured."
ESCAPE_ATARI = "Your marked stones are still in atari."
ESCAPE_CHASED = "Your marked stones have only {count} liberties and can't get away."
RACE_BEHIND = "White has {white} liberties and you have {black}, so White wins the race."
RACE_LOST = "White wins the capturing race."
WHITE_TWO_EYES = "White now has two eyes and lives."
WHITE_LIVES = "White can now make two eyes and lives."
VITAL_TAKEN = "White took your vital point, so you can make only one eye."
NO_TWO_EYES = "Your group can no longer make two eyes."
WHITE_FREE = "White's stones now have {count} liberties and are safe."
WHITE_SAFE = "White's stones are now safe."
WHITE_AHEAD = "White comes out ahead."

TEXTS = (
    MOVE_NO_PRESSURE, MOVE_OWN_LIBERTY, MOVE_CAPTURED, MOVE_ATARI, MOVE_TOOK_LIBERTY, WHITE_ANSWERS,
    KATAGO_ANSWERS, NO_ANSWER, NOT_YET, YOUR_STONES_LOST, YOUR_STONES_ATARI, YOUR_STONES_SHORT, STONES_CAPTURED,
    TARGET_CONNECTED, TARGET_FREE, TARGET_ESCAPES, ESCAPE_CAPTURED, ESCAPE_ATARI, ESCAPE_CHASED, RACE_BEHIND,
    RACE_LOST, WHITE_TWO_EYES, WHITE_LIVES, VITAL_TAKEN, NO_TWO_EYES, WHITE_FREE, WHITE_SAFE, WHITE_AHEAD,
)


def groups(board: Board, color: str) -> list[tuple[set, set]]:
    """Every group of this colour, each with its liberties."""
    seen, found = set(), []
    for y, row in enumerate(board.grid):
        for x, point in enumerate(row):
            if point == color and (x, y) not in seen:
                group, liberties = board.group_and_liberties(x, y)
                seen |= group
                found.append((group, liberties))
    return found


def neighbor_groups(board: Board, point: tuple[int, int], color: str) -> list[tuple[set, set]]:
    """The separate groups of this colour touching a point."""
    found = []
    for neighbor in board.neighbors(*point):
        if board.get(*neighbor) == color and not any(neighbor in group for group, _ in found):
            found.append(board.group_and_liberties(*neighbor))
    return found


def largest_group(board: Board, color: str) -> tuple[set, set] | None:
    return max(groups(board, color), key=lambda found: len(found[0]), default=None)


def distance(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def nearest(points: set, to: tuple[int, int]) -> tuple[int, int]:
    return min(points, key=lambda point: (distance(point, to), point[1], point[0]))


def explain_wrong_move(goal: str, marks: tuple, before: Board, board: Board, black_move: tuple[int, int],
                       reply: tuple[int, int] | None, captured: list, translate, name, ownership=None) -> str:
    """Why Black's move fails, in two short sentences.

    `before` is the position before Black's wrong move and `board` the one after
    White's answer; `captured` lists the Black stones White's answer took off;
    `name` turns a point into a name like "C17"; `ownership` is KataGo's judgement
    (+1 Black, -1 White) when KataGo chose White's answer.
    """
    if reply is None:
        return translate(NO_ANSWER if goal == "play" else NOT_YET)
    after_black = before.copy()
    black_captures = after_black.play(*black_move, BLACK)
    move = move_effect(after_black, black_move, black_captures, translate, name)
    answered = translate(KATAGO_ANSWERS if ownership else WHITE_ANSWERS, move=move, point=name(reply))
    template, values = result(goal, marks, board, reply, captured, ownership)
    if "point" in values:
        values["point"] = name(values["point"])
    return join([answered, translate(template, **values)])


def join(sentences: list[str]) -> str:
    """Join sentences with a space in English and none in Chinese."""
    return "".join(sentence if sentence.endswith("。") else sentence + " " for sentence in sentences).strip()


def move_effect(after_black: Board, move: tuple[int, int], black_captures: list, translate, name) -> str:
    """What Black's move did to White, or why it put no pressure on White."""
    point = name(move)
    if black_captures:
        return translate(MOVE_CAPTURED, point=point)
    white = neighbor_groups(after_black, move, WHITE)
    if white:
        fewest = min(len(liberties) for _, liberties in white)
        if fewest == 1:
            return translate(MOVE_ATARI, point=point)
        return translate(MOVE_TOOK_LIBERTY, point=point, count=fewest)
    if any(after_black.get(*neighbor) == BLACK for neighbor in after_black.neighbors(*move)):
        return translate(MOVE_OWN_LIBERTY, point=point)
    return translate(MOVE_NO_PRESSURE, point=point)


def result(goal, marks, board, reply, captured, ownership) -> tuple[str, dict]:
    """What White's answer means for Black (template and values), most important first."""
    marked = [point for point in marks if board.get(*point) != EMPTY]

    if goal == "capture":
        if not marked:
            return TARGET_ESCAPES, {}
        atari = [stones for stones, libs in neighbor_groups(board, reply, BLACK) if len(libs) == 1]
        if atari and not captured:
            return YOUR_STONES_ATARI, {"point": nearest(atari[0], reply)}
        group, liberties = board.group_and_liberties(*marked[0])
        if len(group) > len(marks) + (1 if reply in group else 0):
            return TARGET_CONNECTED, {}
        if len(liberties) >= 3:
            return TARGET_FREE, {"count": len(liberties)}
        return TARGET_ESCAPES, {}

    if goal == "escape":
        if not marked:
            return ESCAPE_CAPTURED, {}
        _, liberties = board.group_and_liberties(*marked[0])
        if len(liberties) == 1:
            return ESCAPE_ATARI, {}
        return ESCAPE_CHASED, {"count": len(liberties)}

    if goal == "race":
        if marked:
            white_group, white_liberties = board.group_and_liberties(*marked[0])
            touching = {n for stone in white_group for n in board.neighbors(*stone) if board.get(*n) == BLACK}
            if touching:
                black_liberties = min(len(board.group_and_liberties(*stone)[1]) for stone in touching)
                if black_liberties <= len(white_liberties):
                    return RACE_BEHIND, {"white": len(white_liberties), "black": black_liberties}
        return RACE_LOST, {}

    if goal == "kill":
        found = largest_group(board, WHITE)
        if found and has_two_real_eyes(board, next(iter(found[0]))):
            return WHITE_TWO_EYES, {}
        return WHITE_LIVES, {}

    if goal == "live":
        found = largest_group(board, BLACK)
        if found and any(n in found[0] for n in board.neighbors(*reply)) and not captured:
            return VITAL_TAKEN, {}
        return NO_TWO_EYES, {}

    # "play": a classical problem with no stated goal, so say what happens to the stones near the answer.
    if ownership:
        lost = {(x, y) for y, row in enumerate(board.grid) for x, point in enumerate(row)
                if point == BLACK and ownership[y][x] < -LOST}
        if lost:
            return YOUR_STONES_LOST, {"point": nearest(lost, reply)}
    if captured:
        return STONES_CAPTURED, {"count": len(captured)}
    near = [(stones, liberties) for stones, liberties in groups(board, BLACK)
            if any(distance(stone, reply) <= 2 for stone in stones)]
    if near:
        stones, liberties = min(near, key=lambda found: (len(found[1]), distance(nearest(found[0], reply), reply)))
        if len(liberties) == 1:
            return YOUR_STONES_ATARI, {"point": nearest(stones, reply)}
        if len(liberties) == 2:
            return YOUR_STONES_SHORT, {"point": nearest(stones, reply), "count": 2}
    group, liberties = board.group_and_liberties(*reply)
    if has_two_real_eyes(board, reply):
        return WHITE_TWO_EYES, {}
    if len(liberties) >= 3 and len(group) > 1:
        return WHITE_FREE, {"count": len(liberties)}
    if ownership and len(group) > 1 and all(ownership[y][x] < -LOST for x, y in group):
        return WHITE_SAFE, {}
    return WHITE_AHEAD, {}
