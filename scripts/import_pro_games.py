"""Turn chosen professional game records (SGF files) into gomind/data/pro_games.json.

The games come from Andries Brouwer's collection at https://homepages.cwi.nl/~aeb/go/games/,
which he describes as public domain. Run from the project folder:
    .venv/bin/python -m scripts.import_pro_games GAMES_FOLDER
GAMES_FOLDER is where games.tgz was unpacked; CHOSEN below lists the files, relative to it.
"""

import json
import re
import sys
from pathlib import Path

from gomind.engine import replay

OUTPUT = Path(__file__).resolve().parent.parent / "gomind" / "data" / "pro_games.json"
CHOSEN: list[tuple[str, str, str]] = [
    # (file in the collection, why the game is famous in English, the same in Chinese)
    ("AlphaGo/LeeSedol/1.sgf", "Game 1 of AlphaGo vs Lee Sedol: the first time a computer beat a top professional in an even match.", "AlphaGo 对李世石第一局：电脑第一次在分先比赛中战胜顶尖职业棋手。"),
    ("AlphaGo/LeeSedol/2.sgf", "Game 2 of AlphaGo vs Lee Sedol, with AlphaGo's famous shoulder hit on the fifth line, move 37.", "AlphaGo 对李世石第二局，AlphaGo 第 37 手五路肩冲举世闻名。"),
    ("AlphaGo/LeeSedol/3.sgf", "Game 3 of AlphaGo vs Lee Sedol: AlphaGo wins the match.", "AlphaGo 对李世石第三局：AlphaGo 赢下了整个比赛。"),
    ("AlphaGo/LeeSedol/4.sgf", "Game 4 of AlphaGo vs Lee Sedol: Lee's brilliant wedge at move 78 wins the only human game of the match.", "AlphaGo 对李世石第四局：李世石第 78 手的妙手“挖”，赢下了人类在这次比赛中唯一的一盘。"),
    ("AlphaGo/LeeSedol/5.sgf", "Game 5 of AlphaGo vs Lee Sedol, the last game of the match.", "AlphaGo 对李世石第五局，比赛的最后一盘。"),
    ("AlphaGo/May2017/1.sgf", "Game 1 of the Future of Go Summit: AlphaGo beats world number one Ke Jie by half a point.", "乌镇围棋峰会第一局：AlphaGo 以半目战胜世界第一柯洁。"),
    ("AlphaGo/May2017/2.sgf", "Game 2 of the Future of Go Summit: Ke Jie fights hard in the opening, but AlphaGo wins.", "乌镇围棋峰会第二局：柯洁开局奋力拼搏，但 AlphaGo 获胜。"),
    ("AlphaGo/May2017/5.sgf", "Game 3 of the Future of Go Summit, AlphaGo's last match against a human.", "乌镇围棋峰会第三局，AlphaGo 与人类的最后一场比赛。"),
    ("Mlily/02/F1.sgf", "Mlily Cup final, game 1: Lee Sedol against the young Ke Jie, a five-game final between two of the strongest players of the time.", "梦百合杯决赛第一局：李世石对年轻的柯洁，这是当时两位最强棋手之间的五番棋决赛。"),
    ("Mlily/02/F2.sgf", "Mlily Cup final, game 2: Ke Jie strikes back.", "梦百合杯决赛第二局：柯洁扳回一局。"),
    ("Mlily/02/F3.sgf", "Mlily Cup final, game 3: Ke Jie takes the lead.", "梦百合杯决赛第三局：柯洁取得领先。"),
    ("Mlily/02/F4.sgf", "Mlily Cup final, game 4: Lee Sedol levels the match.", "梦百合杯决赛第四局：李世石追平比分。"),
    ("Mlily/02/F5.sgf", "Mlily Cup final, game 5: Ke Jie wins the deciding game by a point and a half.", "梦百合杯决赛决胜局：柯洁以一目半赢下决胜局。"),
    ("Samsung/17/F1.sgf", "Samsung Cup final, game 1: Lee Sedol beats Gu Li by half a point.", "三星杯决赛第一局：李世石半目战胜古力。"),
    ("Samsung/17/F2.sgf", "Samsung Cup final, game 2: Gu Li wins, setting up a deciding game.", "三星杯决赛第二局：古力获胜，比赛进入决胜局。"),
    ("Samsung/17/F3.sgf", "Samsung Cup final, game 3: Lee Sedol wins the title by half a point.", "三星杯决赛决胜局：李世石半目夺冠。"),
    ("Samsung/12/F3.sgf", "Samsung Cup final, deciding game: Lee Sedol against Park Yeonghun.", "三星杯决赛决胜局：李世石对朴永训。"),
    ("LG/13/F2.sgf", "LG Cup final, game 2: Gu Li beats Lee Sedol to win the title.", "LG 杯决赛第二局：古力战胜李世石夺冠。"),
    ("Samsung/13/F2.sgf", "Samsung Cup final, game 2: Lee Sedol beats Kong Jie to win the title.", "三星杯决赛第二局：李世石战胜孔杰夺冠。"),
    ("Ing/06/30.sgf", "Ing Cup final, game 4: Choi Cheolhan beats Lee Changho, the greatest player of the previous era.", "应氏杯决赛第四局：崔哲瀚战胜上一个时代最伟大的棋手李昌镐。"),
    ("Chunlan/09/F3.sgf", "Chunlan Cup final, deciding game: Chen Yaoye against Lee Sedol.", "春兰杯决赛决胜局：陈耀烨对李世石。"),
    ("Samsung/18/F1.sgf", "Samsung Cup final, game 1: the young Tang Weixing beats Lee Sedol by half a point.", "三星杯决赛第一局：年轻的唐韦星半目战胜李世石。"),
    ("Samsung/19/F2.sgf", "Samsung Cup final, game 2: Kim Jiseok wins the title against Tang Weixing.", "三星杯决赛第二局：金志锡战胜唐韦星夺冠。"),
    ("LG/19/F3.sgf", "LG Cup final, deciding game: Park Junghwan wins his first LG Cup by a point and a half.", "LG 杯决赛决胜局：朴廷桓以一目半赢得他的第一个 LG 杯。"),
    ("Bailing/02/F5.sgf", "Bailing Cup final, deciding game: Ke Jie wins his first world title.", "百灵杯决赛决胜局：柯洁赢得他的第一个世界冠军。"),
    ("Samsung/20/F1.sgf", "Samsung Cup final, game 1: Ke Jie against Shi Yue.", "三星杯决赛第一局：柯洁对时越。"),
    ("Samsung/21/17.sgf", "Samsung Cup semifinal, deciding game: Ke Jie beats Lee Sedol, months after the AlphaGo match.", "三星杯半决赛决胜局：AlphaGo 大战几个月后，柯洁战胜李世石。"),
    ("Samsung/21/F3.sgf", "Samsung Cup final, deciding game: Ke Jie wins against Tuo Jiaxi.", "三星杯决赛决胜局：柯洁战胜庹嘉熙。"),
    ("Ing/08/37.sgf", "Ing Cup final, game 5: Tang Weixing beats Park Junghwan in the deciding game.", "应氏杯决赛第五局：唐韦星在决胜局中战胜朴廷桓。"),
    ("LG/22/F2.sgf", "LG Cup final, game 2: Japan's Iyama Yuta wins by half a point in a world final.", "LG 杯决赛第二局：日本的井山裕太在世界大赛决赛中半目获胜。"),
    ("Judan/Title/Jud-2016-4.sgf", "Judan title match, game 4: Iyama Yuta becomes the first player to hold all seven major Japanese titles at once.", "十段战第四局：井山裕太成为第一位同时拥有日本全部七大头衔的棋手。"),
    ("Meijin/Title/Mei-2017-5.sgf", "Meijin title match, game 5: Iyama Yuta wins back the Meijin and holds all seven titles for the second time.", "名人战第五局：井山裕太夺回名人，第二次同时拥有全部七大头衔。"),
    ("Bailing/04/F1.sgf", "Bailing Cup final, game 1: Ke Jie against the rising Shin Jinseo.", "百灵杯决赛第一局：柯洁对新星申真谞。"),
    ("Bailing/04/F2.sgf", "Bailing Cup final, game 2: Ke Jie beats Shin Jinseo to win the title.", "百灵杯决赛第二局：柯洁战胜申真谞夺冠。"),
    ("LG/24/F1.sgf", "LG Cup final, game 1: Shin Jinseo beats Park Junghwan.", "LG 杯决赛第一局：申真谞战胜朴廷桓。"),
    ("LG/24/F2.sgf", "LG Cup final, game 2: Shin Jinseo wins his first major world title.", "LG 杯决赛第二局：申真谞赢得他的第一个世界大赛冠军。"),
    ("Samsung/25/F1.sgf", "Samsung Cup final, game 1: Ke Jie beats Shin Jinseo.", "三星杯决赛第一局：柯洁战胜申真谞。"),
    ("Samsung/25/F2.sgf", "Samsung Cup final, game 2: Ke Jie wins the title by half a point.", "三星杯决赛第二局：柯洁半目夺冠。"),
    ("Chunlan/13/F1.sgf", "Chunlan Cup final, game 1: Shin Jinseo beats Tang Weixing by half a point.", "春兰杯决赛第一局：申真谞半目战胜唐韦星。"),
    ("LG/26/22.sgf", "LG Cup knockout game: Shin Jinseo beats Ke Jie.", "LG 杯淘汰赛：申真谞战胜柯洁。"),
    ("Samsung/26/F3.sgf", "Samsung Cup final, deciding game: Park Junghwan beats Shin Jinseo.", "三星杯决赛决胜局：朴廷桓战胜申真谞。"),
    ("LG/26/F2.sgf", "LG Cup final, game 2: Shin Jinseo wins against Yang Dingxin.", "LG 杯决赛第二局：申真谞战胜杨鼎新。"),
    ("Samsung/27/F1.sgf", "Samsung Cup final, game 1: Choi Jeong, the first woman to reach a final of this cup, against Shin Jinseo.", "三星杯决赛第一局：第一位闯进三星杯决赛的女棋手崔精对申真谞。"),
    ("Samsung/27/F2.sgf", "Samsung Cup final, game 2: Shin Jinseo wins the title against Choi Jeong.", "三星杯决赛第二局：申真谞战胜崔精夺冠。"),
    ("Ing/09/31.sgf", "Ing Cup final, game 1: Shin Jinseo against Xie Ke.", "应氏杯决赛第一局：申真谞对谢科。"),
    ("LG/28/F2.sgf", "LG Cup final, game 2: Shin Jinseo wins against Byun Sangil.", "LG 杯决赛第二局：申真谞战胜卞相壹。"),
    ("Ing/10/20.sgf", "Ing Cup final, game 3: Ichiriki Ryo wins the title, a rare world title for Japan.", "应氏杯决赛第三局：一力辽夺冠，这是日本难得的世界冠军。"),
    ("LG/29/F1.sgf", "LG Cup final, game 1: Ke Jie beats Byun Sangil. The final later became famous for a dispute over the rule on captured stones.", "LG 杯决赛第一局：柯洁战胜卞相壹。这次决赛后来因为一场关于提子规则的争议而广为人知。"),
    ("Samsung/29/F3.sgf", "Samsung Cup final, deciding game: Ding Hao against Dang Yifei.", "三星杯决赛决胜局：丁浩对党毅飞。"),
    ("LG/30/F3.sgf", "LG Cup final, deciding game: Shin Minjun against Ichiriki Ryo.", "LG 杯决赛决胜局：申旻埈对一力辽。"),
]


