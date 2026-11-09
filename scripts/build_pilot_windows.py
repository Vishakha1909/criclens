"""Build one-over pilot windows from Phase 2A normalized records."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from criclens.windows import build_over_windows, summarize_windows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build source-A pilot windows for CricLens.")
    parser.add_argument("--config", type=Path, default=Path("config/pilot_matches.json"))
    parser.add_argument("--interim-root", type=Path, default=Path("data/interim/phase2a"))
    parser.add_argument(
        "--windows-output",
        type=Path,
        default=Path("data/interim/phase2a/pilot_windows.jsonl"),
    )
    parser.add_argument(
        "--annotation-output",
        type=Path,
        default=Path("data/interim/phase2a/annotation_windows.csv"),
    )
    parser.add_argument("--report-json", type=Path, default=Path("reports/pilot_window_report.json"))
    parser.add_argument("--report-md", type=Path, default=Path("reports/pilot_window_report.md"))
    return parser.parse_args()


def render_markdown(report: dict) -> str:
    lines = [
        "# Pilot window construction report",
        "",
        f"Generated (UTC): `{report['generated_at_utc']}`",
        "",
        "These are one-source preparation artifacts, not aligned commentary pairs.",
        "Source-B fields are deliberately empty pending a permitted independent source.",
        "No commentary text is included in this report.",
        "",
        f"- Window definition: {report['window_definition']}",
        f"- Total windows: {report['total_windows']}",
        f"- Total delivery events: {report['total_events']}",
        "",
        "| Match | Windows | Events | Boundary windows | Wicket windows | Extra windows | Quiet windows | Missing commentary events |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for match in report["matches"]:
        lines.append(
            f"| {match['match_id']} | {match['windows']} | {match['events']} | "
            f"{match['windows_with_boundaries']} | {match['windows_with_wickets']} | "
            f"{match['windows_with_extras']} | {match['quiet_windows']} | "
            f"{match['missing_commentary_events']} |"
        )
    lines.extend(
        [
            "",
            "Category counts overlap: an over may contain a boundary, wicket, and extra.",
            "The three matches remain engineering smoke tests and are not the final sample.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    args = parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    frames = []
    for item in config["matches"]:
        match_id = item["match_id"]
        source_a = pd.read_csv(args.interim_root / f"{match_id}_source_a.csv")
        cricsheet = pd.read_csv(args.interim_root / f"{match_id}_cricsheet.csv")
        frames.append(build_over_windows(source_a, cricsheet))
    windows = pd.concat(frames, ignore_index=True)

    args.windows_output.parent.mkdir(parents=True, exist_ok=True)
    windows.to_json(args.windows_output, orient="records", lines=True, force_ascii=False)

    annotation_columns = [
        "window_id",
        "match_id",
        "innings_number",
        "start_over",
        "source_a_commentary_original",
        "source_b_id",
        "source_b_commentary_original",
        "source_b_status",
        "structured_evidence",
        "alignment_label",
        "annotator_id",
        "annotation_notes",
    ]
    annotation = windows.assign(alignment_label="", annotator_id="", annotation_notes="")
    annotation[annotation_columns].to_csv(args.annotation_output, index=False)

    report = summarize_windows(windows)
    report["report_version"] = 1
    report["generated_at_utc"] = datetime.now(timezone.utc).isoformat()
    report["windows_output"] = args.windows_output.as_posix()
    report["annotation_output"] = args.annotation_output.as_posix()
    args.report_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.report_md.write_text(render_markdown(report), encoding="utf-8")
    print(f"Built {len(windows)} one-over windows")
    print(f"Windows: {args.windows_output}")
    print(f"Annotation template: {args.annotation_output}")
    print(f"Report: {args.report_md}")


if __name__ == "__main__":
    main()
