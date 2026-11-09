"""Read-only auditing utilities for tabular commentary datasets."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd


SUPPORTED_SUFFIXES = {".csv", ".xlsx", ".xlsm"}

FIELD_ALIASES = {
    "match": (
        "matchid",
        "match_id",
        "matchno",
        "match_no",
        "match",
        "fixture",
        "gameid",
        "game_id",
    ),
    "innings": ("innings", "inning", "inningsid", "inningid", "currentinning"),
    "over": ("over", "overno", "over_no", "runningover", "overnumber"),
    "delivery": (
        "delivery",
        "deliveryid",
        "delivery_id",
        "ball",
        "ballno",
        "ball_no",
        "ballnumber",
    ),
    "commentary": (
        "commentary",
        "comment",
        "text",
        "description",
        "shorttext",
        "eventtext",
    ),
}


def discover_data_files(root: Path) -> list[Path]:
    """Return supported tabular files below *root* in stable path order."""
    root = Path(root)
    if not root.exists():
        raise FileNotFoundError(f"Dataset root does not exist: {root}")
    return sorted(
        (path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES),
        key=lambda path: path.as_posix().lower(),
    )


def _normalise_name(name: Any) -> str:
    return re.sub(r"[^a-z0-9_]", "", str(name).strip().lower())


def identify_candidate_fields(columns: Iterable[Any]) -> dict[str, list[str]]:
    """Find columns whose normalized names match conservative field aliases."""
    candidates = {field: [] for field in FIELD_ALIASES}
    for column in columns:
        normalized = _normalise_name(column)
        for field, aliases in FIELD_ALIASES.items():
            if normalized in aliases:
                candidates[field].append(str(column))
    return candidates


def _json_value(value: Any) -> Any:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        return int(value) if value.is_integer() else value
    if hasattr(value, "item"):
        return _json_value(value.item())
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _records(frame: pd.DataFrame, count: int) -> list[dict[str, Any]]:
    return [
        {str(column): _json_value(value) for column, value in record.items()}
        for record in frame.head(count).to_dict(orient="records")
    ]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _identifier_format(value: Any) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "missing"
    text = str(value).strip()
    if re.fullmatch(r"\d+", text):
        return "integer"
    if re.fullmatch(r"\d+\.\d+", text):
        return "decimal"
    if re.fullmatch(r"\d+[:.-]\d+[A-Za-z]?", text):
        return "compound_string"
    return "other"


def _identifier_report(series: pd.Series) -> dict[str, Any]:
    counts = Counter(_identifier_format(value) for value in series.tolist())
    present_formats = sorted(name for name, count in counts.items() if name != "missing" and count)
    examples = [_json_value(value) for value in series.dropna().drop_duplicates().head(10).tolist()]
    return {
        "non_null_count": int(series.notna().sum()),
        "format_counts": dict(sorted(counts.items())),
        "present_formats": present_formats,
        "consistently_formatted": len(present_formats) <= 1 and "other" not in present_formats,
        "examples": examples,
    }


def _read_tables(path: Path) -> dict[str, pd.DataFrame]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return {"csv": pd.read_csv(path)}
    if suffix in {".xlsx", ".xlsm"}:
        return pd.read_excel(path, sheet_name=None, engine="openpyxl")
    raise ValueError(f"Unsupported file type: {path.suffix}")


def _sheet_audit(frame: pd.DataFrame, sheet_name: str, sample_size: int) -> dict[str, Any]:
    columns = [str(column) for column in frame.columns]
    candidates = identify_candidate_fields(columns)
    missing = {str(column): int(count) for column, count in frame.isna().sum().items()}
    identifier_columns = list(dict.fromkeys(candidates["over"] + candidates["delivery"]))
    identifiers = {column: _identifier_report(frame[column]) for column in identifier_columns}

    issues: list[dict[str, Any]] = []
    duplicate_rows = int(frame.duplicated().sum())
    if duplicate_rows:
        issues.append({"type": "duplicate_rows", "count": duplicate_rows})

    if not candidates["commentary"]:
        issues.append({"type": "missing_commentary_candidate"})
    else:
        for column in candidates["commentary"]:
            null_count = int(frame[column].isna().sum())
            if null_count:
                issues.append({"type": "missing_commentary_values", "column": column, "count": null_count})

    event_key = []
    for category in ("match", "innings", "over", "delivery"):
        if candidates[category]:
            event_key.append(candidates[category][0])
    if event_key:
        duplicate_keys = int(frame.duplicated(subset=event_key, keep=False).sum())
        missing_keys = int(frame[event_key].isna().any(axis=1).sum())
        if duplicate_keys:
            issues.append(
                {
                    "type": "non_unique_candidate_event_key",
                    "columns": event_key,
                    "affected_rows": duplicate_keys,
                    "note": "May reflect legal extra deliveries or an incomplete key; inspect before alignment.",
                }
            )
        if missing_keys:
            issues.append(
                {"type": "missing_candidate_event_key_values", "columns": event_key, "affected_rows": missing_keys}
            )

    for column, report in identifiers.items():
        if not report["consistently_formatted"]:
            issues.append(
                {
                    "type": "inconsistent_identifier_format",
                    "column": column,
                    "formats": report["present_formats"],
                }
            )

    match_values: dict[str, list[Any]] = {}
    for column in candidates["match"]:
        match_values[column] = [_json_value(value) for value in frame[column].dropna().drop_duplicates().tolist()]

    row_hashes: Counter[str] = Counter()
    for row in frame.itertuples(index=False, name=None):
        canonical = json.dumps([_json_value(value) for value in row], ensure_ascii=False, separators=(",", ":"))
        row_hashes[hashlib.sha256(canonical.encode("utf-8")).hexdigest()] += 1
    return {
        "sheet": sheet_name,
        "row_count": int(len(frame)),
        "column_count": int(len(columns)),
        "columns": columns,
        "missing_values": missing,
        "duplicate_row_count": duplicate_rows,
        "candidate_fields": candidates,
        "identifier_format_checks": identifiers,
        "match_values": match_values,
        "potential_alignment_issues": issues,
        "sample_records": _records(frame, sample_size),
        "_row_hashes": row_hashes,
    }


def audit_file(path: Path, root: Path, sample_size: int = 3) -> dict[str, Any]:
    """Audit one file without mutating it."""
    tables = _read_tables(path)
    sheets = [_sheet_audit(frame, str(name), sample_size) for name, frame in tables.items()]
    all_columns = sorted({column for sheet in sheets for column in sheet["columns"]})
    row_hashes: Counter[str] = Counter()
    for sheet in sheets:
        row_hashes.update(sheet.pop("_row_hashes"))
    return {
        "path": path.relative_to(root).as_posix(),
        "format": path.suffix.lower().lstrip("."),
        "size_bytes": path.stat().st_size,
        "sha256": _sha256(path),
        "sheet_count": len(sheets),
        "row_count": sum(sheet["row_count"] for sheet in sheets),
        "columns": all_columns,
        "sheets": sheets,
        "_row_hashes": row_hashes,
    }


def audit_dataset(root: Path, sample_size: int = 3) -> dict[str, Any]:
    """Audit every supported data file under *root*."""
    supplied_root = Path(root)
    root = supplied_root.resolve()
    try:
        report_root = root.relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        # Keep shared reports portable without exposing a contributor's home path.
        report_root = root.name
    files = discover_data_files(root)
    file_results = [audit_file(path, root, sample_size=sample_size) for path in files]
    signatures = Counter(tuple(result["columns"]) for result in file_results)
    cross_file_overlaps = []
    for index, left in enumerate(file_results):
        left_parent = Path(left["path"]).parent
        for right in file_results[index + 1 :]:
            if Path(right["path"]).parent != left_parent or left["columns"] != right["columns"]:
                continue
            shared = left["_row_hashes"] & right["_row_hashes"]
            if shared:
                cross_file_overlaps.append(
                    {
                        "left_file": left["path"],
                        "right_file": right["path"],
                        "shared_row_occurrences": sum(shared.values()),
                        "shared_unique_row_hashes": len(shared),
                    }
                )
    for result in file_results:
        result.pop("_row_hashes")
    issue_counts = Counter(
        issue["type"]
        for result in file_results
        for sheet in result["sheets"]
        for issue in sheet["potential_alignment_issues"]
    )
    return {
        "audit_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_root": report_root,
        "supported_suffixes": sorted(SUPPORTED_SUFFIXES),
        "file_count": len(file_results),
        "total_rows_across_files": sum(result["row_count"] for result in file_results),
        "column_signature_count": len(signatures),
        "column_signature_frequencies": [
            {"columns": list(columns), "file_count": count}
            for columns, count in signatures.most_common()
        ],
        "potential_alignment_issue_counts": dict(sorted(issue_counts.items())),
        "cross_file_overlap_pair_count": len(cross_file_overlaps),
        "cross_file_overlaps": cross_file_overlaps,
        "files": file_results,
    }


def write_json(audit: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _markdown_value(value: Any, limit: int = 120) -> str:
    text = json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value
    text = text.replace("|", "\\|").replace("\r", " ").replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def render_markdown(audit: dict[str, Any]) -> str:
    """Render a compact, human-readable report from an audit dictionary."""
    lines = [
        "# Dataset audit",
        "",
        f"- Generated (UTC): `{audit['generated_at_utc']}`",
        f"- Dataset root: `{audit['dataset_root']}`",
        f"- Supported files discovered: **{audit['file_count']}**",
        f"- Rows across files: **{audit['total_rows_across_files']:,}**",
        f"- Distinct column signatures: **{audit['column_signature_count']}**",
        "",
        "Counts across files are not counts of unique deliveries because combined tournament workbooks can overlap per-match workbooks.",
        "",
        "## Potential alignment signals",
        "",
    ]
    issue_counts = audit["potential_alignment_issue_counts"]
    if issue_counts:
        lines.extend(f"- `{name}`: {count} sheet(s)" for name, count in issue_counts.items())
    else:
        lines.append("- No heuristic issues detected.")
    lines.append(f"- Cross-file pairs sharing exact rows: {audit['cross_file_overlap_pair_count']}")

    if audit["cross_file_overlaps"]:
        lines.extend(["", "### Exact cross-file row overlaps", ""])
        for overlap in audit["cross_file_overlaps"]:
            lines.append(
                f"- `{overlap['left_file']}` and `{overlap['right_file']}`: "
                f"{overlap['shared_row_occurrences']:,} shared row occurrence(s)."
            )

    lines.extend(
        [
            "",
            "## File inventory",
            "",
            "| File | Rows | Sheets | Columns | Duplicate rows |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for result in audit["files"]:
        duplicates = sum(sheet["duplicate_row_count"] for sheet in result["sheets"])
        lines.append(
            f"| `{result['path']}` | {result['row_count']:,} | {result['sheet_count']} | "
            f"{len(result['columns'])} | {duplicates:,} |"
        )

    lines.extend(["", "## Per-file details", ""])
    for result in audit["files"]:
        lines.extend(
            [
                f"### `{result['path']}`",
                "",
                f"SHA-256: `{result['sha256']}`",
                "",
            ]
        )
        for sheet in result["sheets"]:
            lines.extend(
                [
                    f"#### Sheet `{sheet['sheet']}`",
                    "",
                    f"Rows: {sheet['row_count']:,}; duplicate rows: {sheet['duplicate_row_count']:,}.",
                    "",
                    "Columns: " + ", ".join(f"`{column}`" for column in sheet["columns"]),
                    "",
                    "Candidate fields: "
                    + "; ".join(
                        f"{field}={', '.join(columns) if columns else 'none'}"
                        for field, columns in sheet["candidate_fields"].items()
                    ),
                    "",
                    "Missing values: "
                    + ", ".join(f"`{column}`={count}" for column, count in sheet["missing_values"].items()),
                    "",
                ]
            )
            if sheet["identifier_format_checks"]:
                lines.append("Identifier formats:")
                lines.append("")
                for column, check in sheet["identifier_format_checks"].items():
                    lines.append(
                        f"- `{column}`: {check['format_counts']}; consistently formatted={check['consistently_formatted']}"
                    )
                lines.append("")
            if sheet["potential_alignment_issues"]:
                lines.append("Potential alignment issues:")
                lines.append("")
                for issue in sheet["potential_alignment_issues"]:
                    lines.append(f"- `{issue['type']}`: {_markdown_value(issue)}")
                lines.append("")
            lines.append("Sample records:")
            lines.append("")
            if not sheet["sample_records"]:
                lines.append("- Empty sheet.")
            for record in sheet["sample_records"]:
                summary = "; ".join(f"{key}={_markdown_value(value)}" for key, value in record.items())
                lines.append(f"- {summary}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_markdown(audit: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(audit), encoding="utf-8")

