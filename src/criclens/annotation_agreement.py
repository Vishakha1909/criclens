"""Agreement helpers for independently produced information-unit annotations."""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from typing import Any

from criclens.evaluation import cohen_kappa


@dataclass(frozen=True)
class AnnotationUnit:
    """One annotated atomic information unit."""

    unit_id: str
    window_id: str
    annotator_id: str
    text: str
    unit_type: str
    relation: str
    evidence: str
    factual_status: str
    delivery_id: str
    salience: str

    @property
    def alignment_key(self) -> tuple[str, str, str]:
        """Return the conservative exact-evidence alignment key."""

        return self.window_id, self.delivery_id, self.evidence


def _index_unique(
    units: Iterable[AnnotationUnit],
) -> tuple[dict[tuple[str, str, str], AnnotationUnit], list[tuple[str, str, str]]]:
    grouped: dict[tuple[str, str, str], list[AnnotationUnit]] = defaultdict(list)
    for unit in units:
        grouped[unit.alignment_key].append(unit)
    duplicates = sorted(key for key, values in grouped.items() if len(values) > 1)
    unique = {key: values[0] for key, values in grouped.items() if len(values) == 1}
    return unique, duplicates


def _redacted_alignment_keys(
    keys: Iterable[tuple[str, str, str]],
) -> list[dict[str, str]]:
    """Serialize duplicate keys without redistributing commentary evidence."""

    return [
        {
            "window_id": window_id,
            "delivery_id": delivery_id,
            "evidence_sha256": hashlib.sha256(evidence.encode("utf-8")).hexdigest(),
        }
        for window_id, delivery_id, evidence in keys
    ]


def _label_agreement(
    pairs: list[tuple[AnnotationUnit, AnnotationUnit]], field: str
) -> dict[str, Any]:
    left = [getattr(a, field) for a, _ in pairs]
    right = [getattr(b, field) for _, b in pairs]
    return _sequence_agreement(left, right)


def _sequence_agreement(left: list[str], right: list[str]) -> dict[str, Any]:
    if len(left) != len(right) or not left:
        raise ValueError("Agreement requires non-empty paired labels")
    observed = sum(a == b for a, b in zip(left, right, strict=True)) / len(left)
    categories = sorted(set(left) | set(right))
    if len(categories) == 1:
        kappa = None
        reason = "undefined because every aligned item has the same label"
    else:
        kappa = cohen_kappa(left, right)
        reason = None
    return {
        "observed_agreement": observed,
        "cohen_kappa": kappa,
        "kappa_note": reason,
        "categories": categories,
        "counts_a": dict(sorted(Counter(left).items())),
        "counts_b": dict(sorted(Counter(right).items())),
    }


def _aligned_units(
    units_a: list[AnnotationUnit], units_b: list[AnnotationUnit]
) -> tuple[
    list[tuple[AnnotationUnit, AnnotationUnit]],
    dict[tuple[str, str, str], AnnotationUnit],
    dict[tuple[str, str, str], AnnotationUnit],
    list[tuple[str, str, str]],
    list[tuple[str, str, str]],
]:
    index_a, duplicate_keys_a = _index_unique(units_a)
    index_b, duplicate_keys_b = _index_unique(units_b)
    shared_keys = sorted(index_a.keys() & index_b.keys())
    pairs = [(index_a[key], index_b[key]) for key in shared_keys]
    return pairs, index_a, index_b, duplicate_keys_a, duplicate_keys_b


def build_agreement_report(
    units_a: list[AnnotationUnit], units_b: list[AnnotationUnit]
) -> dict[str, Any]:
    """Align exact evidence spans and calculate conservative pilot agreement."""

    if not units_a or not units_b:
        raise ValueError("Both annotators must have at least one unit")

    pairs, index_a, index_b, duplicate_keys_a, duplicate_keys_b = _aligned_units(
        units_a, units_b
    )
    if not pairs:
        raise ValueError("No units align on window, delivery, and exact evidence span")
    shared_keys = [left.alignment_key for left, _ in pairs]

    matched = len(pairs)
    total_a = len(units_a)
    total_b = len(units_b)
    union = total_a + total_b - matched
    windows = sorted({unit.window_id for unit in units_a + units_b})
    per_window = {}
    for window_id in windows:
        window_a = [unit for unit in units_a if unit.window_id == window_id]
        window_b = [unit for unit in units_b if unit.window_id == window_id]
        per_window[window_id] = {
            "annotator_a_units": len(window_a),
            "annotator_b_units": len(window_b),
            "exact_span_matches": sum(key[0] == window_id for key in shared_keys),
        }

    return {
        "annotator_a_units": total_a,
        "annotator_b_units": total_b,
        "exact_span_matches": matched,
        "exact_span_coverage_a": matched / total_a,
        "exact_span_coverage_b": matched / total_b,
        "exact_span_dice": 2 * matched / (total_a + total_b),
        "exact_span_jaccard": matched / union,
        "exact_claim_text_matches": sum(a.text == b.text for a, b in pairs),
        "duplicate_alignment_keys_a": _redacted_alignment_keys(duplicate_keys_a),
        "duplicate_alignment_keys_b": _redacted_alignment_keys(duplicate_keys_b),
        "label_agreement": {
            field: _label_agreement(pairs, field)
            for field in ("unit_type", "relation", "factual_status", "salience")
        },
        "per_window": per_window,
        "aligned_unit_ids": [
            {"annotator_a": a.unit_id, "annotator_b": b.unit_id}
            for a, b in pairs
        ],
    }


