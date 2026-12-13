"""Write a formal held-back model error analysis for the Source-A pilot."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from criclens.annotation_agreement import AnnotationUnit, build_model_error_analysis


def text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def load_units(path: Path) -> list[AnnotationUnit]:
    workbook = load_workbook(path, read_only=False, data_only=True)
    try:
        sheet = workbook["Unit annotations"]
        units = []
        for row in sheet.iter_rows(min_row=7, max_col=11, values_only=True):
            if not text(row[3]):
                continue
            units.append(
                AnnotationUnit(
                    unit_id=text(row[0]), window_id=text(row[1]), annotator_id=text(row[2]),
                    text=text(row[3]), unit_type=text(row[4]), relation=text(row[5]),
                    evidence=text(row[6]), factual_status=text(row[7]), delivery_id=text(row[8]),
                    salience=text(row[9]),
                )
            )
        return units
    finally:
        workbook.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("annotator_a", type=Path)
    parser.add_argument("annotator_b", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("--json", type=Path, default=Path("reports/model_error_analysis.json"))
    parser.add_argument("--markdown", type=Path, default=Path("reports/model_error_analysis.md"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    report = build_model_error_analysis(
        load_units(args.annotator_a), load_units(args.annotator_b), load_units(args.model)
    )
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Held-back model error analysis",
        "",
        "Status: Source-A-only, exact-span structural diagnostic.",
        "",
        f"The model exactly matched {report['exact_model_matches']} of {report['human_consensus_units']} human-consensus units. It missed {report['missing_human_consensus_units']} exact spans and produced {report['extra_model_units']} units without an exact human-consensus span.",
        "",
        "## Extraction errors",
        "",
        f"- Missing by type: {report['missing_by_type']}.",
        f"- Missing by salience: {report['missing_by_salience']}.",
        f"- Extra by type: {report['extra_by_type']}.",
        f"- Extra by factual status: {report['extra_by_factual_status']}.",
        "",
        "## Label confusions on exact matches",
        "",
    ]
    for field, counts in report["confusions"].items():
        lines.append(f"### {field.replace('_', ' ').title()}")
        lines.append("")
        for transition, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"- {transition}: {count}")
        lines.append("")
    lines.extend(
        [
            "## Interpretation",
            "",
            "The largest aligned label errors were player actions labeled as delivery outcomes, commentary-only details upgraded to verified facts, and low-salience details upgraded from 0 to 1. Missing units were mostly player actions and mostly low salience. These counts describe conservative exact-span matches; they do not prove that every unmatched unit is semantically wrong.",
            "",
        ]
    )
    args.markdown.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
