import pandas as pd

from criclens.source_b import pilot_window_overlap, reconcile_deliveries, validate_source_b_frame


def test_valid_source_b_frame_reports_match_and_window_counts():
    frame = pd.DataFrame([
        {"source_record_id": "b1", "match_id": "m1", "innings_number": 1, "over_number": 18, "delivery_label": "18.1", "commentary_original": "Observed text."},
        {"source_record_id": "b2", "match_id": "m1", "innings_number": 1, "over_number": 18, "delivery_label": "18.2", "commentary_original": "More observed text."},
    ])
    report = validate_source_b_frame(frame)
    assert report["valid"] is True
    assert report["matches"] == 1
    assert report["windows"] == 1
    assert report["delivery_level_rows"] == 2


def test_source_b_validator_rejects_duplicates_blanks_and_bad_labels():
    frame = pd.DataFrame([
        {"source_record_id": "b1", "match_id": "m1", "innings_number": 0, "over_number": -1, "delivery_label": "over one", "commentary_original": ""},
        {"source_record_id": "b1", "match_id": "m1", "innings_number": 1, "over_number": 1, "delivery_label": "1.2", "commentary_original": "Text"},
    ])
    report = validate_source_b_frame(frame)
    assert report["valid"] is False
    assert report["duplicate_source_record_ids"] == 1
    assert report["invalid_delivery_labels"] == 1
    assert report["blank_required_values"]["commentary_original"] == 1


def test_source_b_validator_fails_closed_on_missing_columns():
    report = validate_source_b_frame(pd.DataFrame({"commentary_original": ["Text"]}))
    assert report["valid"] is False
    assert "match_id" in report["missing_required_columns"]


def test_over_only_entry_counts_as_candidate_overlap():
    frame = pd.DataFrame([{
        "source_record_id": "b1", "match_id": 1466428, "innings_number": 1,
        "over_number": 5, "delivery_label": " ", "commentary_original": "Test fixture",
    }])
    report = validate_source_b_frame(frame)
    assert report["valid"] and report["delivery_level_rows"] == 0
    windows = [
        {"window_id": f"1466428:i{i}:o5", "match_id": "1466428", "innings_number": i, "start_over": 5}
        for i in (1, 2)
    ]
    overlap = pilot_window_overlap(frame, windows)
    assert overlap["windows_with_source_b_rows"] == 1
    assert [item["source_b_rows"] for item in overlap["targets"]] == [1, 0]


def test_reconciliation_preserves_ambiguity_and_flags_shared_candidates():
    windows = [{
        "match_id": "m1", "innings_number": 1, "start_over": 5,
        "structured_evidence": [
            {"delivery_label": label, "delivery_occurrence": occurrence, "source_record_id": record_id}
            for label, occurrence, record_id in [("5.1", 1, "wide"), ("5.1", 2, "legal"), ("5.2", 1, "next")]
        ],
    }]
    labels = ["5.1", "5.1#2", "5.2", "5.2", "6.1", "5.9", ""]
    frame = pd.DataFrame([
        {"match_id": "m1", "innings_number": 1, "over_number": 5,
         "source_record_id": f"b{i}", "delivery_label": label}
        for i, label in enumerate(labels)
    ])
    rows = reconcile_deliveries(frame, windows)
    assert [row["status"] for row in rows] == [
        "ambiguous_occurrence", "candidate", "shared_delivery_candidate",
        "shared_delivery_candidate", "over_label_mismatch", "delivery_not_found", "over_only",
    ]
    assert rows[0]["structured_record_id"] is None
    assert rows[1]["structured_record_id"] == "legal"
