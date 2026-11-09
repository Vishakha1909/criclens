"""Compare two keyed CSV label files and produce JSON and Markdown reports."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from criclens.evaluation import classification_report, cohen_kappa


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path, help="First annotator or gold CSV")
    parser.add_argument("right", type=Path, help="Second annotator or predicted CSV")
    parser.add_argument("--key", required=True, help="Unique record ID column")
    parser.add_argument("--label", required=True, help="Categorical label column")
    parser.add_argument("--labels", help="Comma-separated fixed label order")
    parser.add_argument("--report-json", type=Path, default=Path("reports/label_evaluation.json"))
    parser.add_argument("--report-md", type=Path, default=Path("reports/label_evaluation.md"))
    return parser.parse_args()


def read_labels(path: Path, key: str, label: str) -> dict[str, str]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = {key, label} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} is missing columns: {sorted(missing)}")
        result = {}
        for line_number, row in enumerate(reader, start=2):
            record_id = (row[key] or "").strip()
            value = (row[label] or "").strip()
            if not record_id or not value:
                raise ValueError(f"{path}:{line_number} has an empty key or label")
            if record_id in result:
                raise ValueError(f"{path}:{line_number} duplicates key {record_id!r}")
            result[record_id] = value
    if not result:
        raise ValueError(f"{path} contains no labeled rows")
    return result


def render_markdown(report: dict) -> str:
    lines = [
        "# Label evaluation",
        "",
        f"- Paired records: {report['paired_records']}",
        f"- Cohen's kappa: {report['cohen_kappa']:.4f}",
        f"- Accuracy: {report['classification']['accuracy']:.4f}",
        f"- Macro F1: {report['classification']['macro_f1']:.4f}",
        "",
        "| Label | Precision | Recall | F1 | Support |",
        "|---|---:|---:|---:|---:|",
    ]
    for label in report["classification"]["labels"]:
        scores = report["classification"]["per_class"][label]
        lines.append(
            f"| {label} | {scores['precision']:.4f} | {scores['recall']:.4f} | "
            f"{scores['f1']:.4f} | {scores['support']} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    args = parse_args()
    left = read_labels(args.left, args.key, args.label)
    right = read_labels(args.right, args.key, args.label)
    if set(left) != set(right):
        raise ValueError(
            "Label files must contain identical keys "
            f"(left_only={len(set(left) - set(right))}, right_only={len(set(right) - set(left))})"
        )
    keys = sorted(left)
    left_labels = [left[key] for key in keys]
    right_labels = [right[key] for key in keys]
    label_order = args.labels.split(",") if args.labels else None
    report = {
        "left": args.left.as_posix(),
        "right": args.right.as_posix(),
        "key_column": args.key,
        "label_column": args.label,
        "paired_records": len(keys),
        "cohen_kappa": cohen_kappa(left_labels, right_labels),
        "classification": classification_report(left_labels, right_labels, label_order),
    }
    args.report_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.report_md.write_text(render_markdown(report), encoding="utf-8")
    print(f"Compared {len(keys)} paired labels")
    print(f"JSON: {args.report_json}")
    print(f"Markdown: {args.report_md}")


if __name__ == "__main__":
    main()
