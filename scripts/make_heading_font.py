"""Cuts the brush font for Chinese headings down to the Chinese characters GoMind uses.

Ma Shan Zheng (马善政楷书, SIL Open Font License 1.1) is about 6 MB with every character. GoMind only
needs the Chinese characters in its own text, so this keeps those and saves a small WOFF2 file next to
the licence. Run it again after adding Chinese text, so new characters are in the font too:

    .venv/bin/python scripts/make_heading_font.py

The test test_heading_font_has_every_chinese_character_gomind_uses says when that is needed.
"""

import re
import tempfile
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "gomind" / "static" / "fonts"
SOURCE = "https://raw.githubusercontent.com/google/fonts/main/ofl/mashanzheng/"
FONT_FILE = "MaShanZheng-Regular.ttf"
OUTPUT = FONTS / "MaShanZheng-headings.woff2"

# Chinese characters and full-width punctuation (，。？：、 and so on): the same ranges as unicode-range in style.css.
CHINESE = re.compile(r"[　-〿一-鿿＀-￯]")
TEXT_FILES = {".py", ".js", ".html", ".json", ".sgf", ".txt"}
# Rare characters Ma Shan Zheng has no brush drawing for (in the pro names 申真谞 and 申旻埈); they show in Kaiti.
NOT_IN_BRUSH_FONT = set("埈旻谞")


def chinese_characters_in_gomind() -> set[str]:
    characters = set()
    for path in (ROOT / "gomind").rglob("*"):
        if path.is_file() and path.suffix in TEXT_FILES:
            characters |= set(CHINESE.findall(path.read_text(encoding="utf-8", errors="ignore")))
    return characters


def main() -> None:
    FONTS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        full_font = Path(folder) / FONT_FILE
        urllib.request.urlretrieve(SOURCE + FONT_FILE, full_font)
        urllib.request.urlretrieve(SOURCE + "OFL.txt", FONTS / "OFL.txt")
        font = TTFont(full_font)
        options = subset.Options()
        options.flavor = "woff2"
        subsetter = subset.Subsetter(options)
        subsetter.populate(text="".join(sorted(chinese_characters_in_gomind())))
        subsetter.subset(font)
        font.flavor = "woff2"
        font.save(OUTPUT)
    print(f"Saved {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
