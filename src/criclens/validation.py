"""Strict validators for future model and judge JSON outputs."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from criclens.evaluation import CLAIM_LABELS


SOURCE_RELATIONS = {"explicit", "entailed", "contradicted", "not_present", "uncertain"}
UNIT_TYPES = {
    "delivery_outcome",
    "score_state",
    "player_action",
    "tactical",
    "conditions",
    "context",
    "evaluation",
    "other",
}


def _require_mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} must be an object")
    return value


def _require_exact_keys(value: Mapping[str, Any], keys: set[str], name: str) -> None:
    missing = sorted(keys - set(value))
    extra = sorted(set(value) - keys)
    if missing or extra:
        raise ValueError(f"{name} keys mismatch: missing={missing}, extra={extra}")


def _require_string(value: Any, name: str, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _require_string_list(value: Any, name: str) -> list[str]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{name} must be a list of strings")
    result = list(value)
    if any(not isinstance(item, str) for item in result):
        raise ValueError(f"{name} must be a list of strings")
    return result


def validate_direct_summary(payload: Any) -> None:
    value = _require_mapping(payload, "direct summary")
    _require_exact_keys(value, {"summary", "used_source_ids"}, "direct summary")
    _require_string(value["summary"], "summary")
    sources = _require_string_list(value["used_source_ids"], "used_source_ids")
    if not set(sources) <= {"source_a", "source_b"} or len(sources) != len(set(sources)):
        raise ValueError("used_source_ids contains unknown or duplicate source IDs")


def validate_information_units(payload: Any) -> None:
    value = _require_mapping(payload, "information-unit output")
    _require_exact_keys(value, {"units"}, "information-unit output")
    units = value["units"]
    if isinstance(units, (str, bytes)) or not isinstance(units, Sequence):
        raise ValueError("units must be a list")
    required = {
        "unit_id",
        "unit_text",
        "unit_type",
        "source_relations",
        "evidence",
        "salience",
        "uncertainty",
    }
    seen_ids = set()
    for index, raw_unit in enumerate(units):
        unit = _require_mapping(raw_unit, f"units[{index}]")
        _require_exact_keys(unit, required, f"units[{index}]")
        unit_id = _require_string(str(unit["unit_id"]), f"units[{index}].unit_id")
        if unit_id in seen_ids:
            raise ValueError(f"Duplicate unit_id: {unit_id}")
        seen_ids.add(unit_id)
        _require_string(unit["unit_text"], f"units[{index}].unit_text")
        if unit["unit_type"] not in UNIT_TYPES:
            raise ValueError(f"Invalid unit type: {unit['unit_type']!r}")
        relations = _require_mapping(unit["source_relations"], f"units[{index}].source_relations")
        evidence = _require_mapping(unit["evidence"], f"units[{index}].evidence")
        for nested, name in ((relations, "source_relations"), (evidence, "evidence")):
            _require_exact_keys(nested, {"source_a", "source_b"}, f"units[{index}].{name}")
        if any(relation not in SOURCE_RELATIONS for relation in relations.values()):
            raise ValueError(f"Invalid source relation in units[{index}]")
        _require_string_list(evidence["source_a"], f"units[{index}].evidence.source_a")
        _require_string_list(evidence["source_b"], f"units[{index}].evidence.source_b")
        if unit["salience"] not in (0, 1, 2):
            raise ValueError(f"units[{index}].salience must be 0, 1, or 2")
        if unit["uncertainty"] is not None and not isinstance(unit["uncertainty"], str):
            raise ValueError(f"units[{index}].uncertainty must be a string or null")


def validate_judge_output(payload: Any) -> None:
    value = _require_mapping(payload, "judge output")
    _require_exact_keys(value, {"claims"}, "judge output")
    claims = value["claims"]
    if isinstance(claims, (str, bytes)) or not isinstance(claims, Sequence):
        raise ValueError("claims must be a list")
    required = {
        "claim_id",
        "claim_text",
        "label",
        "source_evidence_ids",
        "quoted_evidence",
        "structured_evidence_ids",
        "rationale",
        "confidence",
        "insufficient_evidence",
    }
    seen_ids = set()
    for index, raw_claim in enumerate(claims):
        claim = _require_mapping(raw_claim, f"claims[{index}]")
        _require_exact_keys(claim, required, f"claims[{index}]")
        claim_id = _require_string(claim["claim_id"], f"claims[{index}].claim_id")
        if claim_id in seen_ids:
            raise ValueError(f"Duplicate claim_id: {claim_id}")
        seen_ids.add(claim_id)
        _require_string(claim["claim_text"], f"claims[{index}].claim_text")
        if claim["label"] not in CLAIM_LABELS:
            raise ValueError(f"Invalid claim label: {claim['label']!r}")
        for field in ("source_evidence_ids", "quoted_evidence", "structured_evidence_ids"):
            _require_string_list(claim[field], f"claims[{index}].{field}")
        _require_string(claim["rationale"], f"claims[{index}].rationale")
        confidence = claim["confidence"]
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise ValueError(f"claims[{index}].confidence must be in [0, 1]")
        if not isinstance(claim["insufficient_evidence"], bool):
            raise ValueError(f"claims[{index}].insufficient_evidence must be boolean")
