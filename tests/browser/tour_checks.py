"""Walking through a robot tour the way a person does, checking each step on the screen."""

from playwright.sync_api import expect

MENU_TOUR = [
    ("Hi, I'm your Go robot! Here is today's problem at your level. Click a point twice to play. "
     "There's a new one every day.", ".daily-problem"),
    ("Want more? This opens all the problems at your level.", "#daily-more"),
    ("Everything GoMind offers is here, like the contents page of a book. Pick a line to start.", ".menu-grid"),
    ("Switch between Chinese and English here, and change the colours and text size with the gear button.", ".top-actions"),
    ("Log in to keep your progress on any computer.", "#account-button"),
    ("Stuck? Ask me anything about Go or this site here.", "#helper-button"),
    ("That's everything! Click here any time and I'll show you around again.", "#menu-tour-button"),
]
SIGNED_IN_MENU_TOUR = [
    step if step[1] != "#account-button" else ("Your profile, level and records are here.", "#profile-button")
    for step in MENU_TOUR
]
COURSE_TOUR = [
    ("This is the beginner course: 19 short lessons that teach every rule of Go, one at a time.", "#course-list-title"),
    ("This shows how many lessons you've finished. The button beside it starts the next one.",
     "#course-list-screen .problems-banner"),
    ("New to Go? Start with these four short animations. Click here to fold them away.", "#intro-section-toggle"),
    ("Each card is one lesson. A ✓ means done. You can also mark a lesson Got it or Confused, to come back to later.",
     "#course-list .lesson-row:not(.intro-row)"),
    ("Go back from here at any time.", "#course-list-home"),
    ("That's everything! Click here any time and I'll show you around again.", "#course-tour-button"),
]

SCREEN_CHECK = """(selector) => {
    const visible = (element) => element && element.getClientRects().length > 0;
    const target = [...document.querySelectorAll(selector)].find(visible);
    const box = (element) => element.getBoundingClientRect();
    const onScreen = (rect) => rect.left >= -1 && rect.top >= -1
        && rect.right <= innerWidth + 1 && rect.bottom <= innerHeight + 1;
    const tappable = (button) => {
        const rect = box(button);
        const hit = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
        return onScreen(rect) && Boolean(hit) && button.contains(hit);
    };
    const part = target && box(target);
    const spot = box(document.getElementById("tour-spotlight"));
    const controls = ["tour-next", "tour-back", "tour-skip"].map((id) => document.getElementById(id)).filter(visible);
    return {
        found: Boolean(target),
        partShowing: Boolean(part) && part.bottom > 0 && part.top < innerHeight,
        spotlightOnPart: Boolean(part) && spot.left <= part.left + 1 && spot.top <= part.top + 1
            && spot.right >= part.right - 1 && spot.bottom >= part.bottom - 1,
        cardOnScreen: onScreen(box(document.getElementById("tour-card"))),
        buttonsTappable: controls.every(tappable),
        pageScrollsSideways: document.documentElement.scrollWidth > innerWidth,
    };
}"""


def walk_tour(page, steps, check_each_step=lambda where: None):
    """Click Next through every step; each step must light up its own part, fully usable on this screen."""
    count = page.locator("#tour-count")
    for number, (text, selector) in enumerate(steps, start=1):
        where = f"step {number}"
        if text is not None:
            expect(page.locator("#tour-text")).to_have_text(text)
        expect(count).to_contain_text(f"{number}")
        expect(count).to_contain_text(f"{len(steps)}")
        good = {
            "found": True, "partShowing": True, "spotlightOnPart": True, "cardOnScreen": True,
            "buttonsTappable": True, "pageScrollsSideways": False,
        }
        for _ in range(30):  # the spotlight and the robot's card slide into place
            page.wait_for_timeout(100)
            screen = page.evaluate(SCREEN_CHECK, selector)
            if screen == good:
                break
        assert screen == good, (where, selector, screen)
        check_each_step(where)
        page.click("#tour-next")
    expect(page.locator("#tour")).not_to_be_visible()  # the last Next is Finish, which closes the tour
