"""Conservative scorecard checks for generated cricket-summary claims."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any


OVER_TOTAL_PATTERNS = (
    re.compile(r"\b(\d+)[ -]run over\b", re.I),
    re.compile(r"\bover (?:produced|yielded|went for) (\d+) runs?\b", re.I),
    re.compile(r"\b(?:only )?(\d+) runs? came from the over\b", re.I),
)


def parse_structured_evidence(text: str) -> list[dict[str, Any]]:
    """Parse the compact human-readable evidence stored in experiment packets."""

    events = []
    pattern = re.compile(r"^\[(?P<label>[^]]+)] total=(?P<total>\d+), batter=(?P<batter>\d+)(?P<flags>.*)$")
    for raw_line in text.splitlines():
        match = pattern.match(raw_line.strip())
        if not match:
            raise ValueError(f"Unsupported structured-evidence line: {raw_line!r}")
        flags = {item.strip() for item in match.group("flags").lstrip("; ").split(";") if item.strip()}
        events.append(
            {
                "label": match.group("label"),
                "runs_total": int(match.group("total")),
                "runs_batter": int(match.group("batter")),
                "is_no_ball": "no-ball" in flags,
                "is_wide": "wide" in flags,
                "is_wicket": "wicket" in flags,
            }
        )
    if not events:
        raise ValueError("Structured evidence is empty")
    return events


def structured_window_facts(events: Iterable[dict[str, Any]]) -> dict[str, int]:
    values = list(events)
    return {
        "runs_total": sum(int(event["runs_total"]) for event in values),
        "fours": sum(int(event["runs_batter"]) == 4 for event in values),
        "sixes": sum(int(event["runs_batter"]) == 6 for event in values),
        "wickets": sum(bool(event["is_wicket"]) for event in values),
        "no_balls": sum(bool(event["is_no_ball"]) for event in values),
        "wides": sum(bool(event["is_wide"]) for event in values),
    }


def check_claim(claim: str, facts: dict[str, int]) -> dict[str, str]:
    """Check only explicit scorecard-verifiable propositions in one atomic claim."""

    for pattern in OVER_TOTAL_PATTERNS:
        match = pattern.search(claim)
        if match:
            stated = int(match.group(1))
            actual = facts["runs_total"]
            return {
                "status": "consistent_on_checked_field" if stated == actual else "contradicted",
                "check": "over_total",
                "detail": f"stated={stated}; structured={actual}",
            }

    lowered = claim.lower()
    checks = (
        (re.compile(r"\bno-ball\b", re.I), "no_balls"),
        (re.compile(r"\b(?:bowled|conceded|called|was) (?:a |\d+ )?wides?\b|\b\d+ wides\b", re.I), "wides"),
        (re.compile(r"\bdismiss(?:ed|al)?\b", re.I), "wickets"),
        (re.compile(r"\bwicket\b", re.I), "wickets"),
    )
    for pattern, field in checks:
        if pattern.search(lowered):
            actual = facts[field]
            return {
                "status": "consistent_on_checked_field" if actual > 0 else "contradicted",
                "check": field,
                "detail": f"structured_count={actual}",
            }
    return {
        "status": "not_applicable",
        "check": "none",
        "detail": "Claim requires commentary or finer-grained semantic evidence.",
    }
