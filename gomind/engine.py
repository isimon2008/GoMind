"""Playing games against KataGo, which imitates a human player of a chosen rank.

Python keeps the rules (legal moves, captures, ko). KataGo only chooses White's
moves: it talks GTP (Go Text Protocol) through standard input and output.
"""

import random
import subprocess
import threading
from pathlib import Path

from gomind.problems import COLUMN_LETTERS, LEVELS
from gomind.rules import BLACK, EMPTY, WHITE, Board, IllegalMove, opponent

PROJECT_ROOT = Path(__file__).resolve().parent.parent
KATAGO_BINARY = PROJECT_ROOT / ".katago-env" / "bin" / "katago"
HUMAN_MODEL = PROJECT_ROOT / "katago-models" / "b18c384nbt-humanv0.bin.gz"
STANDARD_MODEL = PROJECT_ROOT / "katago-models" / "kata1-b18c384nbt-s9996604416-d4316597426.bin.gz"
CONFIG = Path(__file__).parent / "katago" / "gtp_human.cfg"
ANALYSIS_CONFIG = Path(__file__).parent / "katago" / "analysis.cfg"
SIZE = 19  # the usual board; 9×9 and 13×13 games pass their own size
BOARD_SIZES = (9, 13, 19)
COUNT_AFTER_MOVES = {9: 30, 13: 60, 19: 150}  # when a game may be counted and finished early
KOMI = 7.5
NEUTRAL = 0.2  # ownership closer to 0 than this counts for nobody


class EngineUnavailable(Exception):
    """KataGo is not installed on this computer (or stopped working)."""


def gtp_point(point: tuple[int, int] | None, size: int = SIZE) -> str:
    if point is None:
        return "pass"
    x, y = point
    return f"{COLUMN_LETTERS[x]}{size - y}"


def point_from_gtp(vertex: str, size: int = SIZE) -> tuple[int, int] | None:
    vertex = vertex.strip().upper()
    if vertex in ("PASS", "RESIGN"):
        return None
    return COLUMN_LETTERS.index(vertex[0]), size - int(vertex[1:])


# GoMind's kyu levels are spread over KataGo's weaker human ranks (it imitates players
# down to 20 kyu), because total beginners could not beat a real 9 kyu.
KYU_PROFILES = {
    "9k": "rank_20k", "8k": "rank_18k", "7k": "rank_16k", "6k": "rank_14k", "5k": "rank_12k",
    "4k": "rank_10k", "3k": "rank_8k", "2k": "rank_6k", "1k": "rank_4k",
}
# How often the weakest levels play a beginner's move instead of KataGo's: a nearby, legal,
# but unplanned move. Even KataGo's 20 kyu profile knows opening patterns (定式) that real
# beginners don't.
BEGINNER_MOVE_RATES = {"9k": 0.4, "8k": 0.25, "7k": 0.12}


def beginner_move(moves: list, rng: random.Random, size: int = SIZE) -> tuple[int, int] | None:
    """A move a beginner might play for White: an empty point near the stones, legal, and not
    filling one of White's own eyes. None if there is no such point."""
    state = replay(moves, size)
    board = state["board"]
    stones = [(x, y) for y in range(size) for x in range(size) if board.get(x, y) != EMPTY]
    if not stones:
        return None
    nearby = {
        (x, y)
        for sx, sy in stones
        for x in range(sx - 2, sx + 3)
        for y in range(sy - 2, sy + 3)
        if 0 <= x < size and 0 <= y < size and board.get(x, y) == EMPTY and abs(x - sx) + abs(y - sy) <= 2
    }
    candidates = sorted(nearby)
    rng.shuffle(candidates)
    for point in candidates:
        if all(board.get(*n) == WHITE for n in board.neighbors(*point)):
            continue  # filling its own eye
        try:
            replay(moves + [point], size)
        except IllegalMove:
            continue
        return point
    return None


# A little more randomness in move choice at the weakest levels.
TEMPERATURES = {"9k": 1.0, "8k": 0.95, "7k": 0.9, "6k": 0.85, "5k": 0.8}
DEFAULT_TEMPERATURE = 0.7


def rank_profile(level: str) -> str:
    """GoMind level → KataGo human profile: "9k" → "rank_20k", "3d" → "rank_3d"."""
    if level not in LEVELS:
        raise ValueError(f"Unknown level {level}")
    return KYU_PROFILES.get(level, f"rank_{level}")


