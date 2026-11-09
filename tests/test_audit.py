from pathlib import Path

import pandas as pd
import pytest

from criclens.audit import audit_dataset, discover_data_files, identify_candidate_fields, render_markdown


def test_discovery_is_recursive_and_ignores_unsupported_files(tmp_path: Path) -> None:
    nested = tmp_path / "nested"
    nested.mkdir()
    (tmp_path / "a.csv").write_text("matchID,over,commentary\n1,0.1,hello\n", encoding="utf-8")
    (nested / "b.xlsx").touch()
    (nested / "notes.txt").write_text("not data", encoding="utf-8")

    assert [path.name for path in discover_data_files(tmp_path)] == ["a.csv", "b.xlsx"]


def test_candidate_field_detection() -> None:
    candidates = identify_candidate_fields(["matchID", "inningID", "runningOver", "ballNo", "commentary", "runs"])

    assert candidates == {
        "match": ["matchID"],
        "innings": ["inningID"],
        "over": ["runningOver"],
        "delivery": ["ballNo"],
        "commentary": ["commentary"],
    }


def test_csv_audit_reports_counts_missing_duplicates_and_samples(tmp_path: Path) -> None:
    frame = pd.DataFrame(
        {
            "matchID": [7, 7, 7],
            "inningID": [1, 1, 1],
            "over": ["1.1", "1.1", "bad"],
            "commentary": ["single", "single", None],
        }
    )
    frame.to_csv(tmp_path / "match.csv", index=False)

    audit = audit_dataset(tmp_path, sample_size=1)
    sheet = audit["files"][0]["sheets"][0]

    assert audit["file_count"] == 1
    assert audit["total_rows_across_files"] == 3
    assert sheet["row_count"] == 3
    assert sheet["missing_values"]["commentary"] == 1
    assert sheet["duplicate_row_count"] == 1
    assert len(sheet["sample_records"]) == 1
    issue_types = {issue["type"] for issue in sheet["potential_alignment_issues"]}
    assert "duplicate_rows" in issue_types
    assert "missing_commentary_values" in issue_types
    assert "non_unique_candidate_event_key" in issue_types
    assert "inconsistent_identifier_format" in issue_types

    markdown = render_markdown(audit)
    assert "# Dataset audit" in markdown
    assert "`match.csv`" in markdown


def test_missing_root_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        discover_data_files(tmp_path / "missing")


def test_audit_does_not_expose_absolute_dataset_path(tmp_path: Path) -> None:
    dataset = tmp_path / "portable-dataset"
    dataset.mkdir()
    (dataset / "match.csv").write_text("over,commentary\n0.1,hello\n", encoding="utf-8")

    audit = audit_dataset(dataset)

    assert audit["dataset_root"] == "portable-dataset"
    assert str(tmp_path) not in audit["dataset_root"]


def test_audit_detects_exact_rows_repeated_across_files(tmp_path: Path) -> None:
    content = "matchID,inningID,over,commentary\n1,1,0.1,hello\n"
    (tmp_path / "match.csv").write_text(content, encoding="utf-8")
    (tmp_path / "combined.csv").write_text(content, encoding="utf-8")

    audit = audit_dataset(tmp_path)

    assert audit["cross_file_overlap_pair_count"] == 1
    assert audit["cross_file_overlaps"][0]["shared_row_occurrences"] == 1

