"""Helpers for the Source-A fallback summarization experiment."""

from __future__ import annotations

import random
import statistics
from collections import defaultdict
from collections.abc import Iterable
from typing import Any


SYSTEMS = ("direct", "unit_pipeline")
COVERAGE_CREDIT = {"yes": 1.0, "partial": 0.5, "no": 0.0}
SUPPORT_CREDIT = {
    "supported": 1.0,
    "partial": 0.5,
    "unsupported": 0.0,
    "contradicted": 0.0,
}


def build_blind_key(
    window_ids: Iterable[str], *, seed: int
) -> dict[str, dict[str, str]]:
    """Assign A/B labels within each window using a reproducible seed."""

    rng = random.Random(seed)
    key: dict[str, dict[str, str]] = {}
    for position, window_id in enumerate(window_ids, start=1):
        systems = list(SYSTEMS)
        rng.shuffle(systems)
        key[window_id] = {
            f"W{position:02d}-A": systems[0],
            f"W{position:02d}-B": systems[1],
        }
    return key


def score_annotation_rows(
    coverage_rows: Iterable[dict[str, str]],
    claim_rows: Iterable[dict[str, str]],
    system_by_blind_id: dict[str, str],
) -> dict[str, dict[str, float | int]]:
    """Calculate system metrics from completed coverage and claim labels."""

    coverage_by_system: dict[str, list[dict[str, str]]] = defaultdict(list)
    claims_by_system: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in coverage_rows:
        coverage_by_system[system_by_blind_id[row["blind_summary_id"]]].append(row)
    for row in claim_rows:
        claims_by_system[system_by_blind_id[row["blind_summary_id"]]].append(row)

    report: dict[str, dict[str, float | int]] = {}
    for system in SYSTEMS:
        coverage = coverage_by_system[system]
        claims = claims_by_system[system]
        if not coverage or not claims:
            raise ValueError(f"Missing evaluation rows for {system}")
        present = [row["present"].strip().lower() for row in coverage]
        support = [row["support_label"].strip().lower() for row in claims]
        if any(value not in {"yes", "partial", "no"} for value in present):
            raise ValueError(f"Incomplete or invalid coverage label for {system}")
        if any(
            value not in {"supported", "partial", "unsupported", "contradicted"}
            for value in support
        ):
            raise ValueError(f"Incomplete or invalid support label for {system}")

        total_units = len(coverage)
        total_claims = len(claims)
        matched_claims = sum(bool(row["matched_gold_unit_id"].strip()) for row in claims)
        redundant_claims = sum(bool(row["duplicate_of"].strip()) for row in claims)
        report[system] = {
            "salient_units": total_units,
            "fully_covered_units": present.count("yes"),
            "partially_covered_units": present.count("partial"),
            "salient_unit_recall": present.count("yes") / total_units,
            "salient_unit_recall_partial_credit": sum(
                COVERAGE_CREDIT[value] for value in present
            ) / total_units,
            "claims": total_claims,
            "claims_linked_to_consensus_unit": matched_claims,
            "unit_precision": matched_claims / total_claims,
            "supported_claims": support.count("supported"),
            "supported_claim_rate": support.count("supported") / total_claims,
            "supported_claim_rate_partial_credit": sum(
                SUPPORT_CREDIT[value] for value in support
            ) / total_claims,
            "unsupported_claims": support.count("unsupported")
            + support.count("contradicted"),
            "redundant_claims": redundant_claims,
            "redundancy_rate": redundant_claims / total_claims,
        }
    return report


