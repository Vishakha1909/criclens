import pytest

from criclens.fallback_experiment import (
    build_blind_key,
    label_agreement,
    paired_window_analysis,
    score_annotation_rows,
    score_windows,
)


def test_blind_key_is_reproducible_and_balanced_per_window():
    windows = ["w1", "w2", "w3"]
    first = build_blind_key(windows, seed=5992026)
    second = build_blind_key(windows, seed=5992026)
    assert first == second
    for mapping in first.values():
        assert set(mapping.values()) == {"direct", "unit_pipeline"}


def test_score_annotation_rows_calculates_requested_metrics():
    system_by_blind = {"W01-A": "direct", "W01-B": "unit_pipeline"}
    coverage = [
        {"blind_summary_id": "W01-A", "present": "yes"},
        {"blind_summary_id": "W01-A", "present": "no"},
        {"blind_summary_id": "W01-B", "present": "yes"},
        {"blind_summary_id": "W01-B", "present": "partial"},
    ]
    claims = [
        {
            "blind_summary_id": "W01-A",
            "support_label": "supported",
            "matched_gold_unit_id": "g1",
            "duplicate_of": "",
        },
        {
            "blind_summary_id": "W01-A",
            "support_label": "unsupported",
            "matched_gold_unit_id": "",
            "duplicate_of": "",
        },
        {
            "blind_summary_id": "W01-B",
            "support_label": "supported",
            "matched_gold_unit_id": "g1",
            "duplicate_of": "",
        },
        {
            "blind_summary_id": "W01-B",
            "support_label": "partial",
            "matched_gold_unit_id": "g2",
            "duplicate_of": "c1",
        },
    ]
    result = score_annotation_rows(coverage, claims, system_by_blind)
    assert result["direct"]["salient_unit_recall"] == 0.5
    assert result["direct"]["supported_claim_rate"] == 0.5
    assert result["direct"]["unsupported_claims"] == 1
    assert result["unit_pipeline"]["unit_precision"] == 1.0
    assert result["unit_pipeline"]["redundancy_rate"] == 0.5


def test_invalid_or_incomplete_labels_fail_closed():
    with pytest.raises(ValueError, match="coverage"):
        score_annotation_rows(
            [
                {"blind_summary_id": "a", "present": ""},
                {"blind_summary_id": "b", "present": "yes"},
            ],
            [
                {"blind_summary_id": "a", "support_label": "supported", "matched_gold_unit_id": "", "duplicate_of": ""},
                {"blind_summary_id": "b", "support_label": "supported", "matched_gold_unit_id": "", "duplicate_of": ""},
            ],
            {"a": "direct", "b": "unit_pipeline"},
        )


def test_label_agreement_requires_aligned_nonempty_sequences():
    assert label_agreement(["yes", "no"], ["yes", "partial"])["observed_agreement"] == 0.5
    with pytest.raises(ValueError):
        label_agreement([], [])


def test_window_scoring_uses_partial_credit_and_macro_windows():
    key = {"W01-A": "direct", "W01-B": "unit_pipeline"}
    coverage = [
        {"blind_summary_id": "W01-A", "window_id": "w1", "present": "partial"},
        {"blind_summary_id": "W01-B", "window_id": "w1", "present": "yes"},
    ]
    claims = [
        {"blind_summary_id": "W01-A", "window_id": "w1", "support_label": "partial", "matched_gold_unit_id": "g1", "duplicate_of": ""},
        {"blind_summary_id": "W01-B", "window_id": "w1", "support_label": "supported", "matched_gold_unit_id": "g1", "duplicate_of": ""},
    ]
    result = score_windows(coverage, claims, key)
    assert result["w1"]["direct"]["coverage_recall"] == 0.5
    assert result["w1"]["unit_pipeline"]["support_rate"] == 1.0


def test_paired_window_analysis_is_seeded_and_reports_direction():
    scores = {
        "w1": {"direct": {"coverage_recall": 0.25}, "unit_pipeline": {"coverage_recall": 0.75}},
        "w2": {"direct": {"coverage_recall": 0.50}, "unit_pipeline": {"coverage_recall": 0.75}},
    }
    first = paired_window_analysis(scores, "coverage_recall", seed=7, bootstrap_samples=1000)
    second = paired_window_analysis(scores, "coverage_recall", seed=7, bootstrap_samples=1000)
    assert first == second
    assert first["unit_minus_direct"] == 0.375
    assert first["bootstrap_95_ci"] == [0.25, 0.5]
    assert first["leave_one_window_out_range"] == [0.25, 0.5]
    assert first["direction_stable_when_dropping_one_window"] is True


def test_leave_one_window_out_detects_unstable_direction():
    scores = {
        "w1": {"direct": {"support_rate": 0.0}, "unit_pipeline": {"support_rate": 1.0}},
        "w2": {"direct": {"support_rate": 1.0}, "unit_pipeline": {"support_rate": 0.5}},
    }
    result = paired_window_analysis(scores, "support_rate", bootstrap_samples=100)
    assert result["unit_minus_direct"] == 0.25
    assert result["direction_stable_when_dropping_one_window"] is False
