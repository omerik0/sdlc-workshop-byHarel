"""Poll logic as plain functions over plain data.

Nothing here touches files or Streamlit. That's what makes it easy to test: every
function takes a poll and returns a value or a new poll.
"""

from __future__ import annotations

from decimal import ROUND_DOWN, Decimal
from typing import TypedDict


class Poll(TypedDict):
    question: str
    options: list[str]
    votes: dict[str, int]


class Result(TypedDict):
    option: str
    votes: int
    percent: float


def create_poll(question: str, options: list[str]) -> Poll:
    """Return a new poll with zero votes. Surrounding whitespace and blank options are dropped."""
    question = question.strip()
    cleaned = [option.strip() for option in options if option.strip()]
    if not question:
        raise ValueError("A poll needs a question.")
    if len(cleaned) < 2:
        raise ValueError("A poll needs at least two options.")
    if len(set(cleaned)) != len(cleaned):
        raise ValueError("Options must be unique.")
    return {"question": question, "options": cleaned, "votes": {option: 0 for option in cleaned}}


def vote(poll: Poll, option: str) -> Poll:
    """Return a copy of the poll with one more vote for `option`."""
    if option not in poll["votes"]:
        raise ValueError(f"Unknown option: {option!r}")
    votes = {**poll["votes"], option: poll["votes"][option] + 1}
    return {**poll, "votes": votes}


def tally(poll: Poll) -> list[tuple[str, int]]:
    """Vote counts per option, in the order the options were created."""
    return [(option, poll["votes"][option]) for option in poll["options"]]


def total_votes(poll: Poll) -> int:
    return sum(poll["votes"].values())


def results(poll: Poll) -> list[Result]:
    """Each option's votes and share of the vote, in the order the options were created.

    The share is a percentage cut down to one decimal (6.25 -> 6.2, 42.857 -> 42.8), never
    rounded up, so the shares never add up to more than 100. With no votes yet, every option
    is at 0.0.
    """
    total = total_votes(poll)
    return [
        {"option": option, "votes": votes, "percent": _percent(votes, total)}
        for option, votes in tally(poll)
    ]


def _percent(votes: int, total: int) -> float:
    if total == 0:
        return 0.0
    share = Decimal(votes * 100) / Decimal(total)
    return float(share.quantize(Decimal("0.1"), rounding=ROUND_DOWN))


def result_label(result: Result) -> str:
    """The text drawn above an option's bar: its share with one decimal, like `42.8%`."""
    return f"{result['percent']:.1f}%"