def score_windows(
    coverage_rows: Iterable[dict[str, str]],
    claim_rows: Iterable[dict[str, str]],
    system_by_blind_id: dict[str, str],
) -> dict[str, dict[str, dict[str, float]]]:
    """Return partial-credit metrics by window and system.

    Window-level estimates prevent windows with more gold units or generated
    claims from silently dominating the experiment.
    """

    coverage_groups: dict[tuple[str, str], list[float]] = defaultdict(list)
    claim_groups: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in coverage_rows:
        system = system_by_blind_id[row["blind_summary_id"]]
        value = row["present"].strip().lower()
        if value not in COVERAGE_CREDIT:
            raise ValueError("Incomplete or invalid coverage label")
        coverage_groups[(row["window_id"], system)].append(COVERAGE_CREDIT[value])
    for row in claim_rows:
        system = system_by_blind_id[row["blind_summary_id"]]
        value = row["support_label"].strip().lower()
        if value not in SUPPORT_CREDIT:
            raise ValueError("Incomplete or invalid support label")
        claim_groups[(row["window_id"], system)].append(row)

    result: dict[str, dict[str, dict[str, float]]] = defaultdict(dict)
    for key, coverage in coverage_groups.items():
        window_id, system = key
        claims = claim_groups.get(key, [])
        if not claims:
            raise ValueError(f"Missing claims for {window_id}/{system}")
        result[window_id][system] = {
            "coverage_recall": statistics.fmean(coverage),
            "support_rate": statistics.fmean(
                SUPPORT_CREDIT[row["support_label"].strip().lower()] for row in claims
            ),
            "unit_precision": statistics.fmean(
                1.0 if row["matched_gold_unit_id"].strip() else 0.0 for row in claims
            ),
            "redundancy_rate": statistics.fmean(
                1.0 if row["duplicate_of"].strip() else 0.0 for row in claims
            ),
        }
    return dict(result)


def paired_window_analysis(
    window_scores: dict[str, dict[str, dict[str, float]]],
    metric: str,
    *,
    seed: int = 5992026,
    bootstrap_samples: int = 10_000,
) -> dict[str, float | int | list[float]]:
    """Estimate unit-minus-direct change with a window bootstrap and sign test."""

    differences = []
    for window_id in sorted(window_scores):
        systems = window_scores[window_id]
        if set(systems) != set(SYSTEMS):
            raise ValueError(f"Window {window_id} does not contain both systems")
        differences.append(systems["unit_pipeline"][metric] - systems["direct"][metric])
    if not differences:
        raise ValueError("At least one paired window is required")

    rng = random.Random(seed)
    boot = []
    for _ in range(bootstrap_samples):
        sample = [rng.choice(differences) for _ in differences]
        boot.append(statistics.fmean(sample))
    boot.sort()
    lower = boot[int(0.025 * bootstrap_samples)]
    upper = boot[min(int(0.975 * bootstrap_samples), bootstrap_samples - 1)]

    nonzero = [value for value in differences if value != 0]
    if nonzero:
        positives = sum(value > 0 for value in nonzero)
        tail = min(positives, len(nonzero) - positives)
        sign_p = min(1.0, 2 * sum(
            _binomial_probability(len(nonzero), k) for k in range(tail + 1)
        ))
    else:
        sign_p = 1.0
    leave_one_out = [
        statistics.fmean(differences[:index] + differences[index + 1 :])
        for index in range(len(differences))
    ] if len(differences) > 1 else [differences[0]]
    full_delta = statistics.fmean(differences)
    direction = 0 if full_delta == 0 else (1 if full_delta > 0 else -1)
    direction_stable = all(
        value == 0 or (1 if value > 0 else -1) == direction for value in leave_one_out
    ) if direction else all(value == 0 for value in leave_one_out)
    return {
        "windows": len(differences),
        "unit_minus_direct": full_delta,
        "bootstrap_95_ci": [lower, upper],
        "two_sided_sign_test_p": sign_p,
        "leave_one_window_out_range": [min(leave_one_out), max(leave_one_out)],
        "direction_stable_when_dropping_one_window": direction_stable,
    }


def _binomial_probability(n: int, k: int) -> float:
    from math import comb

    return comb(n, k) / (2**n)


def label_agreement(left: list[str], right: list[str]) -> dict[str, Any]:
    """Return exact observed agreement for equally ordered label sequences."""

    if len(left) != len(right) or not left:
        raise ValueError("Agreement requires equally sized, non-empty sequences")
    matches = sum(a.strip().lower() == b.strip().lower() for a, b in zip(left, right))
    return {"items": len(left), "matches": matches, "observed_agreement": matches / len(left)}
