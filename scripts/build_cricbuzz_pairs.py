"""Generate local paired overs and an independent annotation packet."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import pandas as pd

from criclens.paired_pilot import build_pairs, select_annotation_windows


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def render_packet(selected: list[dict]) -> str:
    lines = [
        "# CricLens paired commentary annotation", "",
        "Make an independent copy. For each over, list important facts one per row. "
        "For each input mark supported, absent, contradicted, or unclear and add a delivery label "
        "when it supports or contradicts the fact. Mark salience 1 for useful details and 2 for "
        "essential details. Distinguish evidence reported by a feed from scorecard evidence.",
        "",
        "Use the scorecard to verify recorded outcomes. Attribute descriptions of technique, "
        "intent, and fielding to the commentary that supplies them. Record conflicts in Notes.",
        "",
    ]
    for pair in selected:
        lines.extend([f"## {pair['window_id']}", "", "### Source A", "", "```text",
                      pair["source_a_commentary"], "```", "", "### Cricbuzz", "", "```text"])
        lines.extend(f"[{row['delivery_label']}] {row['commentary_original']}"
                     for row in pair["cricbuzz_deliveries"])
        lines.extend(["```", "", "### Cricsheet scorecard", "",
                      "| Ball | Total runs | Batter runs | Flags |",
                      "|---|---:|---:|---|"])
        for event in pair["structured_evidence"]:
            flags = ", ".join(label for field, label in (
                ("is_wide", "wide"), ("is_no_ball", "no-ball"), ("is_wicket", "wicket")
            ) if event[field])
            lines.append(f"| {event['delivery_label']}#{event['delivery_occurrence']} | "
                         f"{event['runs_total']} | {event['runs_batter']} | {flags} |")
        lines.extend(["", "### Your factual units", "",
                      "| Fact | Salience | Source A | Cricbuzz | Scorecard | Notes |",
                      "|---|---:|---|---|---|---|",
                      "| | | | | | |", ""])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--windows", type=Path, default=Path("data/interim/phase2a/pilot_windows.jsonl"))
    parser.add_argument("--calibration", type=Path, default=Path("data/interim/phase2a/calibration_windows.jsonl"))
    parser.add_argument("--provenance", type=Path, action="append", help="Repeat to pair multiple matches")
    parser.add_argument("--output", type=Path, default=Path("data/interim/cricbuzz/paired"))
    parser.add_argument("--seed", type=int, default=5992026)
    args = parser.parse_args()
    provenance_paths = args.provenance or [Path("data/interim/cricbuzz/provenance.json")]
    if len(provenance_paths) > 1 and args.output == parser.get_default("output"):
        parser.error("Use a separate --output directory for multiple matches.")
    windows = read_jsonl(args.windows)
    excluded = {window["window_id"] for window in read_jsonl(args.calibration)}
    pairs = []
    matches = {}
    inputs = [args.windows, args.calibration]
    for path in provenance_paths:
        provenance = json.loads(path.read_text(encoding="utf-8"))
        match_id = provenance["cricsheet_match_id"]
        if match_id in matches:
            parser.error(f"Repeated provenance for match {match_id}")
        csv_paths = [path.parent / item["derived_csv"] for item in provenance["innings"]]
        inputs.extend([path, *csv_paths])
        frames = [pd.read_csv(csv_path, dtype=str, keep_default_na=False) for csv_path in csv_paths]
        match_windows = [window for window in windows if str(window["match_id"]) == match_id]
        matched = build_pairs(match_windows, pd.concat(frames, ignore_index=True))
        pairs.extend(matched)
        matches[match_id] = {
            "cricbuzz_url": provenance["source_url"],
            "paired_overs": len(matched),
            "paired_deliveries": sum(len(pair["structured_evidence"]) for pair in matched),
        }
    group_by = "match_id" if len(matches) > 1 else "innings_number"
    selected = select_annotation_windows(pairs, excluded, seed=args.seed, group_by=group_by)
    manifest = {
        "matches": matches,
        "sample_group": group_by,
        "input_hashes": {path.as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                         for path in inputs},
        "paired_overs": len(pairs),
        "paired_deliveries": sum(len(pair["cricbuzz_deliveries"]) for pair in pairs),
        "overs_with_both_feeds_complete": sum(not pair["source_a_missing_deliveries"] for pair in pairs),
        "overs_by_stratum": dict(Counter(pair["stratum"] for pair in pairs)),
        "excluded_calibration_windows": sorted(excluded & {pair["window_id"] for pair in pairs}),
        "seed": args.seed,
        "selected": [{"window_id": pair["window_id"], "stratum": pair["stratum"]} for pair in selected],
    }
    if len(matches) == 1:
        match_id, match = next(iter(matches.items()))
        manifest.update(match_id=match_id, cricbuzz_url=match["cricbuzz_url"])
    args.output.mkdir(parents=True, exist_ok=True)
    for name, content in {
        "paired_overs.jsonl": "".join(json.dumps(pair, ensure_ascii=False) + "\n" for pair in pairs),
        "paired_annotation_packet.md": render_packet(selected),
        "paired_manifest.json": json.dumps(manifest, indent=2) + "\n",
    }.items():
        (args.output / name).write_text(content, encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in ("paired_overs", "paired_deliveries",
                     "overs_with_both_feeds_complete", "overs_by_stratum", "selected")}, indent=2))


if __name__ == "__main__":
    main()
