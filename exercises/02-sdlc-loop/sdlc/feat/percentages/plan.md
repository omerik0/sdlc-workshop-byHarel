# Plan: Percentages and a winner

Spec: [spec.md](spec.md)

## Approach

Follow the conventions in `CLAUDE.md`: every rule lives in `poll/core.py` as a pure function
over plain data, tested first in `tests/test_core.py`; `app.py` only draws what `poll.core`
returns.

- **`poll/core.py`** gets a `Result` TypedDict (`option`, `votes`, `percent`, `leads`) and a
  `results(poll) -> list[Result]` function, in creation order, built on the existing `tally`
  and `total_votes`.
  - `percent` is cut down to one decimal, so the shares never add up to more than 100%
    (spec #13). Built first with `decimal.Decimal` and `ROUND_DOWN`; after review finding #2
    it is integer floor division, `(votes * 1000 // total) / 10`, which is exact like Decimal
    but doesn't depend on the global decimal context. Not float maths, which would turn
    29/50 into 57.9.
  - `leads` is true when the option has the most votes and that number is above zero. It
    compares votes, not rounded percentages, which is what makes spec criterion 7 hold.
  - A small `result_label(result) -> str` builds the text above each bar (`42.8%`, or
    `42.8% 🏆`), so the 🏆 rule is unit-tested in core and the view stays free of rules.
- **`app.py`** replaces `st.bar_chart` with an Altair chart (Altair ships with Streamlit, no
  new dependency): bars with `y` = votes and `x` = option in creation order, plus a text layer
  that writes `result_label` above each bar. The "X votes so far" caption is unchanged.
- **`tests/test_app.py`** gets one wiring check: after a vote, the rendered chart carries the
  labels that `poll.core` produced.

Each task leaves the app working and both checks green.

## Tasks

### Task 1: Each option's percentage, computed in core

- Acceptance criteria: spec #1 (3/2/2 → 42.8, 28.5, 28.5), #2 (1 and 15 of 16 → 6.2, 93.7),
  #13 (1/1/4 → 16.6, 16.6, 66.6, never above 100),
  #3 (1/1/1 → 33.3 each, total 99.9 left alone), #4 percent half (zero votes → 0.0 for all,
  no division error), #9 (creation order), #10 (input poll unchanged).
- Test that proves it: new tests in `tests/test_core.py`, written first and seen failing:
  `test_results_give_each_option_its_share_of_the_vote`,
  `test_results_round_down_never_up`,
  `test_results_never_add_up_to_more_than_100`,
  `test_results_do_not_force_the_total_to_100`,
  `test_results_show_zero_percent_when_nobody_voted`,
  `test_results_keep_the_order_options_were_created_in`,
  `test_results_leave_the_poll_unchanged`.
- Files: `poll/core.py`, `tests/test_core.py`.
- Size: S.

### Task 2: Percentage labels above the bars

- Acceptance criteria: spec #11, percentage half: the chart's Y axis is the vote count and
  each bar shows its percentage with one decimal (`42.8%`). Bars stay in creation order.
