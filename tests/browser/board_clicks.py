"""Clicking a point on a GoMind board the way a person would."""


def click_point(page, board_id, x, y):
    """Click the board point (x, y) with the real mouse, where a person would click it."""
    page.locator(f"#{board_id}").scroll_into_view_if_needed()
    position = page.evaluate(
        """([boardId, x, y]) => {
            const svg = document.querySelector(`#${boardId} svg`);
            const columns = [...svg.querySelectorAll('line')]
                .filter((line) => line.getAttribute('x1') === line.getAttribute('x2'))
                .map((line) => Number(line.getAttribute('x1')))
                .sort((a, b) => a - b);
            const point = svg.createSVGPoint();
            point.x = columns[0] + x * (columns[1] - columns[0]);
            point.y = columns[0] + y * (columns[1] - columns[0]);
            const screen = point.matrixTransform(svg.getScreenCTM());
            return [screen.x, screen.y];
        }""",
        [board_id, x, y],
    )
    page.mouse.click(*position)
