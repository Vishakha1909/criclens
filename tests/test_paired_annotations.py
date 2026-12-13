import pytest

from scripts.analyze_paired_annotations import annotation_rows, summarize


def test_annotation_tally_separates_exclusive_support_and_conflicts():
    original = "## 7:i1:o2\nSource evidence\n### Your factual units\n"
    filled = original + (
        "| Fact | Salience | Source A | Cricbuzz | Scorecard | Notes |\n"
        "| Named player | 2 | absent | supported (2.1) | absent | |\n"
        "| Shot direction | 1 | supported (2.2) | contradicted (2.2) | absent | |\n"
    )
    rows = annotation_rows(filled, original)
    results = summarize(rows)
    assert results["all_units"]["categories"] == {"cricbuzz_only": 1, "feed_conflict": 1}
    assert results["essential_units"]["units_supported_by_inputs"]["both_feeds_plus_scorecard"] == 1
    with pytest.raises(ValueError, match="has changed"):
        annotation_rows(filled.replace("Source evidence", "Changed"), original)