def replay(moves: list[tuple[int, int] | None], size: int = SIZE) -> dict:
    """Replay a game from the start (Black first). Raises IllegalMove for a bad move.

    Returns the board, the ko point the next player may not take, and how many
    stones each side has captured.
    """
    board, ko_point = Board(size), None
    captures = {BLACK: 0, WHITE: 0}
    color = BLACK
    for move in moves:
        if move is None:
            ko_point = None
        else:
            captured = board.play(*move, color, ko_point)
            captures[color] += len(captured)
            ko_point = None
            if len(captured) == 1:
                group, liberties = board.group_and_liberties(*move)
                if len(group) == 1 and len(liberties) == 1:
                    ko_point = captured[0]
        color = opponent(color)
    return {"board": board, "ko_point": ko_point, "captures": captures}


class KataGoProcess:
    """One KataGo process talking GTP; requests take turns using it."""

    def __init__(self, config: Path, model: Path, human_model: Path | None = None):
        self.config, self.model, self.human_model = config, model, human_model
        self.process = None
        self.lock = threading.Lock()

    def available(self) -> bool:
        return KATAGO_BINARY.exists() and self.model.exists()

    def start(self) -> None:
        if not self.available():
            raise EngineUnavailable("KataGo is not installed on this computer.")
        command = [str(KATAGO_BINARY), "gtp", "-config", str(self.config), "-model", str(self.model)]
        if self.human_model:
            command += ["-human-model", str(self.human_model)]
        self.process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, cwd=PROJECT_ROOT,
        )

    def send(self, command: str) -> str:
        """Send one GTP command and return KataGo's answer (without the "= ")."""
        if self.process is None or self.process.poll() is not None:
            self.start()
        try:
            self.process.stdin.write(command + "\n")
            self.process.stdin.flush()
            lines = []
            while True:
                line = self.process.stdout.readline()
                if line == "":
                    raise EngineUnavailable("KataGo stopped unexpectedly.")
                if line.strip() == "" and lines:
                    break
                if line.strip():
                    lines.append(line.strip())
        except (BrokenPipeError, OSError) as error:
            self.process = None
            raise EngineUnavailable("KataGo stopped unexpectedly.") from error
        answer = " ".join(lines)
        if answer.startswith("?"):
            raise EngineUnavailable(f"KataGo refused a command: {answer}")
        return answer.lstrip("= ").strip()

    def set_up(self, moves: list, level: str | None = None, size: int = SIZE) -> None:
        self.send(f"boardsize {size}")
        self.send("clear_board")
        self.send(f"komi {KOMI}")
        if level:
            self.send(f"kata-set-param humanSLProfile {rank_profile(level)}")
            self.send(f"kata-set-param chosenMoveTemperature {TEMPERATURES.get(level, DEFAULT_TEMPERATURE)}")
        color = BLACK
        for move in moves:
            self.send(f"play {color} {gtp_point(move, size)}")
            color = opponent(color)

    def choose_move(self, level: str, moves: list, size: int = SIZE, avoid: list | None = None) -> str:
        """White's reply after `moves`: a GTP vertex like "D4", "pass", or "resign".

        `avoid` lists points White must not play this move (for example, joseki it does not know).
        """
        with self.lock:
            self.set_up(moves, level, size)
            if not avoid:
                return self.send("genmove W").lower()
            points = ",".join(gtp_point(point, size) for point in avoid)
            # Answers with search details and then "play D4"; the move is the last word.
            return self.send(f"kata-genmove_analyze W avoid W {points} 1").split()[-1].lower()

    def judge(self, level: str, moves: list, size: int = SIZE) -> dict:
        """KataGo's quick estimate of the position, from Black's point of view.

        Returns Black's expected lead in points (komi included), Black's chance
        of winning, and for each point how surely it belongs to Black (+1) or White (-1).
        """
        with self.lock:
            self.set_up(moves, level, size)
            tokens = self.send("kata-raw-nn 0").split()
        values = {name: tokens.index(name) for name in ("whiteWin", "whiteLead", "whiteOwnership")}
        start = values["whiteOwnership"] + 1
        ownership = [-float(value) for value in tokens[start:start + size * size]]
        return {
            "black_lead": -float(tokens[values["whiteLead"] + 1]),
            "black_win_chance": 1 - float(tokens[values["whiteWin"] + 1]),
            "ownership": [ownership[row * size:(row + 1) * size] for row in range(size)],
        }

    def count(self, level: str, moves: list, size: int = SIZE) -> str:
        """The result of counting the game now, like "W+6.5" or "B+3.5".

        Uses the quick position check: every point goes to whoever owns it (so dead stones count
        for the opponent), which is Chinese area scoring, then White gets the komi. KataGo's own
        final_score command searches much deeper and took up to two minutes on a laptop.
        """
        ownership = self.judge(level, moves, size)["ownership"]
        # Points KataGo is unsure about (near 0) are neutral, like dame in a real count.
        black = sum(value > NEUTRAL for row in ownership for value in row)
        white = sum(value < -NEUTRAL for row in ownership for value in row)
        margin = black - white - KOMI
        return f"B+{margin:g}" if margin > 0 else f"W+{-margin:g}"


