# Source B import format

Put each independently observed Source-B commentary record on one row of a CSV
or Excel worksheet. Do not combine multiple matches in one unlabeled sheet.
Keep the downloaded/raw file unchanged under `data/raw/`; create a separate
copy in this format for ingestion.

The empty header template is `templates/source_b_import_template.csv`.

## Pilot collection targets

Start with the 2025 Champions Trophy final if the provider has usable
commentary for it. That match covers five of the eight existing pilot windows.
One complete over is enough for an initial alignment check.

| Match | CricLens match ID | Innings | Ball-label over prefixes |
|---|---|---:|---|
| 2025 Champions Trophy final, India vs New Zealand | 1466428 | 1 | `5.x`, `27.x`, `28.x` |
| 2025 Champions Trophy final, India vs New Zealand | 1466428 | 2 | `2.x`, `5.x` |
| 2024 T20 World Cup final, India vs South Africa | 1415755 | 1 | `17.x`, `18.x` |
| 2024 IPL final, Sunrisers Hyderabad vs Kolkata Knight Riders | 1426312 | 1 | `17.x` |

Use the prefix on the delivery labels, because a provider may display the
completed over number differently. Keep all available entries for the
selected over, including repeated deliveries. Keep the original labels and
row order in the provider export. These targets are for development and
alignment checks.

## Required columns

| Column | Meaning |
|---|---|
| `source_record_id` | Unique stable ID, such as the provider's item ID or `filename#row=12`. |
| `match_id` | CricLens/Cricsheet match ID when known. |
| `innings_number` | `1`, `2`, and so on. |
| `over_number` | Zero-based over number matching Cricsheet's `actual_delivery` labels. |
| `commentary_original` | Exact observed Source-B text, without rewriting. |

## Strongly recommended columns

- `delivery_label`: for example `18.4`; use `18.1#2` for a repeated label.
- `publisher`, `source_url`, and `retrieved_at_utc`.
- `match_name`, `team_1`, and `team_2` for manual identity checks.

One row may contain a single delivery comment or an entire over comment. If an
over contains several separate provider entries, retain separate rows and give
each its own `source_record_id`. Leave `delivery_label` blank only when the
provider does not expose delivery-level identifiers.

Validate a prepared file with:

```powershell
python scripts/validate_source_b.py path\to\source_b.csv --pilot-windows data/interim/phase2a/calibration_windows.jsonl
```

The validator checks required fields, unique record IDs, numeric innings/over
values, delivery-label formatting, and how many matches and over windows are
represented. It does not claim that two matches are aligned merely because
their labels look compatible.

With `--pilot-windows`, the report also lists delivery candidates and
structured records without a unique candidate. A repeated label such as
`5.1` requires review unless an occurrence suffix identifies it. Multiple
entries that point to the same delivery are flagged for review. An over-only
entry can be checked at the window level. Before using a paired over,
compare the match identity and outcomes around any extras or gaps.
