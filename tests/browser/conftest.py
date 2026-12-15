"""Browser interaction tests: a real Chrome, with no window, clicks through GoMind like a person.

They start their own copy of the app on a spare port with a throwaway database, so they never
touch the real accounts or the server Lingxi is running. Run them with:

    .venv/bin/python -m pytest -m browser
"""

import itertools
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # a clone that only installed requirements.txt can still run the other tests
    sync_playwright = None

PROJECT = Path(__file__).resolve().parents[2]
ALL_TOURS = ["menu", "course", "problems", "joseki", "ai", "friends", "pros"]


def pytest_collection_modifyitems(items):
    for item in items:
        if Path(item.fspath).is_relative_to(Path(__file__).parent):
            item.add_marker(pytest.mark.browser)


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def start_server(tmp_path_factory, stand_in_ai):
    """Start a GoMind server on a spare port with a throwaway database, and return it and its address."""
    port = free_port()
    environment = {**os.environ, "GOMIND_DATABASE": str(tmp_path_factory.mktemp("db") / "test.db")}
    if stand_in_ai:
        environment["GOMIND_STAND_IN_AI"] = "1"  # the AI answers at once instead of asking KataGo
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "gomind.main:app", "--port", str(port)],
        cwd=PROJECT, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    address = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(address, timeout=1)
            break
        except OSError:
            time.sleep(0.1)
    else:
        server.kill()
        pytest.fail("The test server did not start.")
    return server, address


@pytest.fixture(scope="session")
def site(tmp_path_factory):
    """The address of a fresh GoMind server whose AI is the quick stand-in, stopped when the tests finish."""
    server, address = start_server(tmp_path_factory, stand_in_ai=True)
    yield address
    server.terminate()
    server.wait()


@pytest.fixture(scope="session")
def katago_site(tmp_path_factory):
    """A second test server whose AI is the real KataGo; tests using it are skipped where KataGo is missing."""
    from gomind.engine import ENGINE

    if not ENGINE.available():
        pytest.skip("KataGo is not installed on this computer.")
    server, address = start_server(tmp_path_factory, stand_in_ai=False)
    yield address
    server.terminate()
    server.wait()


@pytest.fixture(scope="session")
def chrome():
    if sync_playwright is None:
        pytest.skip("Browser tests need: .venv/bin/pip install -r requirements-dev.txt")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        yield browser
        browser.close()


def open_page(chrome, site, width=1280, height=900, fake_clock=False, language="en"):
    """A new visitor (empty browser storage) who has already seen the robot tours."""
    context = chrome.new_context(viewport={"width": width, "height": height}, locale="en-US")
    context.add_init_script(
        f"if (!localStorage.getItem('gomind.toursSeen')) localStorage.setItem('gomind.toursSeen', '{json.dumps(ALL_TOURS)}');"
        f"if (!localStorage.getItem('gomind.language')) localStorage.setItem('gomind.language', '{language}');"
    )
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.errors = errors
    if fake_clock:
        page.clock.install()
    page.goto(site)
    return page


def visit(chrome, site, **options):
    """Open a page for one test, then fail the test if the page had any JavaScript error."""
    page = open_page(chrome, site, **options)
    yield page
    assert page.errors == [], f"JavaScript errors: {page.errors}"
    page.context.close()


@pytest.fixture
def page(chrome, site):
    yield from visit(chrome, site)


@pytest.fixture
def phone_page(chrome, site):
    yield from visit(chrome, site, width=375, height=812)


@pytest.fixture
def clock_page(chrome, site):
    """A page whose timers only move when the test moves them, so nothing waits 15 real seconds."""
    yield from visit(chrome, site, fake_clock=True)


@pytest.fixture
def chinese_page(chrome, site):
    yield from visit(chrome, site, language="zh")


@pytest.fixture
def chinese_clock_page(chrome, site):
    yield from visit(chrome, site, fake_clock=True, language="zh")


@pytest.fixture
def fresh_page(chrome, site):
    """A second visitor with nothing stored, like the same player on another computer."""
    yield from visit(chrome, site)


@pytest.fixture
def katago_page(chrome, katago_site):
    yield from visit(chrome, katago_site)


ACCOUNT_NUMBERS = itertools.count(1)


@pytest.fixture
def username():
    """A fresh username for a throwaway account on the test server."""
    return f"tester_{next(ACCOUNT_NUMBERS)}_{os.getpid() % 10_000}"
