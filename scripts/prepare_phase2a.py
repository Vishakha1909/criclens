"""Normalize source A and compare selected matches with Cricsheet."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from criclens.normalize import (
    compare_deliveries,
    load_cricsheet_match,
    normalize_cricsheet_match,
    normalize_source_a_file,
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare the CricLens Phase 2A structured-data pilot.")
    parser.add_argument("--config", type=Path, default=Path("config/pilot_matches.json"))
    parser.add_argument(
        "--source-a-root",
        type=Path,
        default=Path("data/raw/Cricket-Ball-By-Ball-Commentary-Datasets"),
    )
    parser.add_argument("--cricsheet-root", type=Path, default=Path("data/raw/cricsheet"))
    parser.add_argument("--interim-root", type=Path, default=Path("data/interim/phase2a"))
    parser.add_argument("--report-json", type=Path, default=Path("reports/phase2a_alignment_report.json"))
    parser.add_argument("--report-md", type=Path, default=Path("reports/phase2a_alignment_report.md"))
    return parser.parse_args()


def render_markdown(report: dict) -> str:
    lines = [
        "# Phase 2A structured-data alignment report",
        "",
        f"Generated (UTC): `{report['generated_at_utc']}`",
        "",
        "These matches are engineering smoke tests, not the final experimental sample.",
        "No second commentary source is represented here.",
        "",
        "| Match ID | Source-A rows | Cricsheet rows | Matched | A only | Cricsheet only | Missing commentary |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for match in report["matches"]:
        result = match["comparison"]
        lines.append(
            f"| {match['match_id']} | {result['source_a_rows']} | {result['cricsheet_rows']} | "
            f"{result['matched_rows']} | {result['source_a_only_rows']} | "
            f"{result['cricsheet_only_rows']} | {result['commentary_missing_rows']} |"
        )
    lines.extend(["", "## Field agreement on matched deliveries", ""])
    for match in report["matches"]:
        lines.append(f"### Match `{match['match_id']}`")
        lines.append("")
        for field, counts in match["comparison"]["field_agreement"].items():
            lines.append(f"- `{field}`: {counts['agree']} agree; {counts['disagree']} disagree")
        lines.append("")
    lines.extend(["## Event coverage in source A", ""])
    for match in report["matches"]:
        counts = match["comparison"]["source_a_event_counts"]
        lines.append(
            f"- `{match['match_id']}`: {counts['boundaries']} boundaries, {counts['wickets']} wickets, "
            f"{counts['wides']} wides, {counts['no_balls']} no-balls, and "
            f"{counts['repeated_label_rows']} repeated-label rows."
        )
    lines.append("")
    lines.extend(
        [
            "## Interpretation",
            "",
            "Alignment uses `(match_id, innings_number, delivery_label, occurrence)`.",
            "The occurrence component distinguishes repeated labels caused by wides and no-balls.",
            "Disagreements are retained as evidence and are not silently corrected.",
            "Exact structured agreement does not establish commentary provenance or source independence.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    args = parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    args.interim_root.mkdir(parents=True, exist_ok=True)
    matches = []
    archives = {}
    for item in config["matches"]:
        match_id = item["match_id"]
        source_path = args.source_a_root / item["source_a_file"]
        archive_path = args.cricsheet_root / item["cricsheet_archive"]
        archives[item["cricsheet_archive"]] = {
            "path": archive_path.as_posix(),
            "sha256": sha256(archive_path),
            "size_bytes": archive_path.stat().st_size,
        }

        source_a = normalize_source_a_file(source_path, root=args.source_a_root)
        cricsheet_data = load_cricsheet_match(archive_path, match_id)
        cricsheet = normalize_cricsheet_match(cricsheet_data, match_id, archive_path.name)
        if set(source_a["match_id"]) != {match_id}:
            raise ValueError(f"Configured match ID {match_id} does not match {source_path}")

        source_output = args.interim_root / f"{match_id}_source_a.csv"
        cricsheet_output = args.interim_root / f"{match_id}_cricsheet.csv"
        source_a.to_csv(source_output, index=False)
        cricsheet.to_csv(cricsheet_output, index=False)
        matches.append(
            {
                **item,
                "source_a_sha256": sha256(source_path),
                "source_a_normalized": str(source_output.as_posix()),
                "cricsheet_normalized": str(cricsheet_output.as_posix()),
                "comparison": compare_deliveries(source_a, cricsheet),
            }
        )

    report = {
        "report_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "config": str(args.config.as_posix()),
        "purpose": config["purpose"],
        "cricsheet_archives": archives,
        "matches": matches,
    }
    args.report_json.parent.mkdir(parents=True, exist_ok=True)
    args.report_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.report_md.write_text(render_markdown(report), encoding="utf-8")
    print(f"Prepared {len(matches)} matches in {args.interim_root}")
    print(f"JSON: {args.report_json}")
    print(f"Markdown: {args.report_md}")


if __name__ == "__main__":
    main()

