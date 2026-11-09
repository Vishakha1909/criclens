"""Command-line entry point for the CricLens source-data audit."""

from __future__ import annotations

import argparse
from pathlib import Path

from criclens.audit import audit_dataset, write_json, write_markdown


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit CSV/XLSX/XLSM files without changing them.")
    parser.add_argument("dataset_root", type=Path, help="Directory to search recursively")
    parser.add_argument("--json-output", type=Path, default=Path("reports/dataset_audit.json"))
    parser.add_argument("--markdown-output", type=Path, default=Path("reports/dataset_audit.md"))
    parser.add_argument("--sample-size", type=int, default=3, help="Sample records per sheet (default: 3)")
    args = parser.parse_args()
    if args.sample_size < 0:
        parser.error("--sample-size must be non-negative")
    return args


def main() -> None:
    args = parse_args()
    audit = audit_dataset(args.dataset_root, sample_size=args.sample_size)
    write_json(audit, args.json_output)
    write_markdown(audit, args.markdown_output)
    print(f"Audited {audit['file_count']} files and {audit['total_rows_across_files']:,} rows.")
    print(f"JSON: {args.json_output}")
    print(f"Markdown: {args.markdown_output}")


if __name__ == "__main__":
    main()

