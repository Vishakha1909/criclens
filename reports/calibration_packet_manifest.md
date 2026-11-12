# Source-A calibration packet manifest

Date prepared: 2026-11-09

## Scope

Two independent annotator workbooks were created locally for the Source-A-only
dry run. Each workbook contains the same eight one-over windows selected by
`scripts/sample_calibration_windows.py`: two wicket windows, two extra windows,
two boundary windows, and two quiet windows.

The workbooks contain no Source B text and must not be interpreted as a
multi-source annotation exercise or held-out evaluation. They are intended to
test information-unit boundaries, label definitions, and the usability of the
annotation instructions before Source B is obtained.

## Files and access

- Local packet directory: `outputs/2026-11-09_criclens_calibration/`
- Annotator IDs: `annotator_01` and `annotator_02`
- Workbook sheets: `Instructions`, `Windows`, `Unit annotations`, and `Codebook`
- Unit capacity: 12 blank unit slots per window, 96 per annotator

The packet directory is Git-ignored because the workbooks contain controlled
excerpts of broadcast-derived commentary. The repository maintainer authorized
noncommercial academic use orally on 2026-11-12, but public redistribution was
not documented. Share each workbook privately with only its assigned annotator.
Do not publish the files or commit them to the repository.

## Independence and analysis

Annotators must work independently and must not view each other's workbook.
Because annotators independently choose atomic unit boundaries, their unit IDs
are intentionally annotator-specific. Equivalent units must be matched during
a separate adjudication step before categorical agreement such as Cohen's
kappa is calculated.

## Verification

- Both exported workbooks reopen successfully.
- Each contains four sheets, eight unique windows, and 96 unique unit slots.
- Dropdown or numeric validation is present for controlled labels.
- Formula-error scans return no matches.
- Every sheet was rendered and visually inspected for clipping and readability.
