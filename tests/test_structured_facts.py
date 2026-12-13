import pytest

from criclens.structured_facts import check_claim, parse_structured_evidence, structured_window_facts


def test_parse_and_summarize_structured_evidence():
    events = parse_structured_evidence(
        "[18.1] total=1, batter=0; no-ball\n"
        "[18.2] total=4, batter=4\n"
        "[18.3] total=0, batter=0; wicket"
    )
    facts = structured_window_facts(events)
    assert facts == {"runs_total": 5, "fours": 1, "sixes": 0, "wickets": 1, "no_balls": 1, "wides": 0}


def test_claim_checks_are_conservative_and_do_not_confuse_field_positions():
    facts = {"runs_total": 17, "fours": 2, "sixes": 1, "wickets": 1, "no_balls": 1, "wides": 0}
    assert check_claim("The over produced 17 runs.", facts)["status"] == "consistent_on_checked_field"
    assert check_claim("The over produced 16 runs.", facts)["status"] == "contradicted"
    assert check_claim("Kohli was dismissed at wide long-on.", facts)["check"] == "wickets"
    assert check_claim("Kohli hit a six over wide midwicket.", facts)["status"] == "not_applicable"


def test_empty_or_malformed_evidence_fails_closed():
    with pytest.raises(ValueError):
        parse_structured_evidence("")
    with pytest.raises(ValueError):
        parse_structured_evidence("18.1 total four")
