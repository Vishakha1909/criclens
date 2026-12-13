"""Build paired commentary windows from verified delivery keys."""

import json
import random
from collections import defaultdict

import pandas as pd

from criclens.source_b import reconcile_deliveries, validate_source_b_frame


def build_pairs(windows: list[dict], commentary: pd.DataFrame) -> list[dict]:
    """Require exactly one Cricbuzz row per scorecard delivery in the match."""
    intake = validate_source_b_frame(commentary)
    if not intake["valid"]:
        raise ValueError(f"Invalid commentary rows: {intake['errors']}")
    candidates = reconcile_deliveries(commentary, windows)
    if any(row["status"] != "candidate" for row in candidates):
        raise ValueError("Review unresolved commentary deliveries before pairing.")
    by_evidence = {
        candidate["structured_record_id"]: record
        for candidate, record in zip(candidates, commentary.to_dict(orient="records"), strict=True)
    }
    if len(by_evidence) != sum(window["event_count"] for window in windows):
        raise ValueError("Commentary does not cover every scorecard delivery.")

    pairs = []
    for window in sorted(windows, key=lambda item: (item["innings_number"], item["start_over"])):
        events = json.loads(window["structured_evidence"])
        cricbuzz = []
        for event in events:
            record = by_evidence[event["source_record_id"]]
            cricbuzz.append({
                "delivery_label": record["delivery_label"],
                "source_record_id": record["source_record_id"],
                "structured_record_id": event["source_record_id"],
                "commentary_original": record["commentary_original"],
            })
        pairs.append({
            "window_id": window["window_id"],
            "match_id": window["match_id"],
            "innings_number": window["innings_number"],
            "over_number": window["start_over"],
            "source_a_commentary": window["source_a_commentary_original"],
            "source_a_record_ids": json.loads(window["source_a_record_ids"]),
            "source_a_missing_deliveries": window["missing_commentary_events"],
            "cricbuzz_deliveries": cricbuzz,
            "structured_evidence": events,
            "stratum": next(
                (kind for field, kind in (("has_wicket", "wicket"), ("has_extra", "extra"),
                                          ("has_boundary", "boundary")) if window[field]),
                "quiet",
            ),
        })
    return pairs


def select_annotation_windows(
    pairs: list[dict], excluded: set[str], *, seed: int, group_by: str = "innings_number"
) -> list[dict]:
    """Sample one complete over per group and event stratum."""
    groups = defaultdict(list)
    for pair in pairs:
        if pair["window_id"] not in excluded and not pair["source_a_missing_deliveries"]:
            groups[pair[group_by], pair["stratum"]].append(pair)
    rng = random.Random(seed)
    selected = []
    for group in sorted({pair[group_by] for pair in pairs}):
        for stratum in ("wicket", "extra", "boundary", "quiet"):
            pool = sorted(groups[group, stratum], key=lambda pair: (pair["innings_number"], pair["over_number"]))
            if not pool:
                raise ValueError(f"No eligible {stratum} over for {group_by}={group}")
            selected.append(rng.choice(pool))
    return selected
