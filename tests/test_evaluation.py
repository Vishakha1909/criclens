import pytest

from criclens.evaluation import claim_label_rates, classification_report, cohen_kappa


def test_cohen_kappa_perfect_and_partial_agreement() -> None:
    assert cohen_kappa(["a", "b"], ["a", "b"]) == 1.0
    assert cohen_kappa(["a", "a", "b", "b"], ["a", "b", "b", "b"]) == pytest.approx(0.5)


def test_cohen_kappa_rejects_unpaired_labels() -> None:
    with pytest.raises(ValueError, match="equal length"):
        cohen_kappa(["a"], ["a", "b"])


def test_classification_report_keeps_minority_errors_visible() -> None:
    report = classification_report(
        ["supported", "supported", "unsupported", "contradicted"],
        ["supported", "supported", "supported", "contradicted"],
        labels=["supported", "unsupported", "contradicted"],
    )

    assert report["accuracy"] == 0.75
    assert report["per_class"]["unsupported"]["recall"] == 0.0
    assert report["confusion_matrix"]["unsupported"]["supported"] == 1
    assert report["macro_f1"] < report["accuracy"]


def test_claim_label_rates_use_only_eligible_claims_for_faithfulness() -> None:
    report = claim_label_rates(
        ["supported", "unsupported", "not_verifiable", "needs_split"]
    )

    assert report["total_claims"] == 4
    assert report["eligible_claims"] == 2
    assert report["supported_rate"] == 0.5
    assert report["not_verifiable_fraction_all_claims"] == 0.25
