import pytest

from scripts.run_fallback_judge import compare, judge_input, validate_labels


def test_judge_input_excludes_scores_system_names_and_scorecard():
    window = {
        "source_commentary": "Commentary fixture",
        "structured_evidence": "Do not include",
        "human_labels": ["supported"],
        "blind_summaries": [{"system": "direct", "claims": [{"claim_id": "a", "text": "Claim"}]}],
    }
    assert judge_input(window) == {
        "commentary": "Commentary fixture", "claims": [{"claim_id": "a", "text": "Claim"}],
    }
    with pytest.raises(ValueError, match="duplicate"):
        validate_labels([{"claim_id": "a", "label": "supported"}] * 2, {"a"})


def test_comparison_matches_claim_ids_and_preserves_missed_unsupported_claim():
    predictions = {
        "model": "fixture", "model_digest": "test", "packet_sha256": "test",
        "claims": [
            {"claim_id": "b", "label": "supported"},
            {"claim_id": "a", "label": "supported"},
        ],
    }
    result = compare(predictions, [
        {"claim_id": "a", "support_label": "supported"},
        {"claim_id": "b", "support_label": "unsupported"},
    ])
    assert result["count"] == 2
    assert result["accuracy"] == 0.5
    assert result["confusion_matrix"]["unsupported"]["supported"] == 1
