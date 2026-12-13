"""Build a compact blinded packet or score its returned ratings."""

import argparse
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

if __package__:
    from .analyze_paired_annotations import category
    from .build_cricbuzz_pairs import read_jsonl
    from .generate_paired_summaries import CONDITIONS, ROOT
    from .run_fallback_judge import LABELS
else:
    from analyze_paired_annotations import category
    from build_cricbuzz_pairs import read_jsonl
    from generate_paired_summaries import CONDITIONS, ROOT
    from run_fallback_judge import LABELS


def build_packet(run: dict, pairs: list[dict], units: list[dict],
                 *, conditions: tuple[str, ...] = CONDITIONS,
                 scorecard_batters: dict[str, dict[str, str]] | None = None) -> tuple[str, dict]:
    by_window = {pair["window_id"]: pair for pair in pairs}
    grouped = defaultdict(list)
    for row in units:
        if row["salience"] == 2 or category(row) in {"source_a_only", "cricbuzz_only"}:
            grouped[row["window_id"]].append(row)
    rng = random.Random(5992026)
    key = {}
    lines = [
        "# CricLens paired summary scoring", "",
        f"There are {len(run['windows'])} overs and {len(conditions)} blinded recaps per over. Read the evidence once per over, "
        "then fill just the three blank columns in its scoring table.", "",
        "In **Covered IDs**, enter the target fact IDs the recap fully conveys, such as U01, U03. "
        "Enter `none` when it conveys none of the listed facts.", "",
        "For **Sentence 1** and **Sentence 2**, enter supported, partial, unsupported, or contradicted. "
        "Use both feeds and the scorecard as the common evidence. Use partial if only part of the "
        "sentence is supported or it states a disputed detail without attribution. Use contradicted "
        "when available evidence establishes an incompatible fact and no feed supports the claim.", "",
    ]
    for index, window_id in enumerate(run["windows"], 1):
        pair = by_window[window_id]
        ordered_conditions = list(conditions)
        if set(run["outputs"].get(window_id, {})) != set(ordered_conditions):
            raise ValueError(f"{window_id}: generation is incomplete.")
        rng.shuffle(ordered_conditions)
        targets = {}
        lines.extend([f"## Over {index} ({window_id})", "", "### Source A", "", "```text",
                      pair["source_a_commentary"], "```", "", "### Cricbuzz", "", "```text"])
        lines.extend(f"[{row['delivery_label']}] {row['commentary_original']}"
                     for row in pair["cricbuzz_deliveries"])
        lines.extend(["```", "", "### Scorecard", ""])
        for event in pair["structured_evidence"]:
            flags = ", ".join(name for field, name in (
                ("is_wide", "wide"), ("is_no_ball", "no-ball"), ("is_wicket", "wicket")
            ) if event[field])
            ball = f"{event['delivery_label']}#{event['delivery_occurrence']}"
            batter = (scorecard_batters or {}).get(window_id, {}).get(ball)
            lines.append(f"- {ball}: "
                         f"{event['runs_total']} team runs, {event['runs_batter']} batter runs"
                         f"{f', {flags}' if flags else ''}."
                         f"{f' Batter: {batter}.' if batter else ''}")
        lines.extend(["", "### Facts to look for", ""])
        for row_index, row in enumerate(grouped[window_id], 1):
            unit_id = f"U{row_index:02d}"
            targets[unit_id] = {"category": category(row), "salience": row["salience"]}
            pointers = ", ".join(sorted({pointer for pointer in row["pointers"].values() if pointer}))
            lines.append(f"- **{unit_id}** {row['fact']}" + (f" ({pointers})" if pointers else ""))
        lines.extend(["", "### Blinded recaps", ""])
        summaries = []
        for letter, condition in zip("ABCD", ordered_conditions, strict=True):
            summary_id = f"P{index:02d}-{letter}"
            summaries.append(summary_id)
            first, second = run["outputs"][window_id][condition]["sentences"]
            lines.extend([f"**{summary_id}**", "", f"1. {first}", f"2. {second}", ""])
            key[summary_id] = {"window_id": window_id, "condition": condition, "targets": targets}
        lines.extend(["### Fill this table", "",
                      "| Recap | Covered IDs | Sentence 1 | Sentence 2 |", "|---|---|---|---|"])
        lines.extend(f"| {summary_id} | | | |" for summary_id in summaries)
        lines.append("")
    return "\n".join(lines), key


def score_packet(text: str, key: dict, *, by_window: bool = False) -> dict:
    results = defaultdict(Counter)
    window_results = defaultdict(lambda: defaultdict(Counter))
    seen = set()
    for line in text.splitlines():
        match = re.fullmatch(r"\|\s*(P\d{2}-[A-D])\s*\|([^|]*)\|([^|]*)\|([^|]*)\|\s*", line.strip())
        if not match:
            continue
        summary_id, included, first, second = (part.strip() for part in match.groups())
        if summary_id not in key or summary_id in seen:
            raise ValueError(f"Unknown or duplicate recap {summary_id}.")
        seen.add(summary_id)
        entry = key[summary_id]
        coverage = set() if included.lower() == "none" else set(re.split(r"[,\s]+", included.upper()))
        if not coverage <= entry["targets"].keys() or any(label.lower() not in LABELS for label in (first, second)):
            raise ValueError(f"{summary_id}: fill valid fact IDs (or none) and two support labels.")
        counts = Counter(recaps=1, sentences=2)
        counts.update(f"sentence_{label.lower()}" for label in (first, second))
        for unit_id, metadata in entry["targets"].items():
            groups = ["target"]
            if metadata["salience"] == 2:
                groups.append("essential")
            if metadata["category"] in {"source_a_only", "cricbuzz_only"}:
                groups.append(metadata["category"])
            for group in groups:
                counts[f"{group}_total"] += 1
                counts[f"{group}_covered"] += unit_id in coverage
        results[entry["condition"]].update(counts)
        if by_window:
            window_results[entry["window_id"]][entry["condition"]].update(counts)
    if seen != set(key):
        raise ValueError(f"Missing ratings for {', '.join(sorted(set(key) - seen))}.")
    def format_counts(buckets: dict) -> dict:
        return {
            condition: {
                **{f"sentence_{label}": counts[f"sentence_{label}"] for label in LABELS},
                **counts,
            }
            for condition, counts in buckets.items()
        }

    if by_window:
        return {"overall": format_counts(results), "by_window": {
            window: format_counts(buckets) for window, buckets in window_results.items()
        }}
    return format_counts(results)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--filled", type=Path, help="Score returned Markdown instead of building a packet")
    args = parser.parse_args()
    key_path = args.root / "paired_summary_blind_key.json"
    if args.filled:
        payload = args.filled.read_bytes()
        key = json.loads(key_path.read_text(encoding="utf-8"))
        result = {"filled_sha256": hashlib.sha256(payload).hexdigest(),
                  "generation_sha256": hashlib.sha256((args.root / "summary_generation.json").read_bytes()).hexdigest(),
                  "results": score_packet(payload.decode("utf-8-sig"), key)}
        Path("reports/paired_summary_results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
    else:
        run = json.loads((args.root / "summary_generation.json").read_text(encoding="utf-8"))
        packet, key = build_packet(run, read_jsonl(args.root / "paired_overs.jsonl"),
                                   read_jsonl(args.root / "annotated_units.jsonl"))
        (args.root / "paired_summary_scoring.md").write_text(packet, encoding="utf-8")
        key_path.write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
        print(f"Built {len(key)} blinded recap rows.")


if __name__ == "__main__":
    main()