- Test that proves it: `test_result_label_shows_one_decimal_and_a_percent_sign` in
  `tests/test_core.py`; in `tests/test_app.py`, `test_chart_labels_show_each_options_share`
  (vote, then the rendered chart's data holds `0.0%` and `100.0%`). Manual check in the
  browser preview that the labels sit above the bars.
- Files: `poll/core.py`, `tests/test_core.py`, `app.py`, `tests/test_app.py`.
- Size: M. Goes second because it carries the main unknown (Altair inside `AppTest`): if
  that breaks, we find out before the 🏆 work depends on it.

### Task 3: The leader gets a 🏆

- Acceptance criteria: spec #4 trophy half (zero votes → nobody leads), #5 (single leader),
  #6 (tie on most votes → all lead), #7 (3,000 votes, 1,001 / 1,000 / 999 → all 33.3%,
  only the 1,001 leads), #8 (an option with 0 votes in a voted poll doesn't lead), #11 trophy half
  (`42.8% 🏆` on every leader's label).
- Test that proves it: in `tests/test_core.py`, written first:
  `test_the_option_with_most_votes_leads`,
  `test_every_option_tied_on_most_votes_leads`,
  `test_nobody_leads_when_nobody_voted`,
  `test_the_leader_is_decided_by_votes_not_by_the_rounded_percent`,
  `test_an_option_with_no_votes_does_not_lead`,
  `test_result_label_adds_a_trophy_for_a_leader`.
  Extend the Task 2 app check to expect the 🏆 on the leading bar. Manual check in the
  browser: a tie shows two trophies, an empty poll shows none.
- Files: `poll/core.py`, `tests/test_core.py`, `tests/test_app.py` (and `app.py` only if the
  label wiring needs it).
- Size: S–M.

### Checkpoint: after Task 3

- Full suite and lint green: `uv run python -m pytest -q` and `uv run python -m ruff check .`
- In the browser: an empty poll, a clear leader, and a tie all look as the spec says.
- Every spec success criterion (1–13) maps to a named test above.

## Risks

- **Reading an Altair chart in `AppTest`.** The chart's data may not be easy to inspect from
  the test API. We'd notice in Task 2 when the wiring test can't find the labels. Fallback:
  assert on the chart's Vega-Lite spec JSON, and lean on the core tests for the label rules.
- **Rounding with floats.** Float maths can land just under a decimal (57.9999…) and round
  down to the wrong tenth. Mitigated by exact integer maths and exact-value tests.
- **The 🏆 not rendering in the chart.** Vega draws text with the browser's fonts; emoji
  should work, but only a look in the browser proves it. Checked manually in Tasks 2 and 3.
- **Labels clipped at the top of the tallest bar.** We'd see it in the browser; fix by
  padding the Y scale.

## SDLC command coverage

- [x] /sdlc:spec: approved 2026-12-16 after 6 questions
- [x] /sdlc:plan: 3 tasks
- [x] /sdlc:build: 3 of 3 tasks, one commit each (plus the round-down fix)
- [x] /sdlc:test: 13 criteria + 8 edge cases mapped, 4 gaps closed (+2 optional tests), each new guard proven by a mutation
- [x] /sdlc:review: 7 findings (6 from the reviewer, 1 from the user): 6 fixed, 1 won't fix, 0 rejected
- [x] /sdlc:code-simplify: 1 small simplification (redundant axis title), no behavior change, no test edited

## Test evidence

- 2026-12-16 19:59 · task 1 RED · `uv run python -m pytest tests/test_core.py -q` → collection error: cannot import name 'results' from poll.core (expected: results() does not exist yet)
- 2026-12-16 19:59 · task 1 GREEN · `uv run python -m pytest -q && uv run python -m ruff check .` → 23 passed, lint clean
- 2026-12-16 20:04 · task 1 (round down) RED · `uv run python -m pytest tests/test_core.py -q` → 3 failed, 15 passed (expected: code still rounds to the nearest, e.g. [16.7, 16.7, 66.7] instead of [16.6, 16.6, 66.6])
- 2026-12-16 20:05 · task 1 (round down) GREEN · `uv run python -m pytest -q && uv run python -m ruff check .` → 24 passed, lint clean
- 2026-12-16 20:07 · task 2 RED · `uv run python -m pytest -q` → collection error: cannot import name 'result_label' (expected); `uv run python -m pytest tests/test_app.py -q` → 1 failed, 2 passed: KeyError 'Label', today's chart has no labels (expected)
- 2026-12-16 20:08 · task 2 GREEN · `uv run python -m pytest -q && uv run python -m ruff check .` → 26 passed, lint clean
- 2026-12-16 20:08 · task 2 manual · browser preview, poll Pizza 3 / Sushi 2 / Salad 2 → labels 42.8% / 28.5% / 28.5% above the bars. First look found dark labels on the dark theme, the top label touching the edge and rotated option names; fixed (theme-aware label colour, 20% Y headroom, labelAngle 0), suite re-run → 26 passed, lint clean
- 2026-12-16 20:14 · task 3 RED · `uv run python -m pytest -q` → 7 failed, 25 passed (expected: KeyError 'leads' in 5 core tests, no 🏆 in the label test and the app chart test)
- 2026-12-16 20:16 · task 3 GREEN · `uv run python -m pytest -q && uv run python -m ruff check .` → 32 passed, lint clean. The Task 2 label test now expects `60.0% 🏆` for its leading option (spec #11), not `60.0%`
- 2026-12-16 20:16 · task 3 manual · browser preview: clear leader → `60.0% 🏆` on Pizza only; tie Pizza 6 / Sushi 6 / Salad 2 → `42.8% 🏆`, `42.8% 🏆`, `14.2%`; new poll → `0.0%` on every bar, no 🏆
- 2026-12-16 20:16 · checkpoint · spec criteria → tests: #1 give_each_option_its_share · #2 round_down_never_up · #3 do_not_force_the_total_to_100 · #4 show_zero_percent_when_nobody_voted + nobody_leads_when_nobody_voted · #5 option_with_most_votes_leads · #6 every_option_tied_on_most_votes_leads · #7 leader_is_decided_by_votes_not_by_the_rounded_percent · #8 option_with_no_votes_does_not_lead · #9 keep_the_order_options_were_created_in · #10 leave_the_poll_unchanged · #11 result_label_shows_one_decimal… + result_label_adds_a_trophy… + chart_labels_show_each_options_share (Y axis = votes checked in the browser) · #12 full suite + ruff · #13 never_add_up_to_more_than_100
- 2026-12-16 20:20 · /sdlc:test gap pass · test-engineer agent mapped 13 criteria + 8 edge cases: gaps in #11 (Y axis only checked by eye), #9 in the chart (bar order unguarded), #4 on screen (chart before the first vote untested), rounding (no guard against float maths). Added `test_chart_plots_votes_up_and_labels_each_bar_in_creation_order`, `test_chart_shows_zero_percent_before_anyone_votes`, `test_results_keep_an_exact_share_as_is`, plus optional `test_every_option_leads_when_all_are_tied`, `test_result_label_has_no_trophy_when_nobody_voted`, `test_result_labels_for_shares_cut_down` → all pass on the current code
- 2026-12-16 20:20 · /sdlc:test mutation check · float maths in `_percent` → 1 failed (`test_results_keep_an_exact_share_as_is`: [57.9, 42.0] != [58.0, 42.0]); `sort=None` removed from the chart → 1 failed (`test_chart_plots_votes_up_and_labels_each_bar_in_creation_order`); code restored with `git checkout`
- 2026-12-16 20:20 · /sdlc:test · `uv run python -m pytest -q && uv run python -m ruff check .` → 38 passed, lint clean. Noted for /sdlc:review: `use_container_width` in app.py logs a Streamlit deprecation warning (removal announced after 2025-12-31)
- 2026-12-16 20:31 · /sdlc:review fixes · `uv run python -m pytest -q && uv run python -m ruff check .` → 38 passed, lint clean after each of the 6 fix commits (da4ba9e, 3a6ce51, 3d1ea40, eb35aa3, 00b1704, d5fc5de)
- 2026-12-16 20:32 · Y axis starts at 0 (user request) · added `test_chart_vote_axis_starts_at_zero_with_room_above_the_tallest_bar` → passes; mutation: axis domain starting at -1 → 1 failed (that test only), restored with `git checkout`; `uv run python -m pytest -q && uv run python -m ruff check .` → 39 passed, lint clean
- 2026-12-16 20:36 · /sdlc:code-simplify · started green (39 passed); dropped the redundant `title="Votes"` on the Y axis (Vega-Lite titles it from the field name; browser shows "Y-axis titled 'Votes' … from 0"); `uv run python -m pytest -q && uv run python -m ruff check .` → 39 passed, lint clean. Considered and kept: the repeated chart-spec parsing in two app tests (DAMP tests read better self-contained), `pd.DataFrame(rows)` (inline Altair values would change how the chart ships its data and what the wiring tests read)
- 2026-12-16 20:37 · /sdlc:pr G4 · `uv run python -m pytest -q && uv run python -m ruff check .` → 39 passed, lint clean, after the last code change (929a9ed)
