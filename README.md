# CricLens

CricLens is a Boston University CS 599 Advanced NLP research project on
information coverage and factual faithfulness in multi-source cricket
commentary summarization.

Phase 1 provides a reproducible dataset audit. Phase 2A adds source-A delivery
normalization, Cricsheet-backed factual checks, and annotation/evaluation
protocols. It does not implement summarization, scraping, or a frontend.

## Repository layout

```text
data/raw/          original source files; never edited
data/interim/      inspected or cleaned derivatives
data/processed/    future aligned commentary records
src/criclens/      reusable Python modules
scripts/           command-line entry points
notebooks/         exploratory analysis
tests/             automated tests
reports/           generated audits, findings, and figures
docs/              research notes and annotation guidelines
```

## Setup

Requires Python 3.11 or newer.

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

Python 3.13 was used for the recorded Phase 1 run; any supported Python 3.11+
interpreter may be substituted.

The starting dataset is intentionally ignored by Git to avoid silently
re-publishing third-party commentary. To reproduce the local source snapshot:

```powershell
git clone --depth 1 https://github.com/AmitBhowmick01/Cricket-Ball-By-Ball-Commentary-Datasets.git data/raw/Cricket-Ball-By-Ball-Commentary-Datasets
git -C data/raw/Cricket-Ball-By-Ball-Commentary-Datasets rev-parse HEAD
```

The Phase 1 reports were produced from upstream commit
`b16a6fad38a8d5d3a9e49ec8c857156875cfe081`. Because a branch can move, use
that commit hash when comparing results.

## Run the audit

```powershell
python scripts/audit_dataset.py data/raw/Cricket-Ball-By-Ball-Commentary-Datasets
pytest
```

The audit writes `reports/dataset_audit.json` and
`reports/dataset_audit.md`. Supported source formats are CSV, XLSX, and XLSM.
Legacy binary XLS files are not read because doing so would require an extra
dependency; the current source snapshot contains XLSX files only. The two
detailed audit outputs are intentionally Git-ignored because their sample
records may contain third-party commentary text; regenerate them locally.

## Run the Phase 2A structured-data pilot

Download and hash-check the untouched Cricsheet JSON archives, then run:

```powershell
python scripts/fetch_cricsheet.py
python scripts/prepare_phase2a.py
python scripts/build_pilot_windows.py
```

The command reads the three engineering matches listed in
`config/pilot_matches.json`, writes normalized derivatives under
`data/interim/phase2a/`, and produces the Phase 2A alignment reports. These
matches test the pipeline; they are not the final experimental sample.

The window command aggregates exactly aligned deliveries into one-over pilot
records and creates an annotation-ready CSV under `data/interim/phase2a/`.
It leaves every source-B field empty until a permitted independent source is
obtained; the generated report contains counts but no commentary text.

## Research safeguards

- Keep `data/raw/` immutable. Derivatives belong in `data/interim/` or
  `data/processed/`.
- Record source URL, commit or retrieval date, and file hash for every source.
- Do not treat repository licensing as proof that embedded third-party text
  can be redistributed.
- Do not scrape a second provider without documented permission or terms.
- Never label synthetic or model-generated commentary as observed source data.

See [the Phase 1 feasibility report](reports/phase1_feasibility.md) and
[the proposed aligned-data schema](docs/data_schema.md).

Research design documents include the [contribution statement](docs/contributions.md),
[related-work review](docs/related_work.md), [experiment plan](docs/experiment_plan.md),
and [BibTeX library](docs/references.bib).

The source-independent evaluation package also contains an
[annotator calibration packet](docs/annotation_calibration.md), blank CSV forms
under `templates/`, [prompt interfaces](docs/prompt_specifications.md), a run
manifest template, and dependency-free agreement/classification helpers in
`src/criclens/evaluation.py`. The anonymized midway manuscript and compiled PDF
are under `paper/`.

Additional reproducible commands:

```powershell
python scripts/sample_calibration_windows.py
python scripts/analyze_annotation_agreement.py path\to\annotator_01.xlsx `
  path\to\annotator_02.xlsx `
  --model outputs\01a1bf5f-ffc7-72c0-820e-6f69cf0e45d6_model_holdback\criclens_calibration_annotator_model.xlsx `
  --model-id gpt-5.6-sol --model-run-date 2026-11-12
python scripts/package_midway.py
python scripts/evaluate_labels.py annotator_01.csv annotator_02.csv `
  --key unit_annotation_id --label factual_status
```

The calibration sample is Source A only and must not be treated as a final
multi-source or held-out evaluation set.

