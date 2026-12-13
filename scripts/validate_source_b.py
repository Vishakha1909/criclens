"""Validate a Source-B CSV or XLSX before alignment or annotation."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import pandas as pd

from criclens.source_b import (
    REQUIRED_COLUMNS, pilot_window_overlap, reconcile_deliveries, validate_source_b_frame,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--sheet", help="Excel worksheet name; prefers 'Source B' when present")
    parser.add_argument("--pilot-windows", type=Path, help="Calibration JSONL for a window overlap report")
    parser.add_argument("--json", type=Path, default=Path("reports/source_b_intake.json"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    suffix = args.path.suffix.lower()
    text_columns = {column: str for column in ("source_record_id", "match_id", "delivery_label", "commentary_original")}
    if suffix == ".csv":
        frame = pd.read_csv(args.path, dtype=text_columns, keep_default_na=False)
    elif suffix in {".xlsx", ".xlsm"}:
        with pd.ExcelFile(args.path, engine="openpyxl") as workbook:
            selected_sheet = args.sheet or ("Source B" if "Source B" in workbook.sheet_names else 0)
            preview = pd.read_excel(workbook, sheet_name=selected_sheet, header=None, nrows=5)
            header = next(
                (i for i, row in enumerate(preview.itertuples(index=False, name=None))
                 if set(REQUIRED_COLUMNS).issubset(row)),
                0,
            )
            frame = pd.read_excel(
                workbook, sheet_name=selected_sheet, header=header,
                dtype=text_columns, keep_default_na=False,
            )
            frame = frame.loc[:, [not str(name).startswith("Unnamed:") for name in frame.columns]]
    else:
        raise SystemExit("Supported formats are CSV, XLSX, and XLSM")
    report = {
        "input_file": str(args.path),
        "input_sha256": hashlib.sha256(args.path.read_bytes()).hexdigest(),
        **validate_source_b_frame(frame),
    }
    if report["valid"] and args.pilot_windows:
        windows = [
            json.loads(line) for line in args.pilot_windows.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        report["pilot_overlap"] = pilot_window_overlap(frame, windows)
        rows = reconcile_deliveries(frame, windows)
        assigned = {row["structured_record_id"] for row in rows if row["status"] == "candidate"}
        report["delivery_candidates"] = {
            "status_counts": dict(Counter(row["status"] for row in rows)),
            "rows": rows,
            "records_without_unique_candidate": {
                window["window_id"]: [
                    event["source_record_id"]
                    for event in json.loads(window["structured_evidence"])
                    if event["source_record_id"] not in assigned
                ]
                for window in windows
            },
        }
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["valid"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
