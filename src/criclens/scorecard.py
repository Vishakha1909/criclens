"""Deterministic over recaps and delivery-level evidence."""

from __future__ import annotations

import json


def build_recap(window: dict) -> dict:
    """Generate an over recap from aligned Cricsheet fields alone."""
    window_id = window["window_id"]
    if window["window_type"] != "over" or window["structured_alignment_status"] != "exact_event_keys":
        raise ValueError(f"{window_id}: expected an exactly aligned over")
    events = sorted(json.loads(window["structured_evidence"]), key=lambda event: event["event_sequence"])
    ids = [event["source_record_id"] for event in events]
    sequences = [event["event_sequence"] for event in events]
    if (
        not events
        or len(ids) != len(set(ids))
        or len(events) != window["event_count"]
        or sequences != list(range(window["first_event_sequence"], window["last_event_sequence"] + 1))
    ):
        raise ValueError(f"{window_id}: incomplete or duplicate delivery evidence")
    for event in events:
        label = str(event["delivery_label"])
        if (
            str(event["match_id"]) != str(window["match_id"])
            or event["innings_number"] != window["innings_number"]
            or label.partition(".")[0] != str(window["start_over"])
            or not 0 <= event["runs_batter"] <= event["runs_total"]
            or any(type(event[field]) is not bool for field in ("is_wicket", "is_wide", "is_no_ball"))
        ):
            raise ValueError(f"{window_id}: inconsistent structured delivery {label}")

    claims = []

    def add(kind: str, sentence: str, evidence: list[dict]) -> None:
        claims.append({
            "kind": kind,
            "text": sentence,
            "source_record_ids": [event["source_record_id"] for event in evidence],
        })

    total = sum(event["runs_total"] for event in events)
    add("over_total", f"The over yielded {total} {'run' if total == 1 else 'runs'}.", events)
    for kind, field, singular, plural in (
        ("wickets", "is_wicket", "One delivery had a recorded wicket.", "{} deliveries had recorded wickets."),
        ("wides", "is_wide", "One delivery was a wide.", "{} deliveries were wides."),
        ("no_balls", "is_no_ball", "One delivery was a no-ball.", "{} deliveries were no-balls."),
    ):
        matching = [event for event in events if event[field]]
        if matching:
            add(kind, singular if len(matching) == 1 else plural.format(len(matching)), matching)
    for runs, word in ((6, "Six"), (4, "Four")):
        matching = [event for event in events if event["runs_batter"] == runs]
        if matching:
            sentence = (
                f"{word} batter runs came from one delivery."
                if len(matching) == 1
                else f"{word} batter runs came from each of {len(matching)} deliveries."
            )
            add(f"batter_runs_{runs}", sentence, matching)
    summary = " ".join(claim["text"] for claim in claims)
    return {"window_id": window_id, "summary": summary, "word_count": len(summary.split()), "claims": claims}


def render_recap_card(recap: dict, window: dict) -> str:
    """Render a standalone Markdown card with internal delivery links."""
    events = sorted(json.loads(window["structured_evidence"]), key=lambda event: event["event_sequence"])
    links = {
        event["source_record_id"]: f"[{event['delivery_label']}"
        f"{('#' + str(event['delivery_occurrence'])) if event['delivery_occurrence'] > 1 else ''}]"
        f"(#delivery-{event['event_sequence']})"
        for event in events
    }
    lines = [
        "# CricLens over recap", "",
        f"Match {window['match_id']} · innings {window['innings_number']} · "
        f"over {window['start_over']} (zero-based)", "",
        recap["summary"], "", "## Claim evidence", "",
    ]
    for claim in recap["claims"]:
        evidence = ", ".join(links[record_id] for record_id in claim["source_record_ids"])
        lines.append(f"- {claim['text']} Cricsheet deliveries {evidence}.")
    lines.extend(["", "## Cricsheet delivery records", ""])
    for event in events:
        lines.extend([
            f"### Delivery {event['event_sequence']}", "",
            f"Ball `{event['delivery_label']}`, occurrence {event['delivery_occurrence']}. "
            f"{event['runs_total']} total runs, {event['runs_batter']} batter runs. "
            f"Wicket: {event['is_wicket']}. Wide: {event['is_wide']}. No-ball: {event['is_no_ball']}.", "",
            f"Record ID `{event['source_record_id']}`.", "",
        ])
    return "\n".join(lines)
