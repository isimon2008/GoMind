"""What a person can see on a GoMind page: the menu, and text in the wrong language."""

from playwright.sync_api import expect

# Words that stay in English on the Chinese site: the site's name, the EN button, and programs' names
# (AlphaGo, and the AI opponent's name card, "KataGo AI" with its "AI" badge).
ENGLISH_NAMES = {"GoMind", "EN", "AlphaGo", "AI", "KataGo AI"}


def open_menu(page):
    page.click("#experienced-player-button")
    expect(page.locator("#menu-screen")).to_be_visible()


def visible_chinese(page):
    """Visible text with Chinese characters, except the 中文 button that switches language."""
    return page.evaluate(
        """() => {
            const found = [];
            const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
            while (walker.nextNode()) {
                const node = walker.currentNode;
                const element = node.parentElement;
                if (!/[\\u3400-\\u9fff]/.test(node.textContent)) continue;
                if (element.closest('#language-zh') || !element.checkVisibility()) continue;
                found.push(node.textContent.trim());
            }
            return found;
        }"""
    )


def leftover_english(page):
    """Visible text on the Chinese site with English words and no Chinese, apart from names.

    Board coordinates (letters drawn on the board) are not text people read, so they are skipped.
    """
    texts = page.evaluate(
        """() => {
            const found = [];
            const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
            while (walker.nextNode()) {
                const element = walker.currentNode.parentElement;
                const text = walker.currentNode.textContent.trim();
                if (!/[A-Za-z]{2,}/.test(text) || /[\\u3400-\\u9fff]/.test(text)) continue;
                if (element.closest('svg') || !element.checkVisibility()) continue;
                found.push(text);
            }
            return found;
        }"""
    )
    return [text for text in texts if text not in ENGLISH_NAMES]


def tours_seen_except(page, tour):
    others = ["menu", "course", "problems", "joseki", "ai", "friends", "pros"]
    others.remove(tour)
    page.evaluate(f"localStorage.setItem('gomind.toursSeen', JSON.stringify({others}))")
