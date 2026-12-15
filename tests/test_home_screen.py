"""GoMind can be added to a phone's home screen: an icon, and it opens full screen without the browser bar."""

import re
import struct

from fastapi.testclient import TestClient

from gomind.main import app

client = TestClient(app)


def png_size(url):
    """The width and height written in a PNG file's header."""
    response = client.get(url)
    assert response.status_code == 200, url
    assert response.headers["content-type"] == "image/png", url
    return struct.unpack(">II", response.content[16:24])


def test_the_page_links_the_manifest_and_the_iphone_icon():
    page = client.get("/").text
    assert re.search(r'<link rel="manifest" href="/static/manifest.webmanifest">', page)
    icon = re.search(r'<link rel="apple-touch-icon" href="([^"]+)">', page).group(1)
    assert png_size(icon) == (180, 180)  # the size iPhones use on the home screen
    assert '<meta name="apple-mobile-web-app-title" content="GoMind">' in page


def test_the_manifest_opens_gomind_full_screen_with_its_icons():
    response = client.get("/static/manifest.webmanifest")
    assert response.headers["content-type"] == "application/manifest+json"
    manifest = response.json()
    assert manifest["name"] == "GoMind"
    assert manifest["display"] == "standalone"  # no browser bar
    assert manifest["start_url"] == "/"
    sizes = {icon["sizes"] for icon in manifest["icons"]}
    assert {"192x192", "512x512"} <= sizes
    for icon in manifest["icons"]:
        width, height = png_size(icon["src"])
        assert f"{width}x{height}" == icon["sizes"]
