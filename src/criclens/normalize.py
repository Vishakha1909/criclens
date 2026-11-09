"""Canonical delivery normalization and structured-data alignment."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pandas as pd


SOURCE_A_ID = "amitbhowmick_commentary_dataset"
CRICSHEET_SOURCE_ID = "cricsheet"


def canonical_delivery_label(value: Any) -> str:
    """Preserve a display-style over.ball identifier without float noise."""
    if pd.isna(value):
        raise ValueError("Delivery label is missing")
    if isinstance(value, float):
        return str(int(value)) if value.is_integer() else format(value, ".10g")
    return str(value).strip()


def _label_parts(label: str) -> tuple[int, int]:
    parts = label.split(".")
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        raise ValueError(f"Unsupported delivery label: {label!r}")
    return int(parts[0]), int(parts[1])


def _nullable_text(value: Any) -> str | None:
    return None if pd.isna(value) else str(value)


def normalize_source_a_frame(frame: pd.DataFrame, source_file: str) -> pd.DataFrame:
    """Normalize one match-specific source-A workbook without changing raw text."""
    required = {
        "matchID",
        "matchNo",
        "match",
        "currentInning",
        "inningID",
        "over",
        "runningOver",
        "runs",
        "batsmanRuns",
        "batsmanName",
        "bowlerName",
        "isWide",
        "isNoBall",
        "isWicket",
        "shortText",
        "commentary",
    }
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"Source-A frame is missing required columns: {missing}")

    labels = frame["over"].map(canonical_delivery_label)
    parts = labels.map(_label_parts)
    result = pd.DataFrame(
        {
            "source_id": SOURCE_A_ID,
            "source_file": source_file,
            "source_row_number": frame.index.to_series() + 2,
            "match_id": frame["matchID"].astype(str),
            "match_number": frame["matchNo"].map(_nullable_text),
            "match_name": frame["match"].map(_nullable_text),
            "innings_number": pd.to_numeric(frame["inningID"], errors="raise").astype(int),
            "batting_team": frame["currentInning"].map(_nullable_text),
            "delivery_label": labels,
            "over_number": parts.map(lambda item: item[0]),
            "ball_number": parts.map(lambda item: item[1]),
            "source_running_over": pd.to_numeric(frame["runningOver"], errors="coerce").astype("Int64"),
            "runs_total": pd.to_numeric(frame["runs"], errors="coerce").astype("Int64"),
            "runs_batter": pd.to_numeric(frame["batsmanRuns"], errors="coerce").astype("Int64"),
            "batter": frame["batsmanName"].map(_nullable_text),
            "bowler": frame["bowlerName"].map(_nullable_text),
            "is_wide": frame["isWide"].astype("boolean"),
            "is_no_ball": frame["isNoBall"].astype("boolean"),
            "is_wicket": frame["isWicket"].astype("boolean"),
            "short_text_original": frame["shortText"].map(_nullable_text),
            "commentary_original": frame["commentary"].map(_nullable_text),
        }
    )
    group_key = ["match_id", "innings_number", "delivery_label"]
    result["delivery_occurrence"] = result.groupby(group_key, sort=False).cumcount() + 1
    result["event_sequence"] = result.groupby(["match_id", "innings_number"], sort=False).cumcount() + 1
    result["event_id"] = result.apply(
        lambda row: f"{row.match_id}:{row.innings_number}:{row.delivery_label}:{row.delivery_occurrence}", axis=1
    )
    result["source_record_id"] = result.apply(
        lambda row: f"{source_file}#row={row.source_row_number}", axis=1
    )
    return result


def normalize_source_a_file(path: Path, root: Path | None = None) -> pd.DataFrame:
    path = Path(path)
    source_file = path.name if root is None else path.relative_to(root).as_posix()
    frame = pd.read_excel(path, engine="openpyxl")
    return normalize_source_a_frame(frame, source_file=source_file)


def load_cricsheet_match(archive: Path, match_id: str | int) -> dict[str, Any]:
    """Read one match JSON directly from an untouched Cricsheet ZIP archive."""
    member = f"{match_id}.json"
    with ZipFile(archive) as handle:
        if member not in handle.namelist():
            raise FileNotFoundError(f"{member} is not present in {archive}")
        return json.loads(handle.read(member))


def normalize_cricsheet_match(data: dict[str, Any], match_id: str | int, archive_name: str) -> pd.DataFrame:
    """Flatten Cricsheet innings/over/delivery objects into canonical delivery rows."""
    rows: list[dict[str, Any]] = []
    match_id = str(match_id)
    info = data["info"]
    for innings_number, innings in enumerate(data["innings"], start=1):
        sequence = 0
        occurrences: Counter[str] = Counter()
        for over in innings["overs"]:
            for delivery in over["deliveries"]:
                if "actual_delivery" not in delivery:
                    raise ValueError(f"Cricsheet match {match_id} lacks actual_delivery labels")
                sequence += 1
                label = canonical_delivery_label(delivery["actual_delivery"])
                occurrences[label] += 1
                over_number, ball_number = _label_parts(label)
                extras = delivery.get("extras") or {}
                wickets = delivery.get("wickets") or []
                rows.append(
                    {
                        "source_id": CRICSHEET_SOURCE_ID,
                        "source_file": archive_name,
                        "source_record_id": f"{archive_name}#{match_id}.json/innings/{innings_number}/delivery/{sequence}",
                        "match_id": match_id,
                        "match_date": info["dates"][0] if info.get("dates") else None,
                        "event_name": (info.get("event") or {}).get("name"),
                        "event_stage": (info.get("event") or {}).get("stage"),
                        "team_1": info["teams"][0],
                        "team_2": info["teams"][1],
                        "innings_number": innings_number,
                        "batting_team": innings["team"],
                        "delivery_label": label,
                        "delivery_occurrence": occurrences[label],
                        "event_sequence": sequence,
                        "over_number": over_number,
                        "ball_number": ball_number,
                        "runs_total": delivery["runs"]["total"],
                        "runs_batter": delivery["runs"]["batter"],
                        "batter": delivery["batter"],
                        "bowler": delivery["bowler"],
                        "is_wide": "wides" in extras,
                        "is_no_ball": "noballs" in extras,
                        "is_wicket": bool(wickets),
                        "extras_json": json.dumps(extras, sort_keys=True),
                        "wickets_json": json.dumps(wickets, sort_keys=True),
                        "event_id": f"{match_id}:{innings_number}:{label}:{occurrences[label]}",
                    }
                )
    return pd.DataFrame(rows)


def compare_deliveries(source_a: pd.DataFrame, cricsheet: pd.DataFrame) -> dict[str, Any]:
    """Compare source-A and Cricsheet delivery records using conservative event keys."""
    key = ["match_id", "innings_number", "delivery_label", "delivery_occurrence"]
    fields = ["runs_total", "runs_batter", "is_wide", "is_no_ball", "is_wicket"]
    merged = source_a.merge(cricsheet, on=key, how="outer", suffixes=("_source_a", "_cricsheet"), indicator=True)
    matched = merged[merged["_merge"] == "both"].copy()
    agreements = {}
    for field in fields:
        left = matched[f"{field}_source_a"]
        right = matched[f"{field}_cricsheet"]
        equal = left.fillna("<missing>").astype(str) == right.fillna("<missing>").astype(str)
        agreements[field] = {"agree": int(equal.sum()), "disagree": int((~equal).sum())}
    return {
        "source_a_rows": int(len(source_a)),
        "cricsheet_rows": int(len(cricsheet)),
        "matched_rows": int(len(matched)),
        "source_a_only_rows": int((merged["_merge"] == "left_only").sum()),
        "cricsheet_only_rows": int((merged["_merge"] == "right_only").sum()),
        "commentary_missing_rows": int(source_a["commentary_original"].isna().sum()),
        "source_a_event_counts": {
            "boundaries": int(source_a["runs_batter"].isin([4, 6]).sum()),
            "wides": int(source_a["is_wide"].fillna(False).sum()),
            "no_balls": int(source_a["is_no_ball"].fillna(False).sum()),
            "wickets": int(source_a["is_wicket"].fillna(False).sum()),
            "repeated_label_rows": int((source_a["delivery_occurrence"] > 1).sum()),
        },
        "field_agreement": agreements,
    }