class KataGo(KataGoProcess):
    """The AI opponent: KataGo's human-like network, playing at a chosen rank."""

    def __init__(self):
        super().__init__(CONFIG, HUMAN_MODEL, HUMAN_MODEL)


class Analyzer(KataGoProcess):
    """Game review: KataGo's standard (strongest) network judging positions."""

    def __init__(self):
        super().__init__(ANALYSIS_CONFIG, STANDARD_MODEL)

    def evaluate(self, moves: list, size: int = SIZE) -> dict:
        """Black's win rate and score lead after `moves`, and the next player's best move."""
        with self.lock:
            self.set_up(moves, size=size)
            tokens = self.send("kata-raw-nn 0").split()
        index = {name: tokens.index(name) for name in ("whiteWin", "whiteLead", "policy", "policyPass")}
        policy = [float(value) for value in tokens[index["policy"] + 1: index["policy"] + 1 + size * size]]
        best = max(range(size * size), key=lambda i: policy[i] if policy[i] == policy[i] else -1.0)  # NaN = occupied
        pass_prior = float(tokens[index["policyPass"] + 1])
        best_move = None if pass_prior > policy[best] else (best % size, best // size)
        return {
            "black_win_rate": 1 - float(tokens[index["whiteWin"] + 1]),
            "black_lead": -float(tokens[index["whiteLead"] + 1]),
            "best_move": best_move,
        }

    def answer_problem(self, grid: list, black_move: tuple[int, int], allowed: set) -> dict | None:
        """White's answer to a 死活题 move the book gives no answer for.

        KataGo's first instinct (one look, no search: searching takes minutes on a laptop),
        limited to points near the problem. Returns the answer, the stones it captured,
        and the board after it with how surely each point belongs to Black (+1) or White (-1).
        """
        board = Board(len(grid), [row[:] for row in grid])
        size = board.size
        stones = " ".join(f"{color} {gtp_point((x, y), size)}"
                          for y, row in enumerate(grid) for x, color in enumerate(row) if color != EMPTY)
        with self.lock:
            self.send(f"boardsize {size}")
            self.send("clear_board")
            self.send(f"set_position {stones}")
            self.send(f"play {BLACK} {gtp_point(black_move, size)}")
            board.play(*black_move, BLACK)
            tokens = self.send("kata-raw-nn 0").split()
            start = tokens.index("policy") + 1
            policy = [float(value) for value in tokens[start:start + size * size]]
            ranked = sorted((point for point in allowed if policy[point[1] * size + point[0]] == policy[point[1] * size + point[0]]),
                            key=lambda point: -policy[point[1] * size + point[0]])  # NaN marks taken points
            for reply in ranked:
                after = board.copy()
                try:
                    captured = after.play(*reply, WHITE)
                except IllegalMove:
                    continue
                self.send(f"play {WHITE} {gtp_point(reply, size)}")
                tokens = self.send("kata-raw-nn 0").split()
                start = tokens.index("whiteOwnership") + 1
                ownership = [-float(value) for value in tokens[start:start + size * size]]
                return {"reply": reply, "captured": captured, "board": after,
                        "ownership": [ownership[row * size:(row + 1) * size] for row in range(size)]}
        return None


class StandInEngine:
    """A quick stand-in for KataGo, used only by the browser tests (GOMIND_STAND_IN_AI=1).

    It answers at once: a pass after Black passes, otherwise the empty point nearest the
    bottom-right corner that is legal. It counts every game as a small win for Black.
    """

    def available(self) -> bool:
        return True

    def choose_move(self, level: str, moves: list, size: int = SIZE, avoid: list | None = None) -> str:
        if moves and moves[-1] is None:
            return "pass"
        for index in range(size * size - 1, -1, -1):
            point = (index % size, index // size)
            try:
                replay(moves + [point], size)
            except IllegalMove:
                continue
            return gtp_point(point, size)
        return "pass"

    def judge(self, level: str, moves: list, size: int = SIZE) -> dict:
        return {"black_lead": 3.5, "black_win_chance": 0.7, "ownership": [[0.0] * size for _ in range(size)]}

    def count(self, level: str, moves: list, size: int = SIZE) -> str:
        return "B+3.5"


ENGINE = KataGo()
ANALYZER = Analyzer()
STAND_IN_ENGINE = StandInEngine()
