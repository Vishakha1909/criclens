"""Analyze agreement between two CricLens annotation workbooks."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from criclens.annotation_agreement import (
    AnnotationUnit,
    build_agreement_report,
    build_model_consensus_report,
    build_selection_pilot,
    build_unmatched_analysis,
)


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def load_units(path: Path) -> list[AnnotationUnit]:
    """Read populated units without modifying the workbook."""

    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook["Unit annotations"]
        units = []
        for row in sheet.iter_rows(min_row=7, max_col=11, values_only=True):
            if not _text(row[3]):
                continue
            required = row[:10]
            if any(not _text(value) for value in required):
                raise ValueError(f"Incomplete populated annotation row in {path.name}")
            units.append(
                AnnotationUnit(
                    unit_id=_text(row[0]),
                    window_id=_text(row[1]),
                    annotator_id=_text(row[2]),
                    text=_text(row[3]),
                    unit_type=_text(row[4]),
                    relation=_text(row[5]),
                    evidence=_text(row[6]),
                    factual_status=_text(row[7]),
                    delivery_id=_text(row[8]),
                    salience=_text(row[9]),
                )
            )
        return units
    finally:
        workbook.close()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _percent(value: float) -> str:
    return f"{100 * value:.1f}%"


def render_markdown(
    report: dict[str, Any], input_a: Path, input_b: Path, model_path: Path | None
) -> str:
    labels = report["label_agreement"]
    lines = [
        "# CricLens calibration agreement",
        "",
        "Status: Source-A-only calibration result, not final multi-source evaluation.",
        "",
        "## Provenance",
        "",
        "On 2026-11-16, the project lead stated that the two workbooks were completed independently by two human annotators. This is a user-provided attestation and was not independently verified from workbook metadata.",
        "",
        f"- Annotator A file: `{input_a.name}` (SHA-256 `{sha256(input_a)}`)",
        f"- Annotator B file: `{input_b.name}` (SHA-256 `{sha256(input_b)}`)",
        "- Original workbooks were read without modification and remain local because commentary redistribution rights are not established.",
        "",
        "## Conservative alignment result",
        "",
        f"- Annotator A units: {report['annotator_a_units']}",
        f"- Annotator B units: {report['annotator_b_units']}",
        f"- Exact evidence-span matches: {report['exact_span_matches']}",
        f"- Exact-span Dice agreement: {_percent(report['exact_span_dice'])}",
        f"- Exact-span Jaccard agreement: {_percent(report['exact_span_jaccard'])}",
        f"- A units with an exact match: {_percent(report['exact_span_coverage_a'])}",
        f"- B units with an exact match: {_percent(report['exact_span_coverage_b'])}",
        f"- Ambiguous duplicate alignment keys excluded: A={len(report['duplicate_alignment_keys_a'])}, B={len(report['duplicate_alignment_keys_b'])}",
        "",
        "A match requires the same window ID, delivery occurrence, and exact evidence span. Semantically equivalent units with different evidence boundaries remain unmatched; therefore these are conservative boundary-agreement figures.",
        "",
        "## Labels on aligned units",
        "",
        "| Field | Observed agreement | Cohen's kappa |",
        "|---|---:|---:|",
    ]
    for field in ("unit_type", "relation", "factual_status", "salience"):
        item = labels[field]
        kappa = "undefined (no variance)" if item["cohen_kappa"] is None else f"{item['cohen_kappa']:.3f}"
        lines.append(f"| {field.replace('_', ' ').title()} | {_percent(item['observed_agreement'])} | {kappa} |")
    unmatched = report["unmatched_analysis"]
    lines.extend(
        [
            "",
            "## Unmatched-unit analysis",
            "",
            "| Annotator | Unmatched units | Same delivery represented by peer | Delivery absent from peer |",
            "|---|---:|---:|---:|",
            f"| A | {unmatched['annotator_a']['count']} | {unmatched['annotator_a']['same_delivery_present_in_peer']} | {unmatched['annotator_a']['delivery_absent_from_peer']} |",
            f"| B | {unmatched['annotator_b']['count']} | {unmatched['annotator_b']['same_delivery_present_in_peer']} | {unmatched['annotator_b']['delivery_absent_from_peer']} |",
            "",
            f"- Annotator A unmatched types: {unmatched['annotator_a']['type_counts']}; salience: {unmatched['annotator_a']['salience_counts']}.",
            f"- Annotator B unmatched types: {unmatched['annotator_b']['type_counts']}; salience: {unmatched['annotator_b']['salience_counts']}.",
            "",
            "These categories are structural diagnostics, not adjudicated semantic error labels. A same-delivery mismatch may reflect a different boundary, a different proposition, or an omitted detail.",
        ]
    )
    if model_path is not None:
        model = report["model_comparison"]
        lines.extend(
            [
                "",
                "## Held-back model diagnostic",
                "",
                f"The held-back workbook contains {model['model_units']} model units. It was generated in Codex with `{report['model_provenance']['model_id']}` on {report['model_provenance']['run_date']} and was not shown to the humans before their files were locked. Exact conversational prompt text, sampling parameters, and a seed were not frozen, so this is an exploratory diagnostic rather than a reproducible final model baseline.",
                "",
                f"- Exact matches to {model['human_consensus_units']} human-consensus spans: {model['exact_span_matches']}",
                f"- Human-consensus span coverage: {_percent(model['human_consensus_coverage'])}",
                f"- Exact-span Dice against human consensus: {_percent(model['exact_span_dice'])}",
                "",
                "| Field | Human-consensus items | Observed agreement | Cohen's kappa |",
                "|---|---:|---:|---:|",
            ]
        )
        for field in ("unit_type", "relation", "factual_status", "salience"):
            item = model["label_agreement"][field]
            kappa = "undefined" if item["cohen_kappa"] is None else f"{item['cohen_kappa']:.3f}"
            lines.append(
                f"| {field.replace('_', ' ').title()} | {item['human_consensus_items']} | {_percent(item['observed_agreement'])} | {kappa} |"
            )
        selection = report["selection_pilot"]
        lines.extend(
            [
                "",
                "## Fixed-budget selection pilot",
                "",
                f"Each policy selects at most {selection['budget_per_window']} extracted units per window. The target contains {selection['human_consensus_salient_units']} exact-span human-consensus units with agreed salience of 1 or 2 across {selection['windows']} windows.",
                "",
                "| Policy | Selected | Covered target units | Precision | Micro recall | Macro window recall |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for policy in ("lead", "model_salience", "oracle"):
            item = selection["selectors"][policy]
            lines.append(
                f"| {policy.replace('_', ' ').title()} | {item['selected_units']} | {item['covered_gold_units']} | {_percent(item['micro_precision'])} | {_percent(item['micro_recall'])} | {_percent(item['macro_window_recall'])} |"
            )
        lines.extend(
            [
                "",
                f"The model extractor's ceiling recall before budgeted selection is {_percent(selection['model_extraction_ceiling_recall'])}. The oracle ranks only among units the model already extracted; it does not add missing claims.",
            ]
        )
    lines.extend(
        [
            "",
            "Cohen's kappa is calculated only after exact-span alignment. It is not calculated row-by-row across independently selected unit lists. Human-human relation kappa is undefined because both humans use the same single label for every aligned unit.",
            "",
            "## Limitations and next action",
            "",
            "- This calibration uses one commentary source and eight windows; it does not test multi-source complementarity.",
            "- Exact-span matching undercounts semantic matches with different boundaries.",
            "- One repeated evidence key was excluded from automatic one-to-one alignment and requires adjudication.",
            "- The next defensible step is human adjudication of the unmatched units while preserving both original workbooks, followed by freezing the annotation guidelines.",
            "- The held-back model comparison is diagnostic only because its complete run configuration was not frozen.",
            "- Do not present these calibration figures as final held-out evaluation results.",
            "",
        ]
    )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("annotator_a", type=Path)
    parser.add_argument("annotator_b", type=Path)
    parser.add_argument("--json", type=Path, default=Path("reports/calibration_agreement.json"))
    parser.add_argument("--markdown", type=Path, default=Path("reports/calibration_agreement.md"))
    parser.add_argument("--model", type=Path)
    parser.add_argument("--model-id", default="unrecorded")
    parser.add_argument("--model-run-date", default="unrecorded")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    units_a = load_units(args.annotator_a)
    units_b = load_units(args.annotator_b)
    report = build_agreement_report(units_a, units_b)
    report["unmatched_analysis"] = build_unmatched_analysis(units_a, units_b)
    report["inputs"] = {
        "annotator_a": {"name": args.annotator_a.name, "sha256": sha256(args.annotator_a)},
        "annotator_b": {"name": args.annotator_b.name, "sha256": sha256(args.annotator_b)},
    }
    if args.model is not None:
        model_units = load_units(args.model)
        report["model_comparison"] = build_model_consensus_report(
            units_a, units_b, model_units
        )
        report["selection_pilot"] = build_selection_pilot(
            units_a, units_b, model_units, budget_per_window=3
        )
        report["model_provenance"] = {
            "name": args.model.name,
            "sha256": sha256(args.model),
            "model_id": args.model_id,
            "run_date": args.model_run_date,
            "limitations": "Exact conversational prompt, sampling parameters, and seed were not frozen.",
        }
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.markdown.write_text(
        render_markdown(report, args.annotator_a, args.annotator_b, args.model),
        encoding="utf-8",
    )
    print(json.dumps({key: report[key] for key in ("annotator_a_units", "annotator_b_units", "exact_span_matches", "exact_span_dice", "exact_span_jaccard")}, indent=2))


if __name__ == "__main__":
    main()
