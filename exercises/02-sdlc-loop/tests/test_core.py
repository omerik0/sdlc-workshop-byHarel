import pytest

from poll.core import create_poll, result_label, results, tally, total_votes, vote


def make_poll():
    return create_poll("Lunch?", ["Pizza", "Sushi", "Salad"])


def test_create_poll_starts_with_zero_votes():
    poll = make_poll()

    assert poll["question"] == "Lunch?"
    assert poll["options"] == ["Pizza", "Sushi", "Salad"]
    assert poll["votes"] == {"Pizza": 0, "Sushi": 0, "Salad": 0}


def test_create_poll_trims_whitespace_and_drops_blank_options():
    poll = create_poll("  Lunch?  ", [" Pizza ", "", "   ", "Sushi"])

    assert poll["question"] == "Lunch?"
    assert poll["options"] == ["Pizza", "Sushi"]


def test_create_poll_needs_a_question():
    with pytest.raises(ValueError, match="question"):
        create_poll("   ", ["Pizza", "Sushi"])


def test_create_poll_needs_two_options():
    with pytest.raises(ValueError, match="two options"):
        create_poll("Lunch?", ["Pizza", ""])


def test_create_poll_rejects_duplicate_options():
    with pytest.raises(ValueError, match="unique"):
        create_poll("Lunch?", ["Pizza", "Pizza"])


def test_vote_adds_one_vote_to_the_option():
    poll = vote(make_poll(), "Sushi")

    assert poll["votes"]["Sushi"] == 1
    assert poll["votes"]["Pizza"] == 0


def test_vote_leaves_the_original_poll_unchanged():
    original = make_poll()

    vote(original, "Pizza")

    assert original["votes"]["Pizza"] == 0


def test_vote_for_an_unknown_option_raises():
    with pytest.raises(ValueError, match="Unknown option"):
        vote(make_poll(), "Burgers")


def test_tally_keeps_the_order_options_were_created_in():
    poll = vote(vote(make_poll(), "Salad"), "Salad")

    assert tally(poll) == [("Pizza", 0), ("Sushi", 0), ("Salad", 2)]


def test_total_votes_counts_every_vote():
    poll = vote(vote(vote(make_poll(), "Pizza"), "Sushi"), "Pizza")

    assert total_votes(poll) == 3


def test_total_votes_is_zero_for_a_new_poll():
    assert total_votes(make_poll()) == 0


def poll_with_votes(**votes):
    """A poll whose options are the keyword names, in order, with these vote counts."""
    poll = create_poll("Lunch?", list(votes))
    return {**poll, "votes": dict(votes)}


def percents(poll):
    return [result["percent"] for result in results(poll)]


def test_results_give_each_option_its_share_of_the_vote():
    poll = poll_with_votes(Pizza=3, Sushi=2, Salad=2)

    assert percents(poll) == [42.8, 28.5, 28.5]


def test_results_round_down_never_up():
    poll = poll_with_votes(Pizza=1, Sushi=15)  # 6.25% and 93.75%

    assert percents(poll) == [6.2, 93.7]


def test_results_never_add_up_to_more_than_100():
    poll = poll_with_votes(Pizza=1, Sushi=1, Salad=4)  # to the nearest: 16.7 + 16.7 + 66.7

    assert percents(poll) == [16.6, 16.6, 66.6]
    assert sum(percents(poll)) <= 100


def test_results_do_not_force_the_total_to_100():
    poll = poll_with_votes(Pizza=1, Sushi=1, Salad=1)

    assert percents(poll) == [33.3, 33.3, 33.3]


def test_results_show_zero_percent_when_nobody_voted():
    assert percents(make_poll()) == [0.0, 0.0, 0.0]


def test_results_keep_the_order_options_were_created_in():
    poll = poll_with_votes(Pizza=0, Sushi=5, Salad=1)

    assert [(r["option"], r["votes"]) for r in results(poll)] == [
        ("Pizza", 0),
        ("Sushi", 5),
        ("Salad", 1),
    ]


def test_results_leave_the_poll_unchanged():
    poll = poll_with_votes(Pizza=3, Sushi=1)
    before = {**poll, "votes": dict(poll["votes"]), "options": list(poll["options"])}

    results(poll)

    assert poll == before


def test_result_label_shows_one_decimal_and_a_percent_sign():
    poll = poll_with_votes(Pizza=3, Sushi=2, Salad=0)

    assert [result_label(r) for r in results(poll)] == ["60.0% 🏆", "40.0%", "0.0%"]


def leaders(poll):
    return [result["option"] for result in results(poll) if result["leads"]]


def test_the_option_with_most_votes_leads():
    poll = poll_with_votes(Pizza=3, Sushi=2, Salad=2)

    assert leaders(poll) == ["Pizza"]


def test_every_option_tied_on_most_votes_leads():
    poll = poll_with_votes(Pizza=3, Sushi=1, Salad=3)

    assert leaders(poll) == ["Pizza", "Salad"]


def test_nobody_leads_when_nobody_voted():
    assert leaders(make_poll()) == []


def test_the_leader_is_decided_by_votes_not_by_the_rounded_percent():
    poll = poll_with_votes(Pizza=1001, Sushi=1000, Salad=999)

    assert percents(poll) == [33.3, 33.3, 33.3]
    assert leaders(poll) == ["Pizza"]


def test_an_option_with_no_votes_does_not_lead():
    poll = poll_with_votes(Pizza=0, Sushi=4)

    assert [(r["percent"], r["leads"]) for r in results(poll)] == [(0.0, False), (100.0, True)]


def test_result_label_adds_a_trophy_for_a_leader():
    poll = poll_with_votes(Pizza=3, Sushi=3, Salad=1)

    assert [result_label(r) for r in results(poll)] == ["42.8% 🏆", "42.8% 🏆", "14.2%"]


def test_results_keep_an_exact_share_as_is():
    # Float maths gives 57.99999… for 29/50 and would cut it down to 57.9.
    assert percents(poll_with_votes(Pizza=29, Sushi=21)) == [58.0, 42.0]
    assert percents(poll_with_votes(Pizza=11, Sushi=114)) == [8.8, 91.2]


def test_every_option_leads_when_all_are_tied():
    poll = poll_with_votes(Pizza=2, Sushi=2, Salad=2)

    assert leaders(poll) == ["Pizza", "Sushi", "Salad"]
    assert [result_label(r) for r in results(poll)] == ["33.3% 🏆"] * 3


def test_result_label_has_no_trophy_when_nobody_voted():
    assert [result_label(r) for r in results(make_poll())] == ["0.0%", "0.0%", "0.0%"]


def test_result_labels_for_shares_cut_down():
    poll = poll_with_votes(Pizza=1, Sushi=1, Salad=4)

    assert [result_label(r) for r in results(poll)] == ["16.6%", "16.6%", "66.6% 🏆"]
