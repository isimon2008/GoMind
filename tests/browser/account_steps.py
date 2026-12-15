"""Signing up, in, and out the way a person does, on the test server's throwaway database."""

from playwright.sync_api import expect

PASSWORD = "corner-3-3"  # a test value for the test database only
ALL_TOURS = ["menu", "course", "problems", "joseki", "ai", "friends", "pros"]


def submit_account_form(page, form, username, password=PASSWORD):
    page.click("#account-button")
    expect(page.locator("#account-screen")).to_be_visible()
    page.fill(f"#{form} input[name='username']", username)
    page.fill(f"#{form} input[name='password']", password)
    page.click(f"#{form} button[type='submit']")


def skip_tours_for_this_account(page):
    """A new account sees every page tour once; tests that are about something else mark them seen first."""
    origin = "/".join(page.url.split("/")[:3])
    page.request.post(f"{origin}/api/progress", data={"tours": ALL_TOURS})
    page.evaluate(f"accountTours = new Set({ALL_TOURS})")


def register(page, username, rank="9k", rank_name="9 kyu", tours=False):
    """Create the account, then choose a rank on the screen a new account is sent to."""
    submit_account_form(page, "register-form", username)
    expect(page.locator("#account-feedback")).to_have_text(
        f"Welcome, {username}! Your progress will be saved from now on.")
    if not tours:
        skip_tours_for_this_account(page)
    expect(page.locator("#welcome-screen")).to_be_visible()  # a new account is first asked if it is new to Go
    page.click("#experienced-player-button")
    expect(page.locator("#rank-screen")).to_be_visible()
    page.get_by_role("button", name=rank_name, exact=True).click()
    expect(page.locator("#level-screen")).to_be_visible()
    expect(page.locator(f"#level-buttons .level-card[data-level='{rank}']")).to_be_attached()


def log_in(page, username):
    submit_account_form(page, "login-form", username)
    expect(page.locator("#account-feedback")).to_have_text(
        f"Welcome, {username}! Your progress will be saved from now on.")
    expect(page.locator("#menu-screen")).to_be_visible()  # an account with a rank goes to the menu
    expect(page.locator("#profile-button")).to_be_visible()


def log_out(page):
    page.click("#profile-button")
    page.click("#logout-button")
    expect(page.locator("#account-button")).to_be_visible()
    expect(page.locator("#profile-button")).to_be_hidden()
