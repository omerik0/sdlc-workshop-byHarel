"""A smoke test of the Streamlit view. Logic is tested in test_core.py; this only checks
that the UI is wired to it."""

import json
from pathlib import Path

import pyarrow as pa
import pytest
from streamlit.testing.v1 import AppTest

from poll import store

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture(autouse=True)
def poll_file(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DEFAULT_PATH", tmp_path / "poll.json")


def run_app():
    return AppTest.from_file(APP, default_timeout=30).run()


def test_create_a_poll_then_vote():
    app = run_app()
    app.text_input[0].input("Lunch?")
    app.text_area[0].input("Pizza\nSushi")
    app.button[0].click().run()

    assert app.subheader[0].value == "Lunch?"

    app.radio[0].set_value("Sushi")
    app.button[0].click().run()

    assert store.load()["votes"] == {"Pizza": 0, "Sushi": 1}
    assert "1 votes so far" in app.caption[0].value


def test_invalid_poll_shows_an_error():
    app = run_app()
    app.text_input[0].input("Lunch?")
    app.text_area[0].input("Pizza")
    app.button[0].click().run()

    assert "two options" in app.error[0].value
    assert store.load() is None


def chart_data(app):
    """The rows behind the results chart: one per bar, with the text drawn above it.

    This decodes Streamlit's internal chart message, not a public test API: if it breaks
    after a Streamlit upgrade while the app still works, look here first.
    """
    chart = app.get("vega_lite_chart")[0].proto
    return pa.ipc.open_stream(chart.datasets[0].data.data).read_all().to_pylist()


def create_poll_in(app, options):
    app.text_input[0].input("Lunch?")
    app.text_area[0].input(options)
    app.button[0].click().run()


def test_chart_labels_show_each_options_share():
    app = run_app()
    create_poll_in(app, "Pizza\nSushi")

    app.radio[0].set_value("Sushi")
    app.button[0].click().run()

    assert [(row["Option"], row["Votes"], row["Label"]) for row in chart_data(app)] == [
        ("Pizza", 0, "0.0%"),
        ("Sushi", 1, "100.0% 🏆"),
    ]


def test_chart_shows_zero_percent_before_anyone_votes():
    app = run_app()
    create_poll_in(app, "Pizza\nSushi")

    assert not app.exception
    assert [(row["Option"], row["Votes"], row["Label"]) for row in chart_data(app)] == [
        ("Pizza", 0, "0.0%"),
        ("Sushi", 0, "0.0%"),
    ]


def test_chart_plots_votes_up_and_labels_each_bar_in_creation_order():
    app = run_app()
    create_poll_in(app, "Sushi\nPizza")  # not alphabetical, so a sorted chart would show

    layers = json.loads(app.get("vega_lite_chart")[0].proto.spec)["layer"]
    text_layers = [layer for layer in layers if layer["mark"]["type"] == "text"]

    assert all(layer["encoding"]["y"]["field"] == "Votes" for layer in layers)
    assert all(layer["encoding"]["x"]["sort"] is None for layer in layers)
    assert [layer["encoding"]["text"]["field"] for layer in text_layers] == ["Label"]
    assert [row["Option"] for row in chart_data(app)] == ["Sushi", "Pizza"]


def test_chart_vote_axis_starts_at_zero_with_room_above_the_tallest_bar():
    app = run_app()
    create_poll_in(app, "Pizza\nSushi")
    app.radio[0].set_value("Sushi")
    app.button[0].click().run()

    layers = json.loads(app.get("vega_lite_chart")[0].proto.spec)["layer"]
    domains = [layer["encoding"]["y"]["scale"]["domain"] for layer in layers]

    assert all(bottom == 0 for bottom, _ in domains)
    assert all(top > 1 for _, top in domains)  # Sushi's 1 vote isn't drawn at the very top
