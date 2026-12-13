"""Build or score the blinded selector experiment once human reference units exist."""

import argparse
import hashlib
import json
from pathlib import Path
import re

from scripts.analyze_paired_annotations import annotation_rows, summarize
from scripts.build_cricbuzz_pairs import read_jsonl
from scripts.run_claim_selection import CONDITIONS, ROOT, attributed_scorecard, save
from scripts.score_paired_summaries import build_packet, score_packet


METHOD_NAMES = ("Direct, both feeds", "Top three by salience", "MMR", "MMR with evidence checks")


def findings_markdown(report: dict) -> str:
    results = report["results"]["overall"]
    metrics = (
        ("target_covered", "target_total"),
        ("essential_covered", "essential_total"),
        ("source_a_only_covered", "source_a_only_total"),
        ("cricbuzz_only_covered", "cricbuzz_only_total"),
        ("sentence_supported", "sentences"),
    )

    def fraction(counts: dict, hits: str, total: str) -> str:
        denominator = counts.get(total, 0)
        return f"{counts.get(hits, 0)}/{denominator}" if denominator else "n/a"

    lines = [
        "# CricLens final selector comparison",
        "",
        f"Blinded human evaluation across {len(report['windows'])} overs from the two aligned finals.",
        "Coverage uses annotated factual units. Support uses whole sentences and common evidence.",
        "Exclusive facts are supported by one commentary feed and absent from the other feed and the scorecard.",
        "",
        "| Method | Target facts | Essential facts | TV-only facts | Cricbuzz-only facts | Fully supported sentences |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for condition, name in zip(CONDITIONS, METHOD_NAMES, strict=True):
        cells = [fraction(results[condition], hits, total) for hits, total in metrics]
        lines.append("| " + " | ".join([name, *cells]) + " |")
    lines += [
        "",
        "An n/a cell means the human annotations contained no eligible facts in that category.",
        "The JSON output contains counts for each sentence label, per-over counts, and input hashes.",
        "",
    ]
    return "\n".join(lines)


def without_ratings(packet: str) -> list[str]:
    return [re.sub(r"^\|\s*(P\d{2}-[A-D])\s*\|[^|]*\|[^|]*\|[^|]*\|\s*$",
                   r"| \1 | | | |", line.rstrip()) for line in packet.strip().splitlines()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotations", type=Path, help="Completed two-match factual-unit packet")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--filled", type=Path, help="Completed blind summary scoring packet")
    mode.add_argument("--check", action="store_true", help="Validate factual-unit annotations without opening recaps")
    args = parser.parse_args()
    paired = ROOT / "two_match"
    output = ROOT / "claim_selection"
    run_path = output / "evaluation.json"
    annotations = args.annotations.read_bytes()
    units = annotation_rows(annotations.decode("utf-8-sig"),
                            (paired / "paired_annotation_packet.md").read_text(encoding="utf-8"))
    if args.check:
        print(json.dumps(summarize(units), indent=2))
        return

    run = json.loads(run_path.read_text(encoding="utf-8"))
    for name, expected in run["config"]["input_hashes"].items():
        if hashlib.sha256((paired / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Frozen experiment input changed: {name}.")
    scoring_run = {"windows": run["config"]["windows"], "outputs": {
        window: {condition: {"sentences": sentences} for condition, sentences in batch["recaps"].items()}
        for window, batch in run["outputs"].items()
    }}
    windows = set(scoring_run["windows"])
    if windows != {unit["window_id"] for unit in units}:
        raise ValueError("The annotation and generation windows do not match.")
    pairs = [pair for pair in read_jsonl(paired / "paired_overs.jsonl") if pair["window_id"] in windows]
    batters = {pair["window_id"]: {row["ball"]: row["batter"] for row in attributed_scorecard(pair)}
               for pair in pairs}
    packet, key = build_packet(scoring_run, pairs, units, conditions=CONDITIONS,
                               scorecard_batters=batters)
    if args.filled is None:
        (output / "blind_recap_packet.md").write_text(packet, encoding="utf-8")
        print(f"Prepared {len(key)} blinded recaps in {output / 'blind_recap_packet.md'}.")
    else:
        filled = args.filled.read_bytes()
        filled_text = filled.decode("utf-8-sig")
        if without_ratings(filled_text) != without_ratings(packet):
            raise ValueError("The returned packet changes text outside the rating cells.")
        report = {"scoring_unit": "sentence", "windows": scoring_run["windows"],
                  "results": score_packet(filled_text, key, by_window=True),
                  "sha256": {"annotations": hashlib.sha256(annotations).hexdigest(),
                             "ratings": hashlib.sha256(filled).hexdigest(),
                             "generation": hashlib.sha256(run_path.read_bytes()).hexdigest()}}
        results = Path("reports/claim_selection_results.json")
        save(results, report)
        summary = results.with_suffix(".md")
        summary.write_text(findings_markdown(report), encoding="utf-8")
        print(f"Saved {results} and {summary}.")


if __name__ == "__main__":
    main()
