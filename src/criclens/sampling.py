"""Deterministic sampling helpers for annotation calibration."""

from __future__ import annotations

import hashlib
from typing import Any

import pandas as pd


STRATUM_ORDER = ("wicket", "extra", "boundary", "quiet", "other")


def assign_primary_stratum(row: pd.Series) -> str:
    """Assign one non-overlapping event stratum using a documented precedence."""
    if bool(row.get("has_wicket", False)):
        return "wicket"
    if bool(row.get("has_extra", False)):
        return "extra"
    if bool(row.get("has_boundary", False)):
        return "boundary"
    if bool(row.get("is_quiet_over", False)):
        return "quiet"
    return "other"


def _stable_rank(seed: str, window_id: str) -> str:
    return hashlib.sha256(f"{seed}\0{window_id}".encode("utf-8")).hexdigest()


def select_calibration_windows(
    windows: pd.DataFrame,
    per_stratum: int = 2,
    seed: str = "criclens-calibration-v1",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Select diverse one-source calibration windows without claiming a test split."""
    required = {
        "window_id",
        "match_id",
        "innings_number",
        "start_over",
        "has_wicket",
        "has_extra",
        "has_boundary",
        "is_quiet_over",
    }
    missing = sorted(required - set(windows.columns))
    if missing:
        raise ValueError(f"Calibration windows are missing fields: {missing}")
    if per_stratum < 1:
        raise ValueError("per_stratum must be positive")
    if windows["window_id"].duplicated().any():
        raise ValueError("window_id values must be unique")

    candidates = windows.copy()
    candidates["calibration_stratum"] = candidates.apply(assign_primary_stratum, axis=1)
    candidates["selection_rank"] = candidates["window_id"].map(
        lambda value: _stable_rank(seed, str(value))
    )

    selected_parts = []
    available = {}
    for stratum in STRATUM_ORDER:
        group = candidates[candidates["calibration_stratum"] == stratum].sort_values(
            ["selection_rank", "window_id"]
        )
        available[stratum] = int(len(group))
        selected_parts.append(group.head(per_stratum))
    selected = pd.concat(selected_parts, ignore_index=True)
    selected["selection_purpose"] = "source_a_annotation_calibration_only"
    selected["selection_seed"] = seed

    report = {
        "purpose": "Source-A-only annotation calibration; not a multi-source or held-out evaluation sample",
        "seed": seed,
        "per_stratum_requested": per_stratum,
        "stratum_precedence": list(STRATUM_ORDER),
        "candidate_windows": int(len(windows)),
        "available_by_stratum": available,
        "selected_windows": int(len(selected)),
        "selected_by_stratum": {
            stratum: int((selected["calibration_stratum"] == stratum).sum())
            for stratum in STRATUM_ORDER
        },
        "selected_window_ids": selected["window_id"].astype(str).tolist(),
    }
    return selected, report
