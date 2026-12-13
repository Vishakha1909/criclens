import json
import re

import pytest

from criclens.scorecard import build_recap, render_recap_card


@pytest.fixture
def window():
    base = {"match_id": 7, "innings_number": 1, "delivery_label": "2.1",
            "runs_batter": 0, "is_wicket": False, "is_wide": False}
    events = [
        dict(base, event_sequence=13, delivery_occurrence=1, source_record_id="record-13",
             runs_total=1, is_no_ball=True),
        dict(base, event_sequence=14, delivery_occurrence=2, source_record_id="record-14",
             runs_total=4, runs_batter=4, is_no_ball=False),
    ]
    return {
        "window_id": "7:i1:o2", "match_id": "7", "innings_number": 1, "start_over": 2,
        "event_count": 2, "first_event_sequence": 13, "last_event_sequence": 14,
        "window_type": "over", "structured_alignment_status": "exact_event_keys",
        "structured_evidence": json.dumps(events), "source_a_commentary_original": "unused",
    }


def test_recap_counts_both_occurrences_and_links_to_the_right_records(window):
    recap = build_recap(window)
    claims = {claim["kind"]: claim for claim in recap["claims"]}
    assert claims["over_total"]["text"] == "The over yielded 5 runs."
    assert claims["over_total"]["source_record_ids"] == ["record-13", "record-14"]
    assert claims["no_balls"]["source_record_ids"] == ["record-13"]
    assert claims["batter_runs_4"]["source_record_ids"] == ["record-14"]
    card = render_recap_card(recap, window)
    assert "[2.1#2](#delivery-14)" in card
    for target in re.findall(r"\(#delivery-(\d+)\)", card):
        assert f"### Delivery {target}\n" in card
    assert "unused" not in card


def test_recap_rejects_incomplete_evidence(window):
    window["event_count"] = 3
    with pytest.raises(ValueError, match="incomplete"):
        build_recap(window)
