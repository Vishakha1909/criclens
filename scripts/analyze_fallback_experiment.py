"""Analyze one or two completed blinded fallback-experiment workbooks."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from criclens.evaluation import cohen_kappa
from criclens.fallback_experiment import (
    COVERAGE_CREDIT,
    SUPPORT_CREDIT,
    label_agreement,
    paired_window_analysis,
    score_annotation_rows,
    score_windows,
)


def text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def read_rows(path: Path, sheet_name: str, columns: list[str]) -> list[dict[str, str]]:
    workbook = load_workbook(path, read_only=False, data_only=True)
    try:
        sheet = workbook[sheet_name]
        rows = []
        for values in sheet.iter_rows(
            min_row=7, min_col=2, max_col=len(columns) + 1, values_only=True
        ):
            if not text(values[0]):
                continue
            rows.append({name: text(value) for name, value in zip(columns, values, strict=True)})
        return rows
    finally:
        workbook.close()


def read_workbook(path: Path) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    coverage = read_rows(
        path,
        "Coverage",
        ["blind_summary_id", "window_id", "gold_unit_id", "consensus_unit", "salience", "present", "notes"],
    )
    claims = read_rows(
        path,
        "Claims",
        ["blind_summary_id", "window_id", "claim_id", "claim_text", "support_label", "matched_gold_unit_id", "duplicate_of", "notes"],
    )
    return coverage, claims


def check_packet_rows(packet: dict, coverage: list[dict], claims: list[dict]) -> dict:
    """Compare fixed rows and label completeness while the systems remain blind."""
    expected_coverage = Counter()
    expected_claims = Counter()
    for window in packet["windows"]:
        window_id = window["window_id"]
        for summary in window["blind_summaries"]:
            group = (summary["blind_summary_id"], window_id)
            for unit in window["consensus_salient_units"]:
                expected_coverage[group + (unit["gold_unit_id"], text(unit["text"]), text(unit["salience"]))] += 1
            for claim in summary["claims"]:
                expected_claims[group + (claim["claim_id"], text(claim["text"]))] += 1

    result = {}
    for name, rows, expected, fields, label, allowed in (
        ("coverage", coverage, expected_coverage, ("gold_unit_id", "consensus_unit", "salience"),
         "present", COVERAGE_CREDIT),
        ("claims", claims, expected_claims, ("claim_id", "claim_text"), "support_label", SUPPORT_CREDIT),
    ):
        actual = Counter(tuple(row[field] for field in ("blind_summary_id", "window_id", *fields)) for row in rows)
        result[name] = {
            "expected_rows": expected.total(),
            "missing_or_changed_rows": (expected - actual).total(),
            "unexpected_or_changed_rows": (actual - expected).total(),
            "blank_labels": sum(not row[label] for row in rows),
            "invalid_labels": sum(bool(row[label]) and row[label].lower() not in allowed for row in rows),
        }
    result["ready"] = all(
        count == 0 for table in result.values() for field, count in table.items()
        if field != "expected_rows"
    )
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("annotator_a", type=Path)
    parser.add_argument("annotator_b", type=Path, nargs="?")
    parser.add_argument("--key", type=Path)
    parser.add_argument("--packet", type=Path, help="Original experiment packet for row and label checks")
    parser.add_argument("--check-only", action="store_true", help="Check completeness without using the system key")
    parser.add_argument("--json", type=Path, default=Path("reports/fallback_experiment_results.json"))
    parser.add_argument("--markdown", type=Path, default=Path("reports/fallback_experiment_results.md"))
    args = parser.parse_args()
    if args.check_only and not args.packet:
        parser.error("--check-only requires --packet")
    if not args.check_only and not args.key:
        parser.error("Scoring requires --key")
    return args


def percent(value: float) -> str:
    return f"{100 * value:.1f}%"


def main() -> None:
    args = parse_args()
    paths = [path for path in (args.annotator_a, args.annotator_b) if path is not None]
    workbooks = [read_workbook(path) for path in paths]
    if args.packet:
        packet = json.loads(args.packet.read_text(encoding="utf-8"))
        checks = [check_packet_rows(packet, *workbook) for workbook in workbooks]
        ready = all(check["ready"] for check in checks)
        if args.check_only or not ready:
            print(json.dumps(dict(zip(map(str, paths), checks, strict=True)), indent=2))
            raise SystemExit(0 if ready else 2)
    key = json.loads(args.key.read_text(encoding="utf-8"))["system_by_blind_id"]
    annotators = ("annotator_a", "annotator_b")[:len(workbooks)]
    metrics = ("coverage_recall", "unit_precision", "support_rate", "redundancy_rate")
    report = {"annotator_count": len(annotators), "paired_window_analysis": {}, "agreement": None}
    for annotator, (coverage, claims) in zip(annotators, workbooks, strict=True):
        coverage.sort(key=lambda row: (row["blind_summary_id"], row["gold_unit_id"]))
        claims.sort(key=lambda row: row["claim_id"])
        report[annotator] = score_annotation_rows(coverage, claims, key)
        scores = score_windows(coverage, claims, key)
        report["paired_window_analysis"][annotator] = {
            metric: paired_window_analysis(scores, metric) for metric in metrics
        }
    if len(workbooks) == 2:
        (coverage_a, claims_a), (coverage_b, claims_b) = workbooks
        if [(row["blind_summary_id"], row["gold_unit_id"]) for row in coverage_a] != [
            (row["blind_summary_id"], row["gold_unit_id"]) for row in coverage_b
        ]:
            raise ValueError("Coverage rows differ between annotators")
        if [row["claim_id"] for row in claims_a] != [row["claim_id"] for row in claims_b]:
            raise ValueError("Claim rows differ between annotators")
        report["agreement"] = {
            "coverage_present": label_agreement(
                [row["present"] for row in coverage_a], [row["present"] for row in coverage_b]
            ),
            "claim_support": label_agreement(
                [row["support_label"] for row in claims_a],
                [row["support_label"] for row in claims_b],
            ),
            "coverage_kappa": cohen_kappa(
                [row["present"] for row in coverage_a], [row["present"] for row in coverage_b]
            ),
            "claim_support_kappa": cohen_kappa(
                [row["support_label"] for row in claims_a],
                [row["support_label"] for row in claims_b],
            ),
        }
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Source-A fallback experiment results",
        "",
        "Status: two-system, eight-window pilot. Source B was not used.",
        "",
    ]
    for annotator in annotators:
        lines.extend(
            [
                f"## {annotator.replace('_', ' ').title()}",
                "",
                "| System | Salient-unit recall | Unit precision | Supported-claim rate | Unsupported claims | Redundancy |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for system in ("direct", "unit_pipeline"):
            item = report[annotator][system]
            lines.append(
                f"| {system.replace('_', ' ').title()} | {percent(item['salient_unit_recall'])} | {percent(item['unit_precision'])} | {percent(item['supported_claim_rate'])} | {item['unsupported_claims']} | {percent(item['redundancy_rate'])} |"
            )
        lines.append("")
    if report["agreement"] is None:
        lines.extend(["Pilot ratings come from one annotator. Inter-annotator agreement is unavailable.", ""])
    else:
        lines.extend([
            "## Inter-annotator label agreement",
            "",
            f"- Coverage labels: {percent(report['agreement']['coverage_present']['observed_agreement'])} across {report['agreement']['coverage_present']['items']} rows.",
            f"- Claim-support labels: {percent(report['agreement']['claim_support']['observed_agreement'])} across {report['agreement']['claim_support']['items']} rows.",
            f"- Coverage Cohen's kappa: {report['agreement']['coverage_kappa']:.3f}.",
            f"- Claim-support Cohen's kappa: {report['agreement']['claim_support_kappa']:.3f}.",
            "",
        ])
    lines.extend(
        [
            "## Paired window analysis",
            "",
            "Deltas are unit-pipeline minus direct. Intervals use a seeded window bootstrap; p-values use a two-sided sign test. With eight windows, these estimates are descriptive and should not be treated as high-powered significance tests.",
            "",
        ]
    )
    for annotator in annotators:
        lines.extend([f"### {annotator.replace('_', ' ').title()}", "", "| Metric | Delta | 95% bootstrap CI | Drop-one range | Direction stable? | Sign-test p |", "|---|---:|---:|---:|:---:|---:|"])
        for metric in metrics:
            item = report["paired_window_analysis"][annotator][metric]
            low, high = item["bootstrap_95_ci"]
            loo_low, loo_high = item["leave_one_window_out_range"]
            stable = "yes" if item["direction_stable_when_dropping_one_window"] else "no"
            lines.append(f"| {metric.replace('_', ' ').title()} | {item['unit_minus_direct']:.3f} | [{low:.3f}, {high:.3f}] | [{loo_low:.3f}, {loo_high:.3f}] | {stable} | {item['two_sided_sign_test_p']:.3f} |")
        lines.append("")
    args.markdown.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
