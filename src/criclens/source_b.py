"""Validation helpers for an independently acquired Source B."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from typing import Any

import pandas as pd


REQUIRED_COLUMNS = (
    "source_record_id",
    "match_id",
    "innings_number",
    "over_number",
    "commentary_original",
)
OPTIONAL_COLUMNS = (
    "delivery_label",
    "publisher",
    "source_url",
    "retrieved_at_utc",
    "match_name",
    "team_1",
    "team_2",
)
DELIVERY_PATTERN = re.compile(r"^\d+\.\d+(?:#\d+)?$")


def validate_source_b_frame(frame: pd.DataFrame) -> dict[str, Any]:
    """Return a fail-closed intake report without altering the input frame."""

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    report: dict[str, Any] = {
        "rows": int(len(frame)),
        "required_columns": list(REQUIRED_COLUMNS),
        "missing_required_columns": missing_columns,
        "unexpected_columns": sorted(set(frame.columns) - set(REQUIRED_COLUMNS) - set(OPTIONAL_COLUMNS)),
        "errors": [],
        "warnings": [],
    }
    if missing_columns:
        report["errors"].append("Missing required columns: " + ", ".join(missing_columns))
        report["valid"] = False
        return report
    if frame.empty:
        report["errors"].append("The file contains no observation rows")
        report["valid"] = False
        return report

    blank_counts = {}
    for column in REQUIRED_COLUMNS:
        blanks = int(frame[column].isna().sum() + frame[column].fillna("").astype(str).str.strip().eq("").sum())
        # NaN values are already counted by the empty-string test after fillna.
        blanks -= int(frame[column].isna().sum())
        blank_counts[column] = blanks
        if blanks:
            report["errors"].append(f"{column} has {blanks} blank rows")
    report["blank_required_values"] = blank_counts

    duplicate_ids = int(frame["source_record_id"].astype(str).duplicated().sum())
    report["duplicate_source_record_ids"] = duplicate_ids
    if duplicate_ids:
        report["errors"].append(f"source_record_id has {duplicate_ids} duplicates")

    innings = pd.to_numeric(frame["innings_number"], errors="coerce")
    overs = pd.to_numeric(frame["over_number"], errors="coerce")
    invalid_innings = int((innings.isna() | (innings < 1) | (innings % 1 != 0)).sum())
    invalid_overs = int((overs.isna() | (overs < 0) | (overs % 1 != 0)).sum())
    report["invalid_innings_rows"] = invalid_innings
    report["invalid_over_rows"] = invalid_overs
    if invalid_innings:
        report["errors"].append(f"innings_number has {invalid_innings} invalid rows")
    if invalid_overs:
        report["errors"].append(f"over_number has {invalid_overs} invalid rows")

    if "delivery_label" in frame.columns:
        labels = frame["delivery_label"].dropna().astype(str).str.strip()
        labels = labels[labels.ne("")]
        invalid_labels = sum(DELIVERY_PATTERN.fullmatch(label) is None for label in labels)
        report["invalid_delivery_labels"] = invalid_labels
        report["delivery_level_rows"] = len(labels)
        if invalid_labels:
            report["errors"].append(f"delivery_label has {invalid_labels} invalid nonblank values")
        if labels.empty:
            report["warnings"].append("No delivery labels were supplied; alignment will be over-level only")
    else:
        report["delivery_level_rows"] = 0
        report["warnings"].append("delivery_label is absent; alignment will be over-level only")

    report["matches"] = int(frame["match_id"].astype(str).nunique())
    report["windows"] = int(frame[["match_id", "innings_number", "over_number"]].drop_duplicates().shape[0])
    report["valid"] = not report["errors"]
    return report


def pilot_window_overlap(frame: pd.DataFrame, windows: list[dict]) -> dict:
    """Count candidate over matches by ID, innings, and zero-based over."""
    counts = frame.assign(
        match_id=frame["match_id"].astype(str).str.strip(),
        innings_number=pd.to_numeric(frame["innings_number"]).astype(int),
        over_number=pd.to_numeric(frame["over_number"]).astype(int),
    ).groupby(["match_id", "innings_number", "over_number"]).size()
    targets = []
    for window in windows:
        key = str(window["match_id"]), window["innings_number"], window["start_over"]
        targets.append({
            "window_id": window["window_id"],
            "source_b_rows": int(counts.get(key, 0)),
        })
    return {
        "pilot_windows": len(targets),
        "windows_with_source_b_rows": sum(item["source_b_rows"] > 0 for item in targets),
        "targets": targets,
    }


def reconcile_deliveries(frame: pd.DataFrame, windows: list[dict]) -> list[dict]:
    """Suggest event matches without inferring occurrences or shifting overs."""
    known = {}
    for window in windows:
        key = str(window["match_id"]), window["innings_number"], window["start_over"]
        evidence = window["structured_evidence"]
        events = json.loads(evidence) if isinstance(evidence, str) else evidence
        candidates = defaultdict(dict)
        for event in events:
            label = str(event["delivery_label"])
            occurrence = event["delivery_occurrence"]
            candidates[label][occurrence] = event["source_record_id"]
        known[key] = candidates

    rows = []
    for row in frame.itertuples(index=False):
        key = str(row.match_id).strip(), int(float(row.innings_number)), int(float(row.over_number))
        value = getattr(row, "delivery_label", None)
        label = "" if pd.isna(value) else str(value).strip()
        base_label, _, occurrence = label.partition("#")
        candidates = known.get(key)
        events = candidates.get(base_label, {}) if candidates is not None else {}
        event_id = None
        if label and int(base_label.split(".")[0]) != key[2]:
            status = "over_label_mismatch"
        elif candidates is None:
            status = "outside_target_windows"
        elif not label:
            status = "over_only"
        elif not events or (occurrence and int(occurrence) not in events):
            status = "delivery_not_found"
        elif not occurrence and len(events) > 1:
            status = "ambiguous_occurrence"
        else:
            event_id = events[int(occurrence)] if occurrence else next(iter(events.values()))
            status = "candidate"
        rows.append({
            "source_record_id": str(row.source_record_id),
            "window_id": f"{key[0]}:i{key[1]}:o{key[2]}",
            "delivery_label": label,
            "status": status,
            "structured_record_id": event_id,
        })

    counts = Counter(row["structured_record_id"] for row in rows if row["status"] == "candidate")
    for row in rows:
        if row["status"] == "candidate" and counts[row["structured_record_id"]] > 1:
            row["status"] = "shared_delivery_candidate"
    return rows
