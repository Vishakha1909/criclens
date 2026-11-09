import pytest

from criclens.validation import (
    validate_direct_summary,
    validate_information_units,
    validate_judge_output,
)


def test_validate_direct_summary() -> None:
    validate_direct_summary({"summary": "A concise summary.", "used_source_ids": ["source_a"]})
    with pytest.raises(ValueError, match="unknown or duplicate"):
        validate_direct_summary({"summary": "Text", "used_source_ids": ["source_c"]})


def test_validate_information_units() -> None:
    validate_information_units(
        {
            "units": [
                {
                    "unit_id": "u1",
                    "unit_text": "The batter scores four runs.",
                    "unit_type": "delivery_outcome",
                    "source_relations": {"source_a": "explicit", "source_b": "not_present"},
                    "evidence": {"source_a": ["four"], "source_b": []},
                    "salience": 1,
                    "uncertainty": None,
                }
            ]
        }
    )


def test_validate_judge_output_rejects_bad_confidence() -> None:
    payload = {
        "claims": [
            {
                "claim_id": "c1",
                "claim_text": "The batter scores four runs.",
                "label": "supported",
                "source_evidence_ids": ["a1"],
                "quoted_evidence": ["four"],
                "structured_evidence_ids": ["e1"],
                "rationale": "The source and event record agree.",
                "confidence": 1.2,
                "insufficient_evidence": False,
            }
        ]
    }
    with pytest.raises(ValueError, match="confidence"):
        validate_judge_output(payload)