def build_unmatched_analysis(
    units_a: list[AnnotationUnit], units_b: list[AnnotationUnit]
) -> dict[str, Any]:
    """Describe conservative exact-span mismatches without semantic guessing."""

    pairs, _, _, duplicate_a, duplicate_b = _aligned_units(units_a, units_b)
    matched_a = {a.unit_id for a, _ in pairs}
    matched_b = {b.unit_id for _, b in pairs}
    unmatched_a = [unit for unit in units_a if unit.unit_id not in matched_a]
    unmatched_b = [unit for unit in units_b if unit.unit_id not in matched_b]

    def summarize(
        unmatched: list[AnnotationUnit], peers: list[AnnotationUnit]
    ) -> dict[str, Any]:
        peer_deliveries = {(unit.window_id, unit.delivery_id) for unit in peers}
        same_delivery = sum(
            (unit.window_id, unit.delivery_id) in peer_deliveries for unit in unmatched
        )
        return {
            "count": len(unmatched),
            "same_delivery_present_in_peer": same_delivery,
            "delivery_absent_from_peer": len(unmatched) - same_delivery,
            "type_counts": dict(sorted(Counter(unit.unit_type for unit in unmatched).items())),
            "salience_counts": dict(sorted(Counter(unit.salience for unit in unmatched).items())),
        }

    return {
        "definition": "Units not aligned by identical window, delivery occurrence, and evidence span.",
        "annotator_a": summarize(unmatched_a, units_b),
        "annotator_b": summarize(unmatched_b, units_a),
        "duplicate_alignment_keys_a": _redacted_alignment_keys(duplicate_a),
        "duplicate_alignment_keys_b": _redacted_alignment_keys(duplicate_b),
    }


def build_model_consensus_report(
    units_a: list[AnnotationUnit],
    units_b: list[AnnotationUnit],
    model_units: list[AnnotationUnit],
) -> dict[str, Any]:
    """Compare a held-back model decomposition with exact human consensus units."""

    human_pairs, _, _, _, _ = _aligned_units(units_a, units_b)
    if not human_pairs:
        raise ValueError("No exact human consensus units are available")
    human_by_key = {a.alignment_key: (a, b) for a, b in human_pairs}
    model_index, model_duplicates = _index_unique(model_units)
    shared_keys = sorted(human_by_key.keys() & model_index.keys())
    if not shared_keys:
        raise ValueError("The model has no exact-span overlap with human consensus")

    label_agreement = {}
    for field in ("unit_type", "relation", "factual_status", "salience"):
        human_labels = []
        model_labels = []
        for key in shared_keys:
            human_a, human_b = human_by_key[key]
            if getattr(human_a, field) != getattr(human_b, field):
                continue
            human_labels.append(getattr(human_a, field))
            model_labels.append(getattr(model_index[key], field))
        label_agreement[field] = {
            **_sequence_agreement(human_labels, model_labels),
            "human_consensus_items": len(human_labels),
        }

    matched = len(shared_keys)
    return {
        "human_consensus_units": len(human_pairs),
        "model_units": len(model_units),
        "exact_span_matches": matched,
        "human_consensus_coverage": matched / len(human_pairs),
        "model_unit_overlap_fraction": matched / len(model_units),
        "exact_span_dice": 2 * matched / (len(human_pairs) + len(model_units)),
        "duplicate_alignment_keys_model": _redacted_alignment_keys(model_duplicates),
        "label_agreement": label_agreement,
    }