def property_value(sgf: str, name: str) -> str:
    match = re.search(rf"(?<![A-Z]){name}\[((?:[^\]\\]|\\.)*)\]", sgf)
    return match.group(1).replace("\\]", "]").strip() if match else ""


def main_line(sgf: str) -> list:
    """The moves of the main line: [x, y] for a stone, None for a pass."""
    sgf = re.sub(r"C\[(?:[^\]\\]|\\.)*\]", "", sgf)  # comments may contain anything, even "("
    # Variations start with "(" inside the game; the main line is everything before the first one.
    body = sgf[sgf.index(";", sgf.index(";") + 1):] if sgf.count(";") > 1 else ""
    end = body.find("(")
    if end == -1:
        end = len(body)
    moves = []
    for _, point in re.findall(r";\s*([BW])\[([a-s]{0,2}|tt)\]", body[:end]):
        moves.append(None if point in ("", "tt") else [ord(point[0]) - 97, ord(point[1]) - 97])
    return moves


def game_record(path: Path, game_id: str, story: str, story_zh: str) -> dict:
    sgf = path.read_text(encoding="utf-8", errors="replace")
    if property_value(sgf, "SZ") not in ("", "19") or property_value(sgf, "HA") not in ("", "0", "1"):
        raise ValueError(f"{path} is not an even game on 19x19")
    if "AB[" in sgf or "AW[" in sgf:
        raise ValueError(f"{path} starts with setup stones")
    moves = main_line(sgf)
    replay([tuple(m) if m else None for m in moves])  # every move must be legal
    return {
        "id": game_id,
        "black": property_value(sgf, "PB"),
        "white": property_value(sgf, "PW"),
        "black_rank": property_value(sgf, "BR"),
        "white_rank": property_value(sgf, "WR"),
        "event": property_value(sgf, "EV") or property_value(sgf, "GN"),
        "round": property_value(sgf, "RO"),
        "date": property_value(sgf, "DT"),
        "komi": property_value(sgf, "KM"),
        "result": property_value(sgf, "RE"),
        "story": story,
        "story_zh": story_zh,
        "source": "https://homepages.cwi.nl/~aeb/go/games/",
        "moves": moves,
    }


def main():
    folder = Path(sys.argv[1])
    games = [
        game_record(folder / name, name.removesuffix(".sgf").replace("/", "-").lower(), story, story_zh)
        for name, story, story_zh in CHOSEN
    ]
    if len({game["id"] for game in games}) != len(games):
        raise ValueError("two chosen games have the same id")
    OUTPUT.write_text(json.dumps(games, ensure_ascii=False, indent=1))
    print(f"Saved {len(games)} games to {OUTPUT}")


if __name__ == "__main__":
    main()
