"""Prepare local JSON inputs for the blinded Source-A fallback experiment."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from criclens.annotation_agreement import AnnotationUnit
from criclens.fallback_experiment import build_blind_key


def text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_units(path: Path) -> list[AnnotationUnit]:
    workbook = load_workbook(path, read_only=False, data_only=True)
    try:
        sheet = workbook["Unit annotations"]
        units = []
        for row in sheet.iter_rows(min_row=7, max_col=11, values_only=True):
            if not text(row[3]):
                continue
            units.append(
                AnnotationUnit(
                    unit_id=text(row[0]),
                    window_id=text(row[1]),
                    annotator_id=text(row[2]),
                    text=text(row[3]),
                    unit_type=text(row[4]),
                    relation=text(row[5]),
                    evidence=text(row[6]),
                    factual_status=text(row[7]),
                    delivery_id=text(row[8]),
                    salience=text(row[9]),
                )
            )
        return units
    finally:
        workbook.close()


def load_windows(path: Path) -> list[dict[str, Any]]:
    workbook = load_workbook(path, read_only=False, data_only=True)
    try:
        sheet = workbook["Windows"]
        windows = []
        for row in sheet.iter_rows(min_row=7, max_col=9, values_only=True):
            if not text(row[1]):
                continue
            windows.append(
                {
                    "window_number": int(row[0]),
                    "window_id": text(row[1]),
                    "stratum": text(row[2]),
                    "match_id": text(row[3]),
                    "innings": int(row[4]),
                    "over": int(row[5]),
                    "source_commentary": text(row[6]),
                    "structured_evidence": text(row[7]),
                }
            )
        return windows
    finally:
        workbook.close()


def consensus_salient_units(
    units_a: list[AnnotationUnit], units_b: list[AnnotationUnit]
) -> dict[str, list[dict[str, Any]]]:
    def unique_index(units: list[AnnotationUnit]) -> dict[tuple[str, str, str], AnnotationUnit]:
        grouped: dict[tuple[str, str, str], list[AnnotationUnit]] = defaultdict(list)
        for unit in units:
            grouped[unit.alignment_key].append(unit)
        return {key: values[0] for key, values in grouped.items() if len(values) == 1}

    index_a = unique_index(units_a)
    index_b = unique_index(units_b)
    by_window: dict[str, list[dict[str, Any]]] = defaultdict(list)
    counters: dict[str, int] = defaultdict(int)
    for key in sorted(index_a.keys() & index_b.keys()):
        left, right = index_a[key], index_b[key]
        if left.salience != right.salience or int(left.salience) < 1:
            continue
        counters[left.window_id] += 1
        by_window[left.window_id].append(
            {
                "gold_unit_id": f"{left.window_id}:G{counters[left.window_id]:02d}",
                "text": left.text,
                "delivery_id": left.delivery_id,
                "salience": int(left.salience),
                "evidence_sha256": hashlib.sha256(left.evidence.encode("utf-8")).hexdigest(),
            }
        )
    return dict(by_window)


def select_model_units(
    units: list[AnnotationUnit], *, budget: int
) -> dict[str, list[dict[str, Any]]]:
    by_window: dict[str, list[tuple[int, AnnotationUnit]]] = defaultdict(list)
    for position, unit in enumerate(units):
        by_window[unit.window_id].append((position, unit))
    selected = {}
    for window_id, candidates in by_window.items():
        ranked = sorted(candidates, key=lambda item: (-int(item[1].salience), item[0]))
        selected[window_id] = [
            {
                "text": unit.text,
                "delivery_id": unit.delivery_id,
                "salience": int(unit.salience),
                "factual_status": unit.factual_status,
            }
            for _, unit in ranked[:budget]
        ]
    return selected


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("annotator_a", type=Path)
    parser.add_argument("annotator_b", type=Path)
    parser.add_argument("model_workbook", type=Path)
    parser.add_argument("--config", type=Path, default=Path("config/source_a_fallback_v1.json"))
    parser.add_argument(
        "--summaries", type=Path, default=Path("config/source_a_fallback_summaries_v1.json")
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    summaries = json.loads(args.summaries.read_text(encoding="utf-8"))
    windows = load_windows(args.annotator_a)
    units_a = load_units(args.annotator_a)
    units_b = load_units(args.annotator_b)
    model_units = load_units(args.model_workbook)
    consensus = consensus_salient_units(units_a, units_b)
    selected = select_model_units(model_units, budget=int(config["unit_budget"]))
    window_ids = [window["window_id"] for window in windows]
    if set(window_ids) != set(summaries):
        raise ValueError("Summary windows do not match the calibration workbook")
    if any(len(consensus.get(window_id, [])) == 0 for window_id in window_ids):
        raise ValueError("Every window must have at least one consensus salient unit")

    blind_key = build_blind_key(window_ids, seed=int(config["blind_random_seed"]))
    packet_windows = []
    system_by_blind_id = {}
    for window in windows:
        window_id = window["window_id"]
        blind_summaries = []
        for blind_id, system in blind_key[window_id].items():
            system_by_blind_id[blind_id] = system
            blind_summaries.append(
                {
                    "blind_summary_id": blind_id,
                    "summary": summaries[window_id][system]["summary"],
                    "claims": [
                        {
                            "claim_id": f"{blind_id}:C{index:02d}",
                            "text": claim,
                        }
                        for index, claim in enumerate(
                            summaries[window_id][system]["claims"], start=1
                        )
                    ],
                }
            )
        packet_windows.append(
            {
                **window,
                "consensus_salient_units": consensus[window_id],
                "selected_model_units": selected[window_id],
                "blind_summaries": blind_summaries,
            }
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    packet = {
        "experiment_id": config["experiment_id"],
        "instructions_version": "1.0",
        "windows": packet_windows,
    }
    key = {
        "experiment_id": config["experiment_id"],
        "system_by_blind_id": system_by_blind_id,
        "input_sha256": {
            "annotator_a": sha256(args.annotator_a),
            "annotator_b": sha256(args.annotator_b),
            "model_workbook": sha256(args.model_workbook),
            "config": sha256(args.config),
            "summaries": sha256(args.summaries),
        },
    }
    (args.output_dir / "experiment_packet.json").write_text(
        json.dumps(packet, indent=2) + "\n", encoding="utf-8"
    )
    (args.output_dir / "system_key.json").write_text(
        json.dumps(key, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "windows": len(packet_windows),
                "summaries": sum(len(window["blind_summaries"]) for window in packet_windows),
                "consensus_salient_units": sum(
                    len(window["consensus_salient_units"]) for window in packet_windows
                ),
                "output_dir": str(args.output_dir),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
