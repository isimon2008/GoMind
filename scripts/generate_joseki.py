"""Check the joseki lines with KataGo (standard network) and save them.

Run from the project folder:
    .venv/bin/python -m scripts.generate_joseki            (check every line)
    .venv/bin/python -m scripts.generate_joseki KEY ...    (check only these, keep the others)

The lines below were chosen by hand from KataGo explorations, stopping where joseki books
stop. (Letting KataGo decide where a joseki ends did not work: it judges almost any local
move worth less than playing elsewhere, or worth more than passing.) This script checks
that every move loses at most MAX_LOSS points compared with KataGo's best local move,
and records other local moves within GOOD_ENOUGH points, which practice accepts as good.
"""

import json
import sys
from pathlib import Path

from gomind.engine import ANALYZER, gtp_point, point_from_gtp

OUTPUT = Path(__file__).resolve().parent.parent / "gomind" / "data" / "joseki_lines.json"
# The other corners are taken, so the top-right is urgent. Balanced (no passes): an extra
# move for one side makes the other play desperately, which is not joseki.
CONTEXT = ["D4", "Q4", "D16", "K10"]
MAX_LOSS = 2.0
GOOD_ENOUGH = 1.0
CANDIDATES = 6  # how many of KataGo's top local moves are compared at each step

LINES = {
    "star_low_approach_knight": "Q16 R14 O17 R11",
    "komoku_low_approach": "R16 P17 Q15",
    "star_three_three": "Q16 R17 R16 Q17 P16 O18",
    "three_three_shoulder": "R17 Q16 Q17 P16 P17 O16",
    "komoku_attach": "R16 P17 Q17 P16 R14 L16",
    "star_low_approach_attach": "Q16 R14 R15 Q14 O16 Q10",
    "komoku_high_approach": "R16 P16 P17 O17 Q17 O16 Q14 K16",
    "star_low_approach_jump": "Q16 R14 O16 P15 P16 S16 R17 R11",
    "star_two_space_high_pincer": "Q16 R14 Q11 R17 R16 Q17 P16 S16 S15 S17 R15 O17",
    "star_three_three_top": "Q16 R17 Q17 R16 Q15 S14",
    "star_high_approach_knight": "Q16 Q14 O17",
    "komoku_one_space_high_pincer": "R16 P17 N16 P15 Q14",
    "mokuhazushi_approach": "P17 R16 Q15 R15 Q14 R13",
    # From Sensei's Library diagrams (senseis.xmp.net), turned into the top-right corner.
    "komoku_diagonal_extension": "R16 P17 Q15 L17",
    "komoku_knight_extension": "R16 P17 Q14 L17",
    "star_high_approach_jump": "Q16 O16 Q14 Q17 R17 P17 R18",
    "three_three_high_approach": "R17 P16 Q15 P15 Q14 P14 Q13 Q17 R18 K16",
    "star_one_space_high_pincer": "Q16 O17 M16 O15 Q14 Q18 R17 M18",
    "star_high_approach_attach_top": "Q16 O16 O17 N17 P17 M16 R14",
    "komoku_knight_corner": "R16 P17 Q14 R17 S17 Q16 R15 R18 R10",
    "komoku_knight_approach": "R16 P17 Q14 R12 Q17 P16 R14",
    "komoku_upper_attachment": "R16 P17 P16 O16 P15 Q17 R17 L17",
    "komoku_one_space_low_pincer_crawl": "R16 P17 N17 Q15 R15 Q14 R13",
    "komoku_high_approach_outside": "R16 P16 P15 O15 Q15 N16",
    "komoku_high_approach_low_extension": "R16 P16 R14 R17 S17 Q17 S18 L17",
    "komoku_high_approach_knight": "R16 P16 Q14 R17 S17 Q17 S15 M17",
    "star_two_space_low_pincer_three_three": "Q16 O17 L17 R17 Q17 R16 Q15 Q18 P18 R18 P17 R14 O16",
    "komoku_push_and_cut": "R16 P17 N17 Q15 Q16 P16 P15 O15 P14 N16 Q13 L16",
    "small_avalanche": "Q17 Q15 R15 Q16 R16 P17 Q14 R17 Q18 S17 P18 O16 O17 R14 P16 P15 O15 P14 N16 Q13",
    "large_avalanche": "Q17 Q15 R15 Q16 R16 P17 R14 Q14 Q13 R17 Q18 S17 R18 R13 R12 S18 P18 S13 S14 S12 S16 R11 P13 O15 O17",
    # Also checked against Chinese Wikipedia's 芈氏飞刀 diagram; the dagger itself is the 17th move.
    "flying_dagger": "Q16 R17 Q17 R16 R14 S14 S13 R15 Q14 Q15 P15 P16 P18 O16 O15 N15 N14",
}


def local(point) -> bool:
    return point is not None and point[0] >= 9 and point[1] <= 9


def local_candidates(moves: list) -> list:
    """KataGo's top local moves for the side to play, from its quick evaluation."""
    with ANALYZER.lock:
        ANALYZER.set_up(moves)
        tokens = ANALYZER.send("kata-raw-nn 0").split()
    start = tokens.index("policy") + 1
    policy = [float(value) for value in tokens[start:start + 361]]
    ranked = sorted(((value, index) for index, value in enumerate(policy) if value == value), reverse=True)
    points = [(index % 19, index // 19) for _, index in ranked]
    return [point for point in points if local(point)][:CANDIDATES]


def mover_lead(moves: list, move) -> float:
    """The lead after `move` for the player who makes it."""
    sign = 1 if len(moves) % 2 == 0 else -1
    return sign * ANALYZER.evaluate(moves + [move])["black_lead"]


def check(line: str) -> list[dict]:
    moves = [point_from_gtp(name) for name in CONTEXT]
    steps = []
    for name in line.split():
        move = point_from_gtp(name)
        candidates = local_candidates(moves)
        leads = {point: mover_lead(moves, point) for point in set(candidates) | {move}}
        best = max(leads.values())
        loss = best - leads[move]
        if loss > MAX_LOSS:
            raise ValueError(f"{name} loses {loss:.1f} points; KataGo prefers {gtp_point(max(leads, key=leads.get))}")
        alternatives = [gtp_point(p) for p in candidates if p != move and leads[move] - leads[p] <= GOOD_ENOUGH]
        steps.append({"move": name, "alternatives": alternatives, "loss": round(loss, 1)})
        moves.append(move)
    return steps


def main():
    keys = sys.argv[1:] or list(LINES)
    results = json.loads(OUTPUT.read_text()) if sys.argv[1:] and OUTPUT.exists() else {}
    for key in keys:
        results[key] = {"moves": check(LINES[key])}
        print(key, " ".join(f"{s['move']}({s['loss']:+.1f})" for s in results[key]["moves"]), flush=True)
    OUTPUT.write_text(json.dumps({key: results[key] for key in LINES if key in results}, indent=1))


if __name__ == "__main__":
    main()
