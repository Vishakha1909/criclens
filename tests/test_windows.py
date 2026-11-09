import json

import pandas as pd
import pytest

from criclens.windows import build_over_windows, summarize_windows


def source_rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "match_id": ["10", "10", "10"],
            "innings_number": [1, 1, 1],
            "over_number": [0, 0, 1],
            "delivery_label": ["0.1", "0.1", "1.1"],
            "delivery_occurrence": [1, 2, 1],
            "event_sequence": [1, 2, 3],
            "source_record_id": ["a#1", "a#2", "a#3"],
            "commentary_original": ["Wide outside off", "Driven for four", "Dot ball"],
            "runs_batter": [0, 4, 0],
            "is_wide": [True, False, False],
            "is_no_ball": [False, False, False],
            "is_wicket": [False, False, False],
        }
    )


def cricsheet_rows() -> pd.DataFrame:
    frame = source_rows().copy()
    frame["source_record_id"] = ["c#1", "c#2", "c#3"]
    frame["runs_total"] = [1, 4, 0]
    return frame


def test_build_over_windows_preserves_repeated_deliveries_without_source_b() -> None:
    windows = build_over_windows(source_rows(), cricsheet_rows())

    assert windows["window_id"].tolist() == ["10:i1:o0", "10:i1:o1"]
    assert windows["event_count"].tolist() == [2, 1]
    assert "[0.1#2] Driven for four" in windows.loc[0, "source_a_commentary_original"]
    assert windows["source_b_commentary_original"].isna().all()
    assert set(windows["source_b_status"]) == {"awaiting_permitted_source"}
    assert len(json.loads(windows.loc[0, "structured_evidence"])) == 2


def test_summarize_windows_reports_overlapping_strata() -> None:
    report = summarize_windows(build_over_windows(source_rows(), cricsheet_rows()))

    assert report["source_b_included"] is False
    assert report["total_windows"] == 2
    assert report["total_events"] == 3
    assert report["matches"][0]["windows_with_boundaries"] == 1
    assert report["matches"][0]["windows_with_extras"] == 1
    assert report["matches"][0]["quiet_windows"] == 1


def test_windowing_rejects_inexact_event_alignment() -> None:
    cricsheet = cricsheet_rows().iloc[:-1]

    with pytest.raises(ValueError, match="align exactly"):
        build_over_windows(source_rows(), cricsheet)
