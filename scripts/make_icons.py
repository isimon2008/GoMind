"""Draws GoMind's home-screen icons: the red "G" seal from the top bar on the site's cream paper.

iPhones and Android phones need PNG pictures, so the icon is drawn once in a headless Chrome and saved
at each size. Run it again after changing ICON_HTML:

    .venv/bin/python scripts/make_icons.py
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

ICONS = Path(__file__).resolve().parent.parent / "gomind" / "static" / "icons"
SIZES = {"apple-touch-icon.png": 180, "icon-192.png": 192, "icon-512.png": 512}

# The seal fills about 64% of the square, so Android's round "maskable" crop never cuts it.
ICON_HTML = """
<html><body style="margin:0">
<div style="width:512px;height:512px;display:grid;place-items:center;
            background:radial-gradient(circle at 30% 20%, #fbf8f1, #efe7d6)">
  <div style="width:328px;height:328px;display:grid;place-items:center;border-radius:40px;
              background:#b8372b;transform:rotate(-4deg);box-shadow:0 10px 24px rgba(60,20,10,0.25)">
    <span style="color:#fff;font:bold 236px/1 'Iowan Old Style', Georgia, serif;margin-top:-12px">G</span>
  </div>
</div>
</body></html>
"""


def main() -> None:
    ICONS.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for name, size in SIZES.items():
            page = browser.new_page(viewport={"width": 512, "height": 512}, device_scale_factor=size / 512)
            page.set_content(ICON_HTML)
            page.screenshot(path=ICONS / name)
            page.close()
        browser.close()
    print(f"Saved {', '.join(SIZES)} in {ICONS}")


if __name__ == "__main__":
    main()
