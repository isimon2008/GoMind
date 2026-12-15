"""Games between two people: invite codes and clocks.

The server keeps the clocks, so neither player's browser decides how much time is left.
Each side's clock is stored as it was when their turn began; the time used so far in the
current turn is worked out from turn_started_at.
"""

import math
import secrets

# The same time controls as games against the AI (see TIME_CONTROLS in app.js).
TIME_CONTROLS = {
    "blitz": {"main": 10 * 60, "periods": 3, "period": 30},
    "regular": {"main": 30 * 60, "periods": 5, "period": 30},
    "slow": {"main": 90 * 60, "periods": 5, "period": 60},
    "": {"main": 0, "periods": 0, "period": 0},
}
# No 0/O or 1/I/L, so a code read out loud or copied by hand is not mistyped.
CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 6
SIDES = {"B": "black", "W": "white"}


def new_code() -> str:
    return "".join(secrets.choice(CODE_LETTERS) for _ in range(CODE_LENGTH))


def normalize_code(code: str) -> str:
    return code.strip().upper().replace(" ", "")


def new_clock(time_control: str) -> dict | None:
    control = TIME_CONTROLS[time_control]
    if not control["main"]:
        return None
    side = {"main": float(control["main"]), "periods": control["periods"]}
    return {"black": dict(side), "white": dict(side)}


def spend(side: dict, elapsed: float, time_control: str) -> tuple[dict, bool]:
    """One side's clock after a turn that took `elapsed` seconds, and whether they ran out.

    Main time goes first. After it, each move must be made within one byoyomi period; every
    period used up completely costs one period, and a period not used up is given back in full.
    """
    control = TIME_CONTROLS[time_control]
    main = side["main"] - elapsed
    if main >= 0:
        return {"main": main, "periods": side["periods"]}, False
    used = math.floor(-main / control["period"])
    periods = side["periods"] - used
    if periods <= 0:
        return {"main": 0.0, "periods": 0}, True
    return {"main": 0.0, "periods": periods}, False


def turn_color(moves: list) -> str:
    return "B" if len(moves) % 2 == 0 else "W"


def two_passes(moves: list) -> bool:
    return len(moves) >= 2 and moves[-1] is None and moves[-2] is None
