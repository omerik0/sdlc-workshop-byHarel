# Spec: Percentages and a winner

Status: Approved (2026-12-16)

Amended 2026-12-16, approved by the user during `/sdlc:build`: percentages are rounded
*down*, so they never add up to more than 100%. Criteria 1, 2, 7 and 11 changed; 13 is new.

Clarified 2026-12-16 at the user's request after `/sdlc:review`: criterion 11 now says the
vote axis starts at 0, never below.

## Objective

Someone looking at a poll should see at a glance who is leading and by how much, not just raw
vote counts. Each bar in the results chart gets its share of the vote written above it, like
`42.8%`, and the leading option's label gets a 🏆.

## Scope

In scope:
- A pure function in `poll/core.py` that returns, per option in creation order, its votes,
  its percentage (one decimal, rounded down) and whether it leads.
- The results chart in `app.py`: Y axis stays the number of votes, and each bar carries a
  text label above it with its percentage, plus ` 🏆` for the leader(s).
- Tests first in `tests/test_core.py` for every rule below, and a wiring check in
  `tests/test_app.py`.

Out of scope:
- A separate results list or table under the chart.
- Sorting results by votes. Order stays the order options were created in.
- Forcing the percentages to add up to exactly 100%.
- Changing the "X votes so far" caption.
- New dependencies. The chart uses Altair, which ships with Streamlit.
- Every other feature in `FEATURES.md` (closing polls, multi-choice, editing options,
  one vote per person).

## Success criteria

1. Given votes Pizza 3, Sushi 2, Salad 2, when results are computed, then the percentages are
   42.8, 28.5 and 28.5: each share is cut down to one decimal, never rounded up.
2. Given one vote out of 16 (6.25%) and 15 out of 16 (93.75%), when results are computed,
   then they show 6.2% and 93.7%.
3. Given one vote each for three options, when results are computed, then each shows 33.3%,
   and the total of 99.9% is left as is.
4. Given a poll with zero votes, when results are computed, then every option shows 0.0% and
   no option leads.
5. Given one option with more votes than every other, when results are computed, then only
   that option leads.
6. Given two or more options tied on the most votes, when results are computed, then all of
   them lead.
7. Given 3,000 votes split 1,001 to Pizza, 1,000 to Sushi and 999 to Salad, when results are
   computed, then all three show 33.3% but only Pizza leads: the leader is decided by votes,
   not by the rounded percentage.
8. Given an option with zero votes in a poll that has votes, when results are computed, then
   it shows 0.0% and does not lead.
9. Results are always listed in the order the options were created, whatever the votes.
10. Computing results never changes the poll passed in.
11. Given a poll with votes, when the app renders, then the chart's Y axis is the vote count,
    starting at 0 and never below, and each bar's label is its percentage with one decimal (`42.8%`), with ` 🏆` appended for
    every leading option (`42.8% 🏆`).
12. All existing tests still pass, and `ruff check .` is clean.
13. The percentages never add up to more than 100%. Given votes 1, 1 and 4, when results are
    computed, then they show 16.6, 16.6 and 66.6 (99.8 in total), where rounding to the
    nearest would give 100.1.

## Edge cases and decisions

| Case | Decision | Why |
|---|---|---|
| Rounding | One decimal place, always rounded down (6.25 → 6.2, 42.857 → 42.8) | One decimal chosen in the grilling. Changed from rounding to the nearest during build: the user saw 6.3 + 93.8 = 100.1% in a test and would rather show a tenth less than more |
| Percentages don't sum to 100 | Never above 100; below is fine (e.g. 99.8%) | Rounding down guarantees it with one simple rule, without bending one option's number |
| Zero votes | 0.0% for every option, no 🏆 | There is no winner before anyone votes; the screen looks the same before and after the first vote |
| Tie on most votes | Every tied option gets 🏆 | Equal votes give exactly equal percentages, so nothing can break the tie fairly |
| Same rounded %, different votes | The option with more votes leads alone | The user's rule: decide on the exact share; equal exact shares mean equal votes |
| Result order | Creation order | Bars don't jump around on every vote; the 🏆 already marks the leader |
| Where the 🏆 goes | Next to the percentage above the leader's bar | Everything about an option sits in one place |
| Y axis | Number of votes, starting at 0 | Unchanged from today; percentages live in the labels. Votes can't be negative, so the axis never goes below 0 |

## Open questions

- None.

## Decisions

- No ADR: no decision here has a trade-off worth recording beyond the table above.
