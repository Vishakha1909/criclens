import pandas as pd

from criclens.sampling import select_calibration_windows


def windows() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"window_id": "w1", "match_id": "m", "innings_number": 1, "start_over": 1, "has_wicket": True, "has_extra": True, "has_boundary": True, "is_quiet_over": False},
            {"window_id": "w2", "match_id": "m", "innings_number": 1, "start_over": 2, "has_wicket": False, "has_extra": True, "has_boundary": True, "is_quiet_over": False},
            {"window_id": "w3", "match_id": "m", "innings_number": 1, "start_over": 3, "has_wicket": False, "has_extra": False, "has_boundary": True, "is_quiet_over": False},
            {"window_id": "w4", "match_id": "m", "innings_number": 1, "start_over": 4, "has_wicket": False, "has_extra": False, "has_boundary": False, "is_quiet_over": True},
            {"window_id": "w5", "match_id": "m", "innings_number": 1, "start_over": 5, "has_wicket": False, "has_extra": False, "has_boundary": False, "is_quiet_over": False},
        ]
    )


def test_calibration_sampling_is_stratified_and_reproducible() -> None:
    first, report = select_calibration_windows(windows(), per_stratum=1, seed="fixed")
    second, _ = select_calibration_windows(windows(), per_stratum=1, seed="fixed")

    assert first["window_id"].tolist() == second["window_id"].tolist()
    assert report["selected_by_stratum"] == {
        "wicket": 1,
        "extra": 1,
        "boundary": 1,
        "quiet": 1,
        "other": 1,
    }
    assert set(first["selection_purpose"]) == {"source_a_annotation_calibration_only"}
