"""Famous professional games of the last 20 years, for review with KataGo.

The records come from Andries Brouwer's public-domain collection (see scripts/import_pro_games.py).
Names in the records are romanized; the Chinese page shows the players' Chinese names.
"""

import json
import re
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "pro_games.json"

PLAYER_NAMES_ZH = {
    "AlphaGo": "AlphaGo", "Byun Sangil": "卞相壹", "Chen Yaoye": "陈耀烨", "Choi Cheolhan": "崔哲瀚",
    "Choi Jeong": "崔精", "Dang Yifei": "党毅飞", "Ding Hao": "丁浩", "Gu Li": "古力", "Ichiriki Ryo": "一力辽",
    "Ida Atsushi": "井田笃纪", "Iyama Yuta": "井山裕太", "Ke Jie": "柯洁", "Kim Jiseok": "金志锡", "Kong Jie": "孔杰",
    "Lee Changho": "李昌镐", "Lee Sedol": "李世石", "Park Junghwan": "朴廷桓", "Park Yeonghun": "朴永训",
    "Qiu Jun": "邱峻", "Shi Yue": "时越", "Shin Jinseo": "申真谞", "Shin Minjun": "申旻埈", "Takao Shinji": "高尾绅路",
    "Tang Weixing": "唐韦星", "Tuo Jiaxi": "庹嘉熙", "Xie Erhao": "谢尔豪", "Xie Ke": "谢科", "Yang Dingxin": "杨鼎新",
}
CUPS_ZH = {"Samsung": "三星杯", "LG": "LG杯", "Chunlan": "春兰杯", "Ing": "应氏杯", "Bailing": "百灵杯", "Mlily": "梦百合杯"}
TITLES_ZH = {"Meijin": "名人战", "Judan": "十段战"}
EVENTS_ZH = {"Future of Go Summit": "乌镇围棋峰会", "Google DeepMind Challenge Match": "谷歌 DeepMind 挑战赛"}
DIGITS_ZH = "零一二三四五六七八九"


def event_zh(event: str) -> str:
    """"17th Samsung Cup Final" → "第17届三星杯决赛", "54th Judan Title" → "第54期十段战"."""
    if event in EVENTS_ZH:
        return EVENTS_ZH[event]
    cup = re.fullmatch(r"(\d+)(?:st|nd|rd|th) (\w+) Cup( Final)?", event)
    if cup and cup.group(2) in CUPS_ZH:
        return f"第{cup.group(1)}届{CUPS_ZH[cup.group(2)]}{'决赛' if cup.group(3) else ''}"
    title = re.fullmatch(r"(\d+)(?:st|nd|rd|th) (\w+) Title", event)
    if title and title.group(2) in TITLES_ZH:
        return f"第{title.group(1)}期{TITLES_ZH[title.group(2)]}"
    return event


def rank_zh(rank: str) -> str:
    """"9p" or "9p, Kisei" → "九段"; anything else stays as it is."""
    match = re.match(r"(\d)p\b", rank)
    return f"{DIGITS_ZH[int(match.group(1))]}段" if match else rank


def with_chinese(game: dict) -> dict:
    return game | {
        "black_zh": PLAYER_NAMES_ZH.get(game["black"], game["black"]),
        "white_zh": PLAYER_NAMES_ZH.get(game["white"], game["white"]),
        "black_rank_zh": rank_zh(game["black_rank"]),
        "white_rank_zh": rank_zh(game["white_rank"]),
        "event_zh": event_zh(game["event"]),
    }


PRO_GAMES = (
    {game["id"]: with_chinese(game) for game in json.loads(DATA_FILE.read_text())} if DATA_FILE.exists() else {}
)
