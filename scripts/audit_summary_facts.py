"""Conservatively compare generated atomic claims with Cricsheet evidence."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from criclens.structured_facts import check_claim, parse_structured_evidence, structured_window_facts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--packet", type=Path, default=Path("outputs/2026-12-03_source_a_fallback/experiment_packet.json"))
    parser.add_argument("--summaries", type=Path, default=Path("config/source_a_fallback_summaries_v1.json"))
    parser.add_argument("--json", type=Path, default=Path("reports/summary_structured_fact_audit.json"))
    parser.add_argument("--markdown", type=Path, default=Path("reports/summary_structured_fact_audit.md"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    summaries = json.loads(args.summaries.read_text(encoding="utf-8"))
    evidence_by_window = {
        item["window_id"]: structured_window_facts(parse_structured_evidence(item["structured_evidence"]))
        for item in packet["windows"]
    }
    rows = []
    for window_id, systems in summaries.items():
        for system, output in systems.items():
            for index, claim in enumerate(output["claims"], start=1):
                result = check_claim(claim, evidence_by_window[window_id])
                rows.append({"window_id": window_id, "system": system, "claim_number": index, "claim": claim, **result})
    counts = {system: dict(Counter(row["status"] for row in rows if row["system"] == system)) for system in ("direct", "unit_pipeline")}
    report = {
        "scope": "Conservative automatic checks of explicit over totals, wides, no-balls, and wickets only.",
        "limitation": "consistent_on_checked_field validates only the named scorecard field, not every clause in the claim. not_applicable is not an error.",
        "counts": counts,
        "checks": rows,
    }
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Structured fact audit of fallback summaries",
        "",
        report["scope"],
        "",
        report["limitation"],
        "",
        "| System | Consistent on checked field | Contradicted | Not applicable |",
        "|---|---:|---:|---:|",
    ]
    for system in ("direct", "unit_pipeline"):
        item = counts[system]
        lines.append(f"| {system.replace('_', ' ').title()} | {item.get('consistent_on_checked_field', 0)} | {item.get('contradicted', 0)} | {item.get('not_applicable', 0)} |")
    lines.extend(["", "## Checked claims", ""])
    for row in rows:
        if row["status"] != "not_applicable":
            lines.append(f"- **{row['status']}** ({row['system']}, {row['window_id']}): {row['claim']} [{row['detail']}]")
    args.markdown.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
