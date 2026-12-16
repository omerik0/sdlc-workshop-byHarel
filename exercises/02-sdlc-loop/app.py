"""Streamlit view. Keep it thin: load state, call poll.core, render."""

import altair as alt
import pandas as pd
import streamlit as st

from poll import store
from poll.core import create_poll, result_label, results, total_votes, vote

st.set_page_config(page_title="Live Poll", page_icon="🗳️")
st.title("🗳️ Live Poll")

poll = store.load()

if poll is None:
    st.subheader("Create a poll")
    with st.form("create"):
        question = st.text_input("Question")
        options_text = st.text_area("Options, one per line")
        submitted = st.form_submit_button("Create poll")
    if submitted:
        try:
            store.save(create_poll(question, options_text.splitlines()))
        except ValueError as err:
            st.error(str(err))
        else:
            st.rerun()
    st.stop()

st.subheader(poll["question"])

with st.form("vote"):
    choice = st.radio("Your vote", poll["options"])
    if st.form_submit_button("Vote"):
        store.save(vote(poll, choice))
        st.rerun()

rows = [
    {"Option": r["option"], "Votes": r["votes"], "Label": result_label(r)} for r in results(poll)
]
most_votes = max(row["Votes"] for row in rows)
bars = alt.Chart(pd.DataFrame(rows)).encode(
    x=alt.X("Option", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
    # Headroom above the tallest bar, so its label isn't cut off.
    y=alt.Y(
        "Votes",
        title="Votes",
        axis=alt.Axis(tickMinStep=1),
        scale=alt.Scale(domain=[0, max(1, most_votes) * 1.2]),
    ),
)
# Vega draws text black by default, which disappears on the dark theme (checked in the
# browser). Streamlit says the theme type can be wrong for a moment while the user switches
# themes; the next rerun corrects it.
label_color = "white" if st.context.theme.type == "dark" else "black"
labels = bars.mark_text(dy=-8, fontSize=14, color=label_color).encode(text="Label")
st.altair_chart(bars.mark_bar() + labels)
st.caption(f"{total_votes(poll)} votes so far")

if st.button("Reset poll"):
    store.clear()
    st.rerun()
