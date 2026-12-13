"""Select scored, attributed claims under a fixed recap budget."""

from collections import defaultdict
import re


SCORECARD_FIELDS = {"team_runs": "runs_total", "batter_runs": "runs_batter",
                    "wicket": "is_wicket", "wide": "is_wide", "no_ball": "is_no_ball"}
SINGLE_VALUE_FIELDS = frozenset((*SCORECARD_FIELDS, "leg_bye", "shot_direction"))
RELEVANCE_WEIGHT = 0.65


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.casefold()))


def similarity(left: dict, right: dict) -> float:
    shared = words(left["text"]) & words(right["text"])
    union = words(left["text"]) | words(right["text"])
    return len(shared) / len(union) if union else 0.0


def evidence_filter(claims: list[dict], scorecard: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    """Merge equivalent claims and exclude mismatches or unresolved conflicts."""
    groups = defaultdict(list)
    for claim in claims:
        # An open-ended detail is merged only when the normalized text agrees.
        field = claim["field"]
        slot = field if field in SINGLE_VALUE_FIELDS else " ".join(
            re.findall(r"[a-z0-9]+", claim["text"].casefold())
        )
        groups[claim["ball"], field, slot].append(claim)

    retained, decisions = [], []
    for (ball, field, _), group in groups.items():
        by_value = defaultdict(list)
        for claim in group:
            value = claim["value"] if field in SINGLE_VALUE_FIELDS else ""
            by_value[value].append(claim)
        row = scorecard.get(ball, {})
        key = SCORECARD_FIELDS.get(field)
        expected = row.get(key) if key else None
        for value, equivalent in by_value.items():
            if expected is not None and value != str(int(expected)):
                status = "scorecard_mismatch"
            elif expected is None and len(by_value) > 1:
                status = "unresolved_conflict"
            else:
                status = "scorecard_match" if expected is not None else "commentary_supported"
                representative = max(equivalent, key=lambda claim: claim["salience"])
                match = {**representative, "evidence": [
                    {"source_id": claim["source_id"], "quote": claim["quote"]}
                    for claim in equivalent
                ]}
                if field == "batter_runs" and expected is not None and row.get("batter"):
                    unit = "run" if expected == 1 else "runs"
                    match["text"] = f"{row['batter']} scored {expected} batter {unit} on ball {ball.split('#')[0]}"
                    match["scorecard_record_id"] = row["source_record_id"]
                retained.append(match)
            decisions.append({"ball": ball, "field": field, "value": value,
                              "scorecard_value": expected, "status": status,
                              "claim_ids": [claim["id"] for claim in equivalent]})
    return retained, decisions


def select(claims: list[dict], *, limit: int = 3, relevance_weight: float = RELEVANCE_WEIGHT) -> list[dict]:
    """Greedy maximal marginal relevance with stable ties in extraction order."""
    remaining = list(claims)
    chosen = []
    while remaining and len(chosen) < limit:
        def priority(claim: dict) -> float:
            redundancy = max((similarity(claim, other) for other in chosen), default=0.0)
            return relevance_weight * claim["salience"] / 2 - (1 - relevance_weight) * redundancy

        winner = max(range(len(remaining)), key=lambda index: priority(remaining[index]))
        chosen.append(remaining.pop(winner))
    return chosen
