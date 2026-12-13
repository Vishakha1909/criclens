import pytest

from scripts.generate_paired_summaries import condition_input
from scripts.score_paired_summaries import score_packet


def test_single_feed_conditions_share_scorecard_without_leaking_other_feed():
    pair = {"source_a_commentary": "Source A fixture", "cricbuzz_deliveries": [
        {"delivery_label": "0.1", "commentary_original": "Cricbuzz fixture"},
    ], "structured_evidence": []}
    left = condition_input(pair, "a_direct", False)
    right = condition_input(pair, "b_direct", False)
    both = condition_input(pair, "ab_direct", True)
    assert list(left["commentary"]) == ["Source A"]
    assert list(right["commentary"]) == ["Cricbuzz"]
    assert list(both["commentary"]) == ["Cricbuzz", "Source A"]
    assert left["scorecard"] == right["scorecard"] == both["scorecard"]


def test_blinded_scoring_distinguishes_essential_and_exclusive_coverage():
    targets = {"U01": {"salience": 2, "category": "both_feeds"},
               "U02": {"salience": 1, "category": "cricbuzz_only"}}
    key = {"P01-A": {"condition": "a_direct", "targets": targets, "window_id": "first"},
           "P01-B": {"condition": "ab_direct", "targets": targets, "window_id": "first"}}
    ratings = (
        "| P01-A | U01 | supported | partial |\n"
        "| P01-B | U01, U02 | supported | supported |"
    )
    scores = score_packet(ratings, key)
    assert scores["a_direct"]["essential_covered"] == 1
    assert scores["a_direct"]["cricbuzz_only_covered"] == 0
    assert scores["ab_direct"]["cricbuzz_only_covered"] == 1
    assert scores["ab_direct"]["sentence_supported"] == 2
    assert score_packet(ratings, key, by_window=True) == {"overall": scores, "by_window": {"first": scores}}
    with pytest.raises(ValueError, match="Missing ratings"):
        score_packet("| P01-A | none | supported | partial |", key)
