import json

import pandas as pd
import pytest

from criclens.paired_pilot import build_pairs, select_annotation_windows


def test_pairing_follows_scorecard_order_and_rejects_incomplete_coverage():
    events = [
        {"delivery_label": "5.1", "delivery_occurrence": i, "source_record_id": f"record{i}"}
        for i in (1, 2)
    ]
    windows = [{
        "window_id": "7:i1:o5", "match_id": "7", "innings_number": 1, "start_over": 5,
        "event_count": 2, "structured_evidence": json.dumps(events),
        "source_a_commentary_original": "a", "source_a_record_ids": '["a1", "a2"]',
        "missing_commentary_events": 0, "has_wicket": False, "has_extra": True,
    }]
    rows = pd.DataFrame([
        {"source_record_id": f"b{i}", "match_id": "7", "innings_number": 1, "over_number": 5,
         "delivery_label": f"5.1#{i}", "commentary_original": "fixture"}
        for i in (2, 1)
    ])
    pair, = build_pairs(windows, rows)
    assert [row["source_record_id"] for row in pair["cricbuzz_deliveries"]] == ["b1", "b2"]
    assert pair["stratum"] == "extra"
    with pytest.raises(ValueError, match="cover every"):
        build_pairs(windows, rows.iloc[:1])


def test_annotation_selection_is_seeded_and_excludes_calibration():
    pairs = [
        {"window_id": f"{innings}-{over}", "innings_number": innings, "over_number": over,
         "source_a_missing_deliveries": 0, "stratum": stratum}
        for innings in (1, 2)
        for over, stratum in enumerate(("wicket", "extra", "boundary", "quiet", "wicket"))
    ]
    selected = select_annotation_windows(pairs, {"1-0"}, seed=5992026)
    assert len(selected) == 8
    assert "1-0" not in {pair["window_id"] for pair in selected}
    assert selected == select_annotation_windows(list(reversed(pairs)), {"1-0"}, seed=5992026)
