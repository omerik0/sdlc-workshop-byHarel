# Review: Percentages and a winner

Reviewer: `code-reviewer` agent in a fresh context, 2026-12-16, on the branch diff against
`main` plus `spec.md` and `plan.md`. Verdict: approve, no Critical findings. All 13 spec
criteria implemented as written and mapped to tests; nothing outside the spec's scope changed.
Checks at review time: `uv run python -m pytest -q` → 38 passed, `uv run python -m ruff check .`
→ clean.

Each finding below was re-checked against the code before being presented.

| # | Severity | Axis | Location | Finding | Fix | Status |
|---|---|---|---|---|---|---|
| 1 | Important | Correctness | `app.py:54` | `use_container_width=True` logs a Streamlit deprecation warning; its announced removal date (2025-12-31) has passed, so a Streamlit upgrade could break the chart call. Confirmed: the warning appears in the test run. | Drop the argument (`width` defaults to stretching in 1.65), or pass `width="stretch"`. | fixed (`da4ba9e`): argument dropped, warning gone |
| 2 | Suggestion | Correctness / Architecture | `poll/core.py:84-85` | `_percent` depends on the global `decimal` context, hidden state in a function meant to be pure. Confirmed: with `decimal.getcontext().prec = 3`, `_percent(2, 3)` gives 66.7 and `_percent(1001, 3000)` gives 33.4, rounding up and breaking spec #13. | Integer floor division, no Decimal: `(votes * 1000 // total) / 10`. Confirmed identical to the current results on 100k random pairs (totals up to 10^7). | fixed (`3a6ce51`): `(votes * 1000 // total) / 10`, no Decimal |
| 3 | Suggestion | Correctness | `app.py:52` | `st.context.theme.type` may be wrong while the theme changes (Streamlit's own docstring says so), giving dark labels on a dark background for a moment. | Check in the browser whether the chart theme colours text without help; if so, drop the lookup, otherwise keep it with a comment. | fixed (`3d1ea40`): checked in the browser, without a colour the labels are black and unreadable on the dark theme, so the lookup stays, with a comment on the caveat |
| 4 | Suggestion | Architecture | `pyproject.toml:12`, `app.py:3,52` | The app now uses `st.context.theme`, which `streamlit>=1.30` doesn't guarantee (`st.context` itself is newer than 1.30). The lockfile pins 1.65, so it doesn't bite today. | Raise the floor to the first Streamlit version with `st.context.theme` (reviewer: 1.46). | fixed (`eb35aa3`): `streamlit>=1.46`; checked 1.45.1 lacks `st.context.theme`, 1.46.0 has it |
| 5 | Suggestion | Readability | `tests/test_app.py:50-53` | `chart_data` decodes Streamlit's internal chart proto with pyarrow; not a public test API (risk already accepted in the plan). | Say so in the helper's docstring, so a future failure points at a Streamlit upgrade. | fixed (`00b1704`) |
| 6 | Suggestion | Readability | `tests/test_app.py:56-60`, `70-73` | `test_chart_labels_show_each_options_share` repeats the poll-creation lines that `create_poll_in` (defined just below) wraps. | Move `create_poll_in` up and use it in both tests. | fixed (`d5fc5de`) |
| 7 | Important | Correctness | `poll/store.py` (`load`), `poll/core.py` (`results`) | Raised by the user during review: nothing guards against negative votes. The app can't produce them (`create_poll` starts at 0, `vote` adds 1, both tested), but `store.load` trusts `poll.json` as is. Confirmed: votes A=-2, B=5 give -66.6% and `166.6% 🏆`, breaking spec #13; the spec never says what to do with invalid data. | Either won't fix (votes only come from `vote()`, the file is local and outside this feature's scope), or validate in `store.load` and reject a file with negative votes (needs a spec amendment, touches `store.py`). | won't fix: the app can't produce negative votes (`create_poll` starts at 0, `vote` adds 1, both tested), and validating a hand-edited `poll.json` is a feature of its own (what to show for a broken file, changes to `store.py`) outside this spec. Candidate for a separate branch |

Security: no findings. Option text reaches Vega only as chart data drawn as text, not HTML; no
new inputs, secrets or dependencies.

Performance: no findings. `results` is one pass over a handful of options; the chart is
rebuilt once per rerun, as `st.bar_chart` was.
