import pytest

from criclens.annotation_agreement import (
    AnnotationUnit,
    build_agreement_report,
    build_model_consensus_report,
    build_model_error_analysis,
    build_selection_pilot,
    build_unmatched_analysis,
)


def unit(
    unit_id: str,
    *,
    evidence: str,
    unit_type: str = "player_action",
    status: str = "not_verifiable",
    salience: str = "1",
    delivery: str = "1.1",
) -> AnnotationUnit:
    return AnnotationUnit(
        unit_id=unit_id,
        window_id="m1:i1:o1",
        annotator_id=unit_id.split(":")[0],
        text=f"claim {unit_id}",
        unit_type=unit_type,
        relation="explicit",
        evidence=evidence,
        factual_status=status,
        delivery_id=delivery,
        salience=salience,
    )


def test_exact_span_alignment_and_label_agreement() -> None:
    left = [unit("a:1", evidence="span one"), unit("a:2", evidence="left only")]
    right = [unit("b:1", evidence="span one"), unit("b:2", evidence="right only")]

    report = build_agreement_report(left, right)

    assert report["exact_span_matches"] == 1
    assert report["exact_span_dice"] == pytest.approx(0.5)
    assert report["exact_span_jaccard"] == pytest.approx(1 / 3)
    assert report["label_agreement"]["unit_type"]["observed_agreement"] == 1.0
    assert report["label_agreement"]["relation"]["cohen_kappa"] is None


def test_different_evidence_boundaries_do_not_align() -> None:
    with pytest.raises(ValueError, match="No units align"):
        build_agreement_report(
            [unit("a:1", evidence="long evidence span")],
            [unit("b:1", evidence="evidence span")],
        )


def test_duplicate_alignment_key_is_excluded_from_all_match_counts() -> None:
    left = [unit("a:1", evidence="shared")]
    right = [unit("b:1", evidence="shared"), unit("b:2", evidence="shared")]

    with pytest.raises(ValueError, match="No units align"):
        build_agreement_report(left, right)


def test_duplicate_diagnostics_hash_commentary_evidence() -> None:
    left = [
        unit("a:1", evidence="shared"),
        unit("a:2", evidence="private evidence", delivery="1.2"),
        unit("a:3", evidence="private evidence", delivery="1.2"),
    ]
    right = [unit("b:1", evidence="shared")]

    report = build_agreement_report(left, right)
    duplicate = report["duplicate_alignment_keys_a"][0]

    assert duplicate["window_id"] == "m1:i1:o1"
    assert duplicate["delivery_id"] == "1.2"
    assert len(duplicate["evidence_sha256"]) == 64
    assert "private evidence" not in str(duplicate)


def test_unmatched_analysis_separates_same_delivery_from_omission() -> None:
    left = [
        unit("a:1", evidence="shared"),
        unit("a:2", evidence="different boundary"),
        unit("a:3", evidence="omitted delivery", delivery="1.2"),
    ]
    right = [unit("b:1", evidence="shared"), unit("b:2", evidence="other claim")]

    report = build_unmatched_analysis(left, right)

    assert report["annotator_a"]["count"] == 2
    assert report["annotator_a"]["same_delivery_present_in_peer"] == 1
    assert report["annotator_a"]["delivery_absent_from_peer"] == 1


def test_model_comparison_uses_only_human_consensus_labels() -> None:
    human_a = [unit("a:1", evidence="shared", salience="2")]
    human_b = [unit("b:1", evidence="shared", salience="2")]
    model = [unit("m:1", evidence="shared", salience="1")]

    report = build_model_consensus_report(human_a, human_b, model)

    assert report["exact_span_matches"] == 1
    assert report["human_consensus_coverage"] == 1.0
    assert report["label_agreement"]["salience"]["observed_agreement"] == 0.0


def test_selection_pilot_compares_lead_salience_and_oracle() -> None:
    human_a = [
        unit("a:1", evidence="gold one", salience="2"),
        unit("a:2", evidence="gold two", salience="1", delivery="1.2"),
    ]
    human_b = [
        unit("b:1", evidence="gold one", salience="2"),
        unit("b:2", evidence="gold two", salience="1", delivery="1.2"),
    ]
    model = [
        unit("m:1", evidence="not gold", salience="0"),
        unit("m:2", evidence="gold two", salience="2", delivery="1.2"),
    ]

    report = build_selection_pilot(human_a, human_b, model, budget_per_window=1)

    assert report["human_consensus_salient_units"] == 2
    assert report["model_extraction_ceiling_recall"] == pytest.approx(0.5)
    assert report["selectors"]["lead"]["micro_recall"] == 0.0
    assert report["selectors"]["model_salience"]["micro_recall"] == pytest.approx(0.5)
    assert report["selectors"]["oracle"]["micro_recall"] == pytest.approx(0.5)


def test_model_error_analysis_counts_missing_extra_and_confusion() -> None:
    left = [
        unit("a:1", evidence="shared", unit_type="player_action", status="not_verifiable", salience="0"),
        unit("a:2", evidence="human only", unit_type="delivery_outcome", salience="2"),
    ]
    right = [
        unit("b:1", evidence="shared", unit_type="player_action", status="not_verifiable", salience="0"),
        unit("b:2", evidence="human only", unit_type="delivery_outcome", salience="2"),
    ]
    model = [
        unit("m:1", evidence="shared", unit_type="delivery_outcome", status="verified", salience="1"),
        unit("m:2", evidence="model only", unit_type="evaluation", status="interpretation", salience="1"),
    ]

    report = build_model_error_analysis(left, right, model)

    assert report["exact_model_matches"] == 1
    assert report["missing_human_consensus_units"] == 1
    assert report["extra_model_units"] == 1
    assert report["confusions"]["unit_type"]["player_action -> delivery_outcome"] == 1
    assert report["confusions"]["factual_status"]["not_verifiable -> verified"] == 1
    assert report["confusions"]["salience"]["0 -> 1"] == 1
