"""Dependency-free evaluation helpers for human and judge labels."""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Iterable, Sequence
from typing import Any


CLAIM_LABELS = (
    "supported",
    "contradicted",
    "unsupported",
    "attribution_error",
    "not_verifiable",
    "needs_split",
)


def _paired_labels(
    labels_a: Sequence[Hashable], labels_b: Sequence[Hashable]
) -> list[tuple[Hashable, Hashable]]:
    if len(labels_a) != len(labels_b):
        raise ValueError("Label sequences must have equal length")
    if not labels_a:
        raise ValueError("At least one paired label is required")
    return list(zip(labels_a, labels_b, strict=True))


def cohen_kappa(labels_a: Sequence[Hashable], labels_b: Sequence[Hashable]) -> float:
    """Compute unweighted Cohen's kappa for two complete label sequences."""
    pairs = _paired_labels(labels_a, labels_b)
    total = len(pairs)
    observed = sum(left == right for left, right in pairs) / total
    counts_a = Counter(left for left, _ in pairs)
    counts_b = Counter(right for _, right in pairs)
    categories = counts_a.keys() | counts_b.keys()
    expected = sum((counts_a[label] / total) * (counts_b[label] / total) for label in categories)
    if expected == 1.0:
        return 1.0 if observed == 1.0 else 0.0
    return (observed - expected) / (1.0 - expected)


def classification_report(
    gold: Sequence[Hashable],
    predicted: Sequence[Hashable],
    labels: Sequence[Hashable] | None = None,
) -> dict[str, Any]:
    """Return per-class precision/recall/F1 and an explicit confusion matrix."""
    pairs = _paired_labels(gold, predicted)
    ordered_labels = list(labels) if labels is not None else sorted(
        {item for pair in pairs for item in pair}, key=str
    )
    if len(set(ordered_labels)) != len(ordered_labels):
        raise ValueError("Classification labels must be unique")
    observed_labels = {item for pair in pairs for item in pair}
    missing = observed_labels - set(ordered_labels)
    if missing:
        raise ValueError(f"Observed labels absent from requested label order: {sorted(missing, key=str)}")

    matrix = {
        str(actual): {str(prediction): 0 for prediction in ordered_labels}
        for actual in ordered_labels
    }
    for actual, prediction in pairs:
        matrix[str(actual)][str(prediction)] += 1

    per_class = {}
    f1_values = []
    for label in ordered_labels:
        name = str(label)
        true_positive = matrix[name][name]
        false_positive = sum(matrix[other][name] for other in matrix if other != name)
        false_negative = sum(value for other, value in matrix[name].items() if other != name)
        support = sum(matrix[name].values())
        precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
        recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[name] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": support,
        }
        f1_values.append(f1)

    return {
        "labels": [str(label) for label in ordered_labels],
        "count": len(pairs),
        "accuracy": sum(actual == prediction for actual, prediction in pairs) / len(pairs),
        "macro_f1": sum(f1_values) / len(f1_values) if f1_values else 0.0,
        "per_class": per_class,
        "confusion_matrix": matrix,
    }


def claim_label_rates(labels: Iterable[str]) -> dict[str, Any]:
    """Summarize claim labels while keeping non-verifiable claims visible."""
    values = list(labels)
    if not values:
        raise ValueError("At least one claim label is required")
    unknown = sorted(set(values) - set(CLAIM_LABELS))
    if unknown:
        raise ValueError(f"Unknown claim labels: {unknown}")
    counts = Counter(values)
    eligible = sum(
        counts[label]
        for label in ("supported", "contradicted", "unsupported", "attribution_error")
    )
    eligible_rates = {
        f"{label}_rate": counts[label] / eligible if eligible else None
        for label in ("supported", "contradicted", "unsupported", "attribution_error")
    }
    return {
        "total_claims": len(values),
        "eligible_claims": eligible,
        "counts": {label: counts[label] for label in CLAIM_LABELS},
        **eligible_rates,
        "not_verifiable_fraction_all_claims": counts["not_verifiable"] / len(values),
        "needs_split_fraction_all_claims": counts["needs_split"] / len(values),
    }
