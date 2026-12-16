"""Poll logic as plain functions over plain data.

Nothing here touches files or Streamlit. That's what makes it easy to test: every
function takes a poll and returns a value or a new poll.
"""

from __future__ import annotations

from typing import TypedDict


class Poll(TypedDict):
    question: str
    options: list[str]
    votes: dict[str, int]


class Result(TypedDict):
    option: str
    votes: int
    percent: float
    leads: bool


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
    """Each option's votes, share of the vote and whether it leads, in creation order.

    The share is a percentage cut down to one decimal (6.25 -> 6.2, 42.857 -> 42.8), never
    rounded up, so the shares never add up to more than 100. With no votes yet, every option
    is at 0.0.

    An option leads when it has the most votes; every option tied on the most votes leads.
    The leader is decided by votes, not by the rounded share. Nobody leads before the first
    vote.
    """
    counts = tally(poll)
    total = total_votes(poll)
    most = max(votes for _, votes in counts)
    return [
        {
            "option": option,
            "votes": votes,
            "percent": _percent(votes, total),
            "leads": votes == most and votes > 0,
        }
        for option, votes in counts
    ]


def _percent(votes: int, total: int) -> float:
    if total == 0:
        return 0.0
    # Whole tenths of a percent, cut down with integer maths: exact for any vote count, and
    # free of float error and of the global decimal context.
    return (votes * 1000 // total) / 10


def result_label(result: Result) -> str:
    """The text drawn above an option's bar: its share with one decimal, like `42.8%`, and
    a trophy for a leader (`42.8% 🏆`)."""
    label = f"{result['percent']:.1f}%"
    return f"{label} 🏆" if result["leads"] else label
