import json
import sys

from scripts import analyze_fallback_experiment as analyzer
from scripts.analyze_fallback_experiment import check_packet_rows


def test_preflight_flags_blank_labels_and_matching_edits_in_returned_copies():
    packet = {"windows": [{
        "window_id": "window",
        "consensus_salient_units": [{"gold_unit_id": "g1", "text": "Unit", "salience": 2}],
        "blind_summaries": [{
            "blind_summary_id": "summary",
            "claims": [{"claim_id": "c1", "text": "Claim"}],
        }],
    }]}
    common = {"window_id": "window", "blind_summary_id": "summary"}
    coverage = [{**common, "gold_unit_id": "g1", "consensus_unit": "Unit", "salience": "2", "present": "yes"}]
    claims = [{**common, "claim_id": "c1", "claim_text": "Claim", "support_label": "supported"}]
    assert check_packet_rows(packet, coverage, claims)["ready"]
    coverage[0]["present"] = ""
    claims[0]["claim_text"] = "Edited"
    result = check_packet_rows(packet, coverage, claims)
    assert not result["ready"]
    assert result["coverage"]["blank_labels"] == 1
    assert result["claims"]["missing_or_changed_rows"] == 1
    assert result["claims"]["unexpected_or_changed_rows"] == 1


def test_single_annotator_writes_metrics_without_agreement(monkeypatch, tmp_path):
    key_path = tmp_path / "key.json"
    key_path.write_text(json.dumps({"system_by_blind_id": {
        "w-a": "direct", "w-b": "unit_pipeline",
    }}), encoding="utf-8")
    coverage = [
        {"blind_summary_id": label, "window_id": "window", "gold_unit_id": "g1", "present": present}
        for label, present in (("w-a", "yes"), ("w-b", "no"))
    ]
    claims = [
        {"blind_summary_id": label, "window_id": "window", "claim_id": label,
         "support_label": "supported", "matched_gold_unit_id": "", "duplicate_of": ""}
        for label in ("w-a", "w-b")
    ]
    report = tmp_path / "result.json"
    markdown = tmp_path / "result.md"
    monkeypatch.setattr(analyzer, "read_workbook", lambda path: (coverage, claims))
    monkeypatch.setattr(sys, "argv", [
        "analyze_fallback_experiment.py", "fixture.xlsx", "--key", str(key_path),
        "--json", str(report), "--markdown", str(markdown),
    ])
    analyzer.main()
    result = json.loads(report.read_text(encoding="utf-8"))
    assert result["annotator_count"] == 1
    assert result["agreement"] is None
    assert result["annotator_a"]["direct"]["salient_unit_recall"] == 1
    assert "one annotator" in markdown.read_text(encoding="utf-8")
