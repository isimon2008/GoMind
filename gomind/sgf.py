"""A small reader for SGF, the standard file format for Go games and problems."""

from dataclasses import dataclass, field


@dataclass
class Node:
    properties: dict[str, list[str]] = field(default_factory=dict)
    children: list["Node"] = field(default_factory=list)


def parse_collection(text: str) -> list[Node]:
    """Parse every game tree in an SGF file and return the root node of each."""
    parser = _Parser(text)
    roots = []
    while parser.skip_to_game_tree():
        roots.append(parser.game_tree())
    return roots


def sgf_point(value: str) -> tuple[int, int] | None:
    """Convert "pd" into (15, 3). Empty values and "tt" mean pass."""
    if len(value) != 2 or value == "tt":
        return None
    return ord(value[0]) - ord("a"), ord(value[1]) - ord("a")


class _Parser:
    def __init__(self, text: str):
        self.text = text
        self.position = 0

    def skip_to_game_tree(self) -> bool:
        """Move to the next "(" that starts a game tree; files can have "(" in plain text too."""
        while True:
            index = self.text.find("(", self.position)
            if index == -1:
                return False
            self.position = index + 1
            if self.peek() == ";":
                self.position = index
                return True

    def skip_whitespace(self) -> None:
        while self.position < len(self.text) and self.text[self.position].isspace():
            self.position += 1

    def peek(self) -> str:
        self.skip_whitespace()
        return self.text[self.position] if self.position < len(self.text) else ""

    def game_tree(self) -> Node:
        """A game tree is "(" then a sequence of nodes, then sub-trees (variations), then ")"."""
        assert self.peek() == "("
        self.position += 1
        first = current = None
        while self.peek() == ";":
            node = self.node()
            if current is None:
                first = node
            else:
                current.children.append(node)
            current = node
        while self.peek() == "(":
            current.children.append(self.game_tree())
        if self.peek() == ")":
            self.position += 1
        return first

    def node(self) -> Node:
        self.position += 1  # skip ";"
        node = Node()
        while self.peek().isalpha():
            start = self.position
            while self.text[self.position].isalpha():
                self.position += 1
            name = "".join(c for c in self.text[start:self.position] if c.isupper())
            values = []
            while self.peek() == "[":
                values.append(self.value())
            node.properties.setdefault(name, []).extend(values)
        return node

    def value(self) -> str:
        self.position += 1  # skip "["
        characters = []
        while self.text[self.position] != "]":
            if self.text[self.position] == "\\":
                self.position += 1
            characters.append(self.text[self.position])
            self.position += 1
        self.position += 1  # skip "]"
        return "".join(characters)
