"""Validate and tally a completed CricLens paired commentary packet."""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path


WINDOW = re.compile(r"^## (\d+:i\d+:o\d+)\s*$", re.MULTILINE)
LABEL = re.compile(r"(supported|absent|contradicted|unclear)(?:\s*\(([^)]+)\))?")
MARKER = "### Your factual units"


def split_windows(text: str) -> dict[str, tuple[str, str]]:
    sections = WINDOW.split(text)
    windows = {}
    for window_id, section in zip(sections[1::2], sections[2::2], strict=True):
        evidence, separator, annotations = section.partition(MARKER)
        if not separator or window_id in windows:
            raise ValueError(f"{window_id}: missing annotation section or duplicate window.")
        windows[window_id] = ("\n".join(line.rstrip() for line in evidence.strip().splitlines()), annotations)
    if not windows:
        raise ValueError("No annotation windows found.")
    return windows


def annotation_rows(text: str, original: str) -> list[dict]:
    filled = split_windows(text)
    expected = split_windows(original)
    if filled.keys() != expected.keys():
        raise ValueError("The filled packet and original packet have different window IDs.")
    rows = []
    for window_id, (evidence, annotations) in filled.items():
        if evidence != expected[window_id][0]:
            raise ValueError(f"{window_id}: source or scorecard evidence has changed.")
        window_rows = []
        for line in annotations.splitlines():
            if not line.lstrip().startswith("|"):
                continue
            fact, *fields = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if not fact or fact == "Fact" or set(fact) <= {"-", ":"}:
                continue
            if len(fields) != 5 or fields[0] not in {"1", "2"}:
                raise ValueError(f"{window_id}: expected five fields after the fact, with salience 1 or 2.")
            matches = [LABEL.fullmatch(cell.lower()) for cell in fields[1:4]]
            if any(match is None for match in matches):
                raise ValueError(f"{window_id}: invalid source judgements for {fact!r}.")
            labels = [match.group(1) for match in matches]
            if "supported" not in labels:
                raise ValueError(f"{window_id}: no source supports {fact!r}.")
            window_rows.append({
                "window_id": window_id,
                "fact": fact,
                "salience": int(fields[0]),
                "labels": dict(zip(("source_a", "cricbuzz", "scorecard"), labels, strict=True)),
                "pointers": dict(zip(("source_a", "cricbuzz", "scorecard"),
                                     (match.group(2) for match in matches), strict=True)),
                "notes": fields[4],
            })
        if not window_rows:
            raise ValueError(f"{window_id}: no annotated facts.")
        rows.extend(window_rows)
    return rows


def category(row: dict) -> str:
    labels = row["labels"]
    a, b, c = (labels[source] for source in ("source_a", "cricbuzz", "scorecard"))
    if "contradicted" in (a, b) and "supported" in (a, b):
        return "feed_conflict"
    if c == "supported":
        return "scorecard_supported"
    if a == b == "supported":
        return "both_feeds"
    if (a, b, c) == ("supported", "absent", "absent"):
        return "source_a_only"
    if (a, b, c) == ("absent", "supported", "absent"):
        return "cricbuzz_only"
    return "other_or_unclear"


def summarize(rows: list[dict]) -> dict:
    def counts(subset: list[dict]) -> dict:
        supported = {
            name: sum(any(row["labels"][source] == "supported" for source in sources) for row in subset)
            for name, sources in (
                ("scorecard", ("scorecard",)),
                ("source_a_plus_scorecard", ("source_a", "scorecard")),
                ("cricbuzz_plus_scorecard", ("cricbuzz", "scorecard")),
                ("both_feeds_plus_scorecard", ("source_a", "cricbuzz", "scorecard")),
            )
        }
        return {"units": len(subset), "categories": dict(Counter(map(category, subset))),
                "units_supported_by_inputs": supported}

    return {"windows": sorted({row["window_id"] for row in rows}),
            "all_units": counts(rows),
            "essential_units": counts([row for row in rows if row["salience"] == 2])}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("filled", type=Path)
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument("--report", type=Path, default=Path("reports/paired_annotation_results.json"))
    parser.add_argument("--normalized", type=Path, default=Path("data/interim/cricbuzz/paired/annotated_units.jsonl"))
    args = parser.parse_args()
    payload = args.filled.read_bytes()
    original = args.original.read_bytes()
    rows = annotation_rows(payload.decode("utf-8-sig"), original.decode("utf-8-sig"))
    report = summarize(rows)
    report["filled_sha256"] = hashlib.sha256(payload).hexdigest()
    report["original_sha256"] = hashlib.sha256(original).hexdigest()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.normalized.parent.mkdir(parents=True, exist_ok=True)
    args.normalized.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
