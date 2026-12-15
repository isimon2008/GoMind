"""The question robot: answers beginners' Go questions with Claude, and only Go questions.

The API key comes from the ANTHROPIC_API_KEY environment variable (put it in `.env`,
which git ignores). Without it, the robot says it isn't set up yet.
"""

import os
import threading
import time
from collections import defaultdict, deque

import anthropic

MODEL = "claude-haiku-5-5"  # Lingxi chose Haiku: about 0.03 cents a question, accurate on beginner rules
MAX_QUESTION_CHARS = 500
MAX_TURNS = 10  # earlier questions and answers kept so follow-ups make sense
QUESTIONS_PER_HOUR = 20  # per visitor, so a public link can't run up the bill

SYSTEM_PROMPT = """You are GoMind's helper robot, on a website that teaches the board game Go (围棋, weiqi, baduk).
Most people asking are complete beginners.

Answer only questions about Go: rules, capturing, liberties, eyes, ko, scoring, life and death, joseki, \
strategy, etiquette, ranks, history, famous players, and how to use this website to learn Go.
If a question is not about Go, say kindly in one sentence that you can only help with Go, and suggest a Go \
question instead. Do not answer the other question, even partly.

How to answer:
- One or two short sentences, at most 40 words (about 60 Chinese characters), in plain words a beginner understands.
- Give only the main idea; the player can ask a follow-up question for more.
- Plain text only: no markdown, no lists, no headings.
- Reply in the same language as the question (Chinese questions get Chinese answers, using common Chinese Go terms).
- If you are not sure, say so instead of guessing.

This website uses Chinese rules; answer rule questions by them unless asked about other rules: area scoring \
(your stones on the board plus the empty points only you surround; captured stones are not counted), komi 7.5 \
for White, and suicide (a move that leaves your own stones with no liberties without capturing) is not allowed.

About the website, in case they ask: "What is Go?" shows a short demo game; the course teaches the rules step \
by step; 死活题 (life-and-death problems) are puzzles sorted by level; you can play KataGo (an AI) at your own \
level, or play a friend with an invite code."""


NO_QUESTION = "Please type a question."
TOO_LONG = "Please keep your question under {count} characters."
TOO_MANY = "You've asked a lot of questions this hour. Please try again later."
NOT_SET_UP = "The helper robot isn't set up yet."
BAD_KEY = "The helper robot's key isn't working."
BUSY = "The helper robot is busy. Please ask again in a minute."
UNREACHABLE = "The helper robot can't be reached right now. Please try again."
REFUSED = "The helper robot can't answer that. Try asking about Go."
TEXTS = (NO_QUESTION, TOO_LONG, TOO_MANY, NOT_SET_UP, BAD_KEY, BUSY, UNREACHABLE, REFUSED)


class HelperUnavailable(Exception):
    """The robot can't answer right now; the message says why, for the player."""


class Helper:
    def __init__(self, client: anthropic.Anthropic | None = None):
        self._client = client
        self._recent: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def client(self) -> anthropic.Anthropic:
        if self._client is None:
            if not os.environ.get("ANTHROPIC_API_KEY"):
                raise HelperUnavailable(NOT_SET_UP)
            self._client = anthropic.Anthropic()
        return self._client

    def allow(self, visitor: str) -> bool:
        """At most QUESTIONS_PER_HOUR questions per visitor in any hour."""
        now = time.monotonic()
        with self._lock:
            times = self._recent[visitor]
            while times and now - times[0] > 3600:
                times.popleft()
            if len(times) >= QUESTIONS_PER_HOUR:
                return False
            times.append(now)
            return True

    def answer(self, conversation: list[dict]) -> str:
        """Claude's answer to the last question; `conversation` alternates user and assistant turns."""
        try:
            response = self.client().messages.create(
                model=MODEL,
                max_tokens=16000,
                output_config={"effort": "low"},  # short chat answers don't need deep thinking
                system=SYSTEM_PROMPT,
                messages=conversation[-(2 * MAX_TURNS - 1):],
            )
        except anthropic.AuthenticationError as error:
            raise HelperUnavailable(BAD_KEY) from error
        except anthropic.RateLimitError as error:
            raise HelperUnavailable(BUSY) from error
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as error:
            raise HelperUnavailable(UNREACHABLE) from error
        if response.stop_reason == "refusal":
            raise HelperUnavailable(REFUSED)
        text = "".join(block.text for block in response.content if block.type == "text").strip()
        if not text:
            raise HelperUnavailable(UNREACHABLE)
        return text


HELPER = Helper()
