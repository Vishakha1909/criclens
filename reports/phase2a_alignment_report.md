# Phase 2A structured-data alignment report

Generated (UTC): `2026-11-09T09:44:35.115521+00:00`

These matches are engineering smoke tests, not the final experimental sample.
No second commentary source is represented here.

| Match ID | Source-A rows | Cricsheet rows | Matched | A only | Cricsheet only | Missing commentary |
|---|---:|---:|---:|---:|---:|---:|
| 1415755 | 251 | 251 | 251 | 0 | 0 | 0 |
| 1426312 | 184 | 184 | 184 | 0 | 0 | 0 |
| 1466428 | 609 | 609 | 609 | 0 | 0 | 0 |

## Field agreement on matched deliveries

### Match `1415755`

- `runs_total`: 251 agree; 0 disagree
- `runs_batter`: 251 agree; 0 disagree
- `is_wide`: 251 agree; 0 disagree
- `is_no_ball`: 251 agree; 0 disagree
- `is_wicket`: 251 agree; 0 disagree

### Match `1426312`

- `runs_total`: 184 agree; 0 disagree
- `runs_batter`: 184 agree; 0 disagree
- `is_wide`: 184 agree; 0 disagree
- `is_no_ball`: 184 agree; 0 disagree
- `is_wicket`: 184 agree; 0 disagree

### Match `1466428`

- `runs_total`: 609 agree; 0 disagree
- `runs_batter`: 609 agree; 0 disagree
- `is_wide`: 609 agree; 0 disagree
- `is_no_ball`: 609 agree; 0 disagree
- `is_wicket`: 609 agree; 0 disagree

## Event coverage in source A

- `1415755`: 41 boundaries, 15 wickets, 9 wides, 2 no-balls, and 11 repeated-label rows.
- `1426312`: 27 boundaries, 12 wickets, 10 wides, 0 no-balls, and 10 repeated-label rows.
- `1466428`: 41 boundaries, 13 wickets, 15 wides, 0 no-balls, and 15 repeated-label rows.

## Interpretation

Alignment uses `(match_id, innings_number, delivery_label, occurrence)`.
The occurrence component distinguishes repeated labels caused by wides and no-balls.
Disagreements are retained as evidence and are not silently corrected.
Exact structured agreement does not establish commentary provenance or source independence.
