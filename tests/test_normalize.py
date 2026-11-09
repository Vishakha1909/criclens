import pandas as pd

from criclens.normalize import (
    canonical_delivery_label,
    compare_deliveries,
    normalize_cricsheet_match,
    normalize_source_a_frame,
)


def source_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "matchID": [10, 10, 10],
            "matchNo": ["Final"] * 3,
            "match": ["A vs B"] * 3,
            "currentInning": ["A"] * 3,
            "inningID": [1, 1, 1],
            "over": [0.1, 0.1, 0.2],
            "runningOver": [1, 1, 1],
            "runs": [1, 0, 4],
            "batsmanRuns": [0, 0, 4],
            "batsmanName": ["Batter"] * 3,
            "bowlerName": ["Bowler"] * 3,
            "isWide": [True, False, False],
            "isNoBall": [False, False, False],
            "isWicket": [False, False, False],
            "shortText": ["wide", "dot", "four"],
            "commentary": ["wide ball", "legal ball", None],
        }
    )


def cricsheet_match() -> dict:
    return {
        "info": {
            "dates": ["2026-01-01"],
            "event": {"name": "Test event", "stage": "Final"},
            "teams": ["A", "B"],
        },
        "innings": [
            {
                "team": "A",
                "overs": [
                    {
                        "over": 0,
                        "deliveries": [
                            {
                                "actual_delivery": "0.1",
                                "batter": "Batter",
                                "bowler": "Bowler",
                                "non_striker": "Other",
                                "runs": {"batter": 0, "extras": 1, "total": 1},
                                "extras": {"wides": 1},
                            },
                            {
                                "actual_delivery": "0.1",
                                "batter": "Batter",
                                "bowler": "Bowler",
                                "non_striker": "Other",
                                "runs": {"batter": 0, "extras": 0, "total": 0},
                            },
                            {
                                "actual_delivery": "0.2",
                                "batter": "Batter",
                                "bowler": "Bowler",
                                "non_striker": "Other",
                                "runs": {"batter": 4, "extras": 0, "total": 4},
                            },
                        ],
                    }
                ],
            }
        ],
    }


def test_canonical_delivery_label_avoids_float_noise() -> None:
    assert canonical_delivery_label(10.6) == "10.6"
    assert canonical_delivery_label(" 10.6 ") == "10.6"


def test_source_normalization_disambiguates_repeated_labels() -> None:
    normalized = normalize_source_a_frame(source_frame(), "match.xlsx")

    assert normalized["delivery_occurrence"].tolist() == [1, 2, 1]
    assert normalized["event_sequence"].tolist() == [1, 2, 3]
    assert normalized["event_id"].tolist() == ["10:1:0.1:1", "10:1:0.1:2", "10:1:0.2:1"]
    assert normalized["commentary_original"].isna().sum() == 1


def test_cricsheet_normalization_and_comparison() -> None:
    source = normalize_source_a_frame(source_frame(), "match.xlsx")
    cricsheet = normalize_cricsheet_match(cricsheet_match(), 10, "test.zip")

    comparison = compare_deliveries(source, cricsheet)

    assert comparison["matched_rows"] == 3
    assert comparison["source_a_only_rows"] == 0
    assert comparison["cricsheet_only_rows"] == 0
    assert comparison["field_agreement"]["runs_total"]["disagree"] == 0
    assert comparison["field_agreement"]["is_wide"]["disagree"] == 0
    assert comparison["source_a_event_counts"] == {
        "boundaries": 1,
        "wides": 1,
        "no_balls": 0,
        "wickets": 0,
        "repeated_label_rows": 1,
    }

