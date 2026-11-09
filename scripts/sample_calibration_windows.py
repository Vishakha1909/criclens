"""Select deterministic Source-A windows for annotation calibration."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from criclens.sampling import STRATUM_ORDER, select_calibration_windows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--windows",
        type=Path,
        default=Path("data/interim/phase2a/pilot_windows.jsonl"),
    )
    parser.add_argument("--per-stratum", type=int, default=2)
    parser.add_argument("--seed", default="criclens-calibration-v1")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/interim/phase2a/calibration_windows.jsonl"),
    )
    parser.add_argument(
        "--report-json",
        type=Path,
        default=Path("reports/calibration_sample_report.json"),
    )
    parser.add_argument(
        "--report-md",
        type=Path,
        default=Path("reports/calibration_sample_report.md"),
    )
    return parser.parse_args()


def render_markdown(report: dict) -> str:
    lines = [
        "# Source-A calibration sample",
        "",
        f"Purpose: {report['purpose']}",
        "",
        f"- Seed: `{report['seed']}`",
        f"- Candidate windows: {report['candidate_windows']}",
        f"- Selected windows: {report['selected_windows']}",
        f"- Requested per stratum: {report['per_stratum_requested']}",
        f"- Stratum precedence: {', '.join(report['stratum_precedence'])}",
        "",
        "| Stratum | Available | Selected |",
        "|---|---:|---:|",
    ]
    for stratum in STRATUM_ORDER:
        lines.append(
            f"| {stratum} | {report['available_by_stratum'][stratum]} | "
            f"{report['selected_by_stratum'][stratum]} |"
        )
    lines.extend(["", "Selected window IDs:", ""])
    lines.extend(f"- `{window_id}`" for window_id in report["selected_window_ids"])
    lines.extend(
        [
            "",
            "This selection must not be reported as multi-source data or a held-out test set.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    args = parse_args()
    windows = pd.read_json(args.windows, lines=True)
    selected, report = select_calibration_windows(windows, args.per_stratum, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    selected.to_json(args.output, orient="records", lines=True, force_ascii=False)
    args.report_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.report_md.write_text(render_markdown(report), encoding="utf-8")
    print(f"Selected {len(selected)} calibration windows: {args.output}")
    print(f"Report: {args.report_md}")


if __name__ == "__main__":
    main()
