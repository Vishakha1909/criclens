"""Prepare delivery rows from a user-supplied, newest-first Cricbuzz innings paste."""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
from collections import Counter
from pathlib import Path


LABEL = re.compile(r"(\d+)\.(\d+)")
DELIVERY_LINE = re.compile(r"[^,]+ to [^,]+, .+", re.IGNORECASE)
MARKER = re.compile(r"\d+|[WF]", re.IGNORECASE)


def parse_deliveries(payload: str) -> tuple[list[dict], list[int]]:
    """Keep verbatim delivery lines and report label lines needing review."""
    lines = payload.splitlines()
    entries = []
    unresolved = []
    for index, line in enumerate(lines):
        label = LABEL.fullmatch(line.strip())
        if not label:
            continue
        for candidate in lines[index + 1:index + 5]:
            if DELIVERY_LINE.fullmatch(candidate.strip()):
                entries.append({
                    "line": index + 1,
                    "over_number": int(label.group(1)),
                    "label": label.group(),
                    "commentary_original": candidate,
                })
                break
            if candidate.strip() and not MARKER.fullmatch(candidate.strip()):
                unresolved.append(index + 1)
                break
        else:
            unresolved.append(index + 1)
    entries.reverse()
    labels = [tuple(map(int, row["label"].split("."))) for row in entries]
    if labels != sorted(labels):
        raise ValueError("Expected one innings in newest-first order. Split multiple innings first.")
    return entries, unresolved


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paste", type=Path)
    parser.add_argument("--match-id", required=True)
    parser.add_argument("--innings", required=True, type=int, choices=(1, 2, 3, 4))
    parser.add_argument("--source-url", default="")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    payload = args.paste.read_bytes()
    rows, unresolved = parse_deliveries(payload.decode("utf-8-sig"))
    if not rows:
        parser.error("No delivery rows found.")
    digest = hashlib.sha256(payload).hexdigest()
    totals = Counter(row["label"] for row in rows)
    seen = Counter()
    fields = [
        "source_record_id", "match_id", "innings_number", "over_number",
        "delivery_label", "commentary_original", "publisher", "source_url",
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            label = row["label"]
            seen[label] += 1
            writer.writerow({
                "source_record_id": f"cricbuzz-paste:{digest}#line={row['line']}",
                "match_id": args.match_id,
                "innings_number": args.innings,
                "over_number": row["over_number"],
                "delivery_label": f"{label}#{seen[label]}" if totals[label] > 1 else label,
                "commentary_original": row["commentary_original"],
                "publisher": "Cricbuzz",
                "source_url": args.source_url,
            })
    print(f"Parsed {len(rows)} deliveries; label lines requiring review: {unresolved}")
    print(f"Input SHA-256: {digest}")


if __name__ == "__main__":
    main()
