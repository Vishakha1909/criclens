"""Build source-grounded commentary windows for annotation and analysis."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd


EVENT_KEY = ["match_id", "innings_number", "delivery_label", "delivery_occurrence"]
WINDOW_KEY = ["match_id", "innings_number", "over_number"]


def _json_list(values: list[Any]) -> str:
    return json.dumps(values, ensure_ascii=False, separators=(",", ":"))


def _passage(rows: pd.DataFrame) -> str:
    lines = []
    for row in rows.itertuples(index=False):
        text = row.commentary_original
        if pd.isna(text) or not str(text).strip():
            continue
        occurrence = f"#{row.delivery_occurrence}" if row.delivery_occurrence > 1 else ""
        lines.append(f"[{row.delivery_label}{occurrence}] {str(text).strip()}")
    return "\n".join(lines)


def build_over_windows(source_a: pd.DataFrame, cricsheet: pd.DataFrame) -> pd.DataFrame:
    """Aggregate exactly aligned delivery rows into one-over windows.

    Source B is intentionally absent. The returned records are preparation
    artifacts, not multi-source observations or completed annotations.
    """
    required_a = set(EVENT_KEY + WINDOW_KEY + [
        "event_sequence",
        "source_record_id",
        "commentary_original",
        "runs_batter",
        "is_wide",
        "is_no_ball",
        "is_wicket",
    ])
    required_c = set(EVENT_KEY + [
        "event_sequence",
        "source_record_id",
        "runs_total",
        "runs_batter",
        "is_wide",
        "is_no_ball",
        "is_wicket",
    ])
    missing_a = sorted(required_a - set(source_a.columns))
    missing_c = sorted(required_c - set(cricsheet.columns))
    if missing_a or missing_c:
        raise ValueError(f"Missing window fields: source_a={missing_a}, cricsheet={missing_c}")

    if source_a.duplicated(EVENT_KEY).any() or cricsheet.duplicated(EVENT_KEY).any():
        raise ValueError("Canonical event keys must be unique before windowing")

    a_keys = set(map(tuple, source_a[EVENT_KEY].itertuples(index=False, name=None)))
    c_keys = set(map(tuple, cricsheet[EVENT_KEY].itertuples(index=False, name=None)))
    if a_keys != c_keys:
        raise ValueError(
            "Source A and Cricsheet must align exactly before windowing "
            f"(source_a_only={len(a_keys - c_keys)}, cricsheet_only={len(c_keys - a_keys)})"
        )

    evidence_columns = EVENT_KEY + [
        "event_sequence",
        "source_record_id",
        "runs_total",
        "runs_batter",
        "is_wide",
        "is_no_ball",
        "is_wicket",
    ]
    evidence = cricsheet[evidence_columns].set_index(EVENT_KEY)
    records: list[dict[str, Any]] = []

    ordered = source_a.sort_values(["match_id", "innings_number", "event_sequence"])
    for (match_id, innings_number, over_number), rows in ordered.groupby(WINDOW_KEY, sort=True):
        event_keys = list(rows[EVENT_KEY].itertuples(index=False, name=None))
        structured = evidence.loc[event_keys].reset_index().to_dict(orient="records")
        source_ids = rows["source_record_id"].astype(str).tolist()
        missing_commentary = int(rows["commentary_original"].isna().sum())
        has_boundary = bool(rows["runs_batter"].isin([4, 6]).any())
        has_wicket = bool(rows["is_wicket"].fillna(False).any())
        has_extra = bool(
            rows["is_wide"].fillna(False).any() or rows["is_no_ball"].fillna(False).any()
        )
        records.append(
            {
                "schema_version": "0.1-pilot",
                "window_id": f"{match_id}:i{innings_number}:o{over_number}",
                "match_id": str(match_id),
                "innings_number": int(innings_number),
                "window_type": "over",
                "start_over": int(over_number),
                "end_over": int(over_number),
                "event_count": int(len(rows)),
                "first_event_sequence": int(rows["event_sequence"].min()),
                "last_event_sequence": int(rows["event_sequence"].max()),
                "source_a_record_ids": _json_list(source_ids),
                "source_a_commentary_original": _passage(rows),
                "source_b_id": None,
                "source_b_record_ids": None,
                "source_b_commentary_original": None,
                "source_b_status": "awaiting_permitted_source",
                "structured_evidence": _json_list(structured),
                "structured_alignment_status": "exact_event_keys",
                "missing_commentary_events": missing_commentary,
                "has_boundary": has_boundary,
                "has_wicket": has_wicket,
                "has_extra": has_extra,
                "is_quiet_over": not (has_boundary or has_wicket or has_extra),
                "annotation_status": "not_started",
            }
        )
    return pd.DataFrame(records)


def summarize_windows(windows: pd.DataFrame) -> dict[str, Any]:
    """Return aggregate counts without exposing commentary text."""
    per_match = []
    for match_id, rows in windows.groupby("match_id", sort=True):
        per_match.append(
            {
                "match_id": str(match_id),
                "windows": int(len(rows)),
                "events": int(rows["event_count"].sum()),
                "windows_with_boundaries": int(rows["has_boundary"].sum()),
                "windows_with_wickets": int(rows["has_wicket"].sum()),
                "windows_with_extras": int(rows["has_extra"].sum()),
                "quiet_windows": int(rows["is_quiet_over"].sum()),
                "missing_commentary_events": int(rows["missing_commentary_events"].sum()),
            }
        )
    return {
        "window_definition": "one over, separated by match and innings",
        "source_b_included": False,
        "total_windows": int(len(windows)),
        "total_events": int(windows["event_count"].sum()),
        "matches": per_match,
    }
