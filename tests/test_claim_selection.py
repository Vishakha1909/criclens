import json

from criclens.claim_selection import evidence_filter, select
from criclens.commentary_claims import enrich_claims
from scripts import run_claim_selection
from scripts.run_claim_selection import validate_claims


def candidate(claim_id, text, field, value, *, source="A1", ball="49.2#1", salience=2):
    return {"id": claim_id, "ball": ball, "source_id": source, "quote": text, "text": text,
            "field": field, "value": value, "salience": salience}


def test_evidence_filter_keeps_common_and_unique_facts_and_logs_conflicts():
    claims = [
        candidate("a", "Two runs", "team_runs", "2"),
        candidate("b", "They take two", "team_runs", "2", source="B1"),
        candidate("c", "Three runs", "team_runs", "3", source="B1"),
        candidate("d", "Shot to mid on", "shot_direction", "mid on"),
        candidate("e", "Shot to deep midwicket", "shot_direction", "deep midwicket", source="B1"),
        candidate("f", "Bracewell mistimed the shot", "detail", "", source="B1"),
        candidate("g", "Wide", "wide", "1", ball="49.2#2"),
    ]
    eligible, decisions = evidence_filter(claims, {"49.2#1": {"runs_total": 2, "is_wide": False}})
    assert [claim["id"] for claim in eligible] == ["a", "f", "g"]
    assert [evidence["source_id"] for evidence in eligible[0]["evidence"]] == ["A1", "B1"]
    assert [item["status"] for item in decisions] == [
        "scorecard_match", "scorecard_mismatch", "unresolved_conflict", "unresolved_conflict",
        "commentary_supported", "commentary_supported",
    ]


def test_mmr_prefers_different_content_with_stable_ties():
    claims = [
        candidate("a", "They scored two runs", "team_runs", "2"),
        candidate("b", "They scored two runs", "batter_runs", "2"),
        candidate("c", "Bracewell mistimed the shot", "detail", ""),
    ]
    assert [claim["id"] for claim in select(claims, limit=2)] == ["a", "c"]


def test_quote_validation_keeps_delivery_occurrence_and_rejects_unmatched_quotes():
    evidence = {"B1": {"ball": "49.2#2", "text": "Shot to mid-on"}}
    valid = candidate("a", "Shot to mid-on", "shot_direction", "mid-on", source="B1")
    invalid = candidate("b", "Shot to cover", "shot_direction", "cover", source="B1")
    claims, rejected = validate_claims([valid, invalid], evidence)
    assert [(row["ball"], row["value"]) for row in claims] == [("49.2#2", "mid on")]
    assert rejected[0]["reason"] == "missing_or_unmatched_quote"


def test_compact_extraction_retains_source_ids(monkeypatch):
    evidence = {
        "A1": {"ball": "0.1#1", "text": "A wide outside off"},
        "B1": {"ball": "0.1#1", "text": "One run, wide"},
    }
    response = {"claims": [
        {"i": "A1", "q": "A wide", "t": "Wide", "f": "wide", "v": "1", "s": 2},
        {"i": "B1", "q": "One run", "t": "One team run", "f": "team_runs", "v": "1", "s": 1},
        {"i": "B1", "q": "wide", "t": "Wide", "f": "wide", "v": "1", "s": 2},
    ]}
    monkeypatch.setattr(run_claim_selection, "stream_chat", lambda _: json.dumps(response))
    claims, rejected = run_claim_selection.extract(evidence)
    assert not rejected
    assert [item["source_id"] for item in claims] == ["A1", "B1", "B1"]


def test_leg_bye_count_comes_from_commentary_and_is_never_a_batter_run():
    claim = candidate("a", "One leg-bye", "batter_runs", "2")
    enriched, edits = enrich_claims([claim], {})
    assert (enriched[0]["field"], enriched[0]["value"]) == ("leg_bye", "1")
    assert (claim["field"], claim["value"]) == ("batter_runs", "2")
    assert edits[0]["previous_value"] == "2"
    eligible, log = evidence_filter(enriched, {"49.2#1": {"runs_total": 1, "runs_batter": 0}})
    assert len(eligible) == 1
    assert log[0]["status"] == "commentary_supported"


def test_shot_location_recovers_two_reported_positions_without_guessing():
    evidence = {
        "A2": {"ball": "49.2#1", "text": "He mistimes towards deep midwicket."},
        "B2": {"ball": "49.2#1", "text": "He mistimes it towards mid-on."},
        "A3": {"ball": "49.3#1", "text": "He tries to push it towards cover."},
        "B3": {"ball": "49.3#1", "text": "He hits his boot and the ball goes towards fine leg."},
    }
    enriched, _ = enrich_claims([], evidence)
    assert [(row["source_id"], row["value"]) for row in enriched] == [
        ("A2", "deep midwicket"), ("B2", "mid on"),
    ]
    assert all(row["quote"] in evidence[row["source_id"]]["text"] for row in enriched)
    eligible, log = evidence_filter(enriched, {"49.2#1": {"runs_total": 2}})
    assert not eligible
    assert [row["status"] for row in log] == ["unresolved_conflict", "unresolved_conflict"]


def test_verified_batter_runs_use_scorecard_attribution_not_extractor_prose():
    claim = candidate("a", "Fuller mistimes and scores two", "batter_runs", "2")
    row = {"batter": "Michael Bracewell", "runs_batter": 2, "source_record_id": "odi#49.2"}
    eligible, log = evidence_filter([claim], {"49.2#1": row})

    assert eligible[0]["text"] == "Michael Bracewell scored 2 batter runs on ball 49.2"
    assert eligible[0]["scorecard_record_id"] == "odi#49.2"
    assert eligible[0]["evidence"] == [{"source_id": "A1", "quote": claim["quote"]}]
    assert log[0]["status"] == "scorecard_match"