def build_selection_pilot(
    units_a: list[AnnotationUnit],
    units_b: list[AnnotationUnit],
    model_units: list[AnnotationUnit],
    *,
    budget_per_window: int = 3,
) -> dict[str, Any]:
    """Evaluate fixed-budget model-unit selection against human salience consensus."""

    if budget_per_window < 1:
        raise ValueError("Selection budget must be positive")
    human_pairs, _, _, _, _ = _aligned_units(units_a, units_b)
    gold_by_window: dict[str, set[tuple[str, str, str]]] = defaultdict(set)
    for human_a, human_b in human_pairs:
        if human_a.salience == human_b.salience and int(human_a.salience) >= 1:
            gold_by_window[human_a.window_id].add(human_a.alignment_key)

    model_index, duplicate_model_keys = _index_unique(model_units)
    model_order = {
        unit.alignment_key: position for position, unit in enumerate(model_units)
    }
    candidates_by_window: dict[str, list[AnnotationUnit]] = defaultdict(list)
    for key, unit in model_index.items():
        candidates_by_window[key[0]].append(unit)
    for candidates in candidates_by_window.values():
        candidates.sort(key=lambda unit: model_order[unit.alignment_key])

    def select(name: str, candidates: list[AnnotationUnit], gold: set[tuple[str, str, str]]) -> list[AnnotationUnit]:
        if name == "lead":
            ordered = candidates
        elif name == "model_salience":
            ordered = sorted(
                candidates,
                key=lambda unit: (-int(unit.salience), model_order[unit.alignment_key]),
            )
        elif name == "oracle":
            ordered = sorted(
                candidates,
                key=lambda unit: (
                    unit.alignment_key not in gold,
                    model_order[unit.alignment_key],
                ),
            )
        else:
            raise ValueError(f"Unknown selector: {name}")
        return ordered[:budget_per_window]

    selectors = ("lead", "model_salience", "oracle")
    totals = {
        name: {"selected": 0, "covered": 0, "macro_recalls": []}
        for name in selectors
    }
    windows = sorted(gold_by_window)
    extraction_covered = 0
    total_gold = 0
    for window_id in windows:
        gold = gold_by_window[window_id]
        candidates = candidates_by_window.get(window_id, [])
        candidate_keys = {unit.alignment_key for unit in candidates}
        extraction_covered += len(gold & candidate_keys)
        total_gold += len(gold)
        for name in selectors:
            chosen = select(name, candidates, gold)
            chosen_keys = {unit.alignment_key for unit in chosen}
            covered = len(gold & chosen_keys)
            totals[name]["selected"] += len(chosen)
            totals[name]["covered"] += covered
            totals[name]["macro_recalls"].append(covered / len(gold))

    if total_gold == 0:
        raise ValueError("No human-consensus salient units are available")
    results = {}
    for name in selectors:
        selected = totals[name]["selected"]
        covered = totals[name]["covered"]
        macro_recalls = totals[name]["macro_recalls"]
        results[name] = {
            "selected_units": selected,
            "covered_gold_units": covered,
            "micro_precision": covered / selected if selected else 0.0,
            "micro_recall": covered / total_gold,
            "macro_window_recall": sum(macro_recalls) / len(macro_recalls),
        }
    return {
        "budget_per_window": budget_per_window,
        "windows": len(windows),
        "human_consensus_salient_units": total_gold,
        "model_extraction_ceiling_recall": extraction_covered / total_gold,
        "duplicate_alignment_keys_model": _redacted_alignment_keys(
            duplicate_model_keys
        ),
        "selectors": results,
    }


def build_model_error_analysis(
    units_a: list[AnnotationUnit],
    units_b: list[AnnotationUnit],
    model_units: list[AnnotationUnit],
) -> dict[str, Any]:
    """Describe extraction misses, extras, and label confusions conservatively."""

    human_pairs, _, _, _, _ = _aligned_units(units_a, units_b)
    human_by_key = {left.alignment_key: (left, right) for left, right in human_pairs}
    model_index, _ = _index_unique(model_units)
    human_keys = set(human_by_key)
    model_keys = set(model_index)
    shared = sorted(human_keys & model_keys)

    confusions: dict[str, dict[str, int]] = {}
    for field in ("unit_type", "factual_status", "salience"):
        counts: Counter[str] = Counter()
        for key in shared:
            left, right = human_by_key[key]
            if getattr(left, field) != getattr(right, field):
                continue
            counts[f"{getattr(left, field)} -> {getattr(model_index[key], field)}"] += 1
        confusions[field] = dict(sorted(counts.items()))

    missing = [human_by_key[key][0] for key in sorted(human_keys - model_keys)]
    extra = [model_index[key] for key in sorted(model_keys - human_keys)]
    return {
        "human_consensus_units": len(human_keys),
        "exact_model_matches": len(shared),
        "missing_human_consensus_units": len(missing),
        "extra_model_units": len(extra),
        "confusions": confusions,
        "missing_by_type": dict(sorted(Counter(unit.unit_type for unit in missing).items())),
        "missing_by_salience": dict(sorted(Counter(unit.salience for unit in missing).items())),
        "extra_by_type": dict(sorted(Counter(unit.unit_type for unit in extra).items())),
        "extra_by_factual_status": dict(
            sorted(Counter(unit.factual_status for unit in extra).items())
        ),
        "definition": "Exact-span structural analysis; semantically equivalent units with different evidence boundaries remain unmatched.",
    }


def unit_as_dict(unit: AnnotationUnit) -> dict[str, str]:
    """Expose a stable serialization for tests and downstream scripts."""

    return asdict(unit)
