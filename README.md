# CricLens

CricLens is a Boston University CS 599 Advanced NLP research project on
information coverage and factual faithfulness in multi-source cricket
commentary summarization.

CricLens includes delivery alignment, local recap generation, and blinded
coverage and faithfulness scoring. The paired pilot compares single-feed
and two-feed direct recaps with a three-fact method. The two-match extension
compares direct generation, salience selection, MMR, and evidence-aware MMR.

## Project article

[What Gets Lost When AI Summarizes Cricket?](https://medium.com/@vishakhakumaresan2001/what-gets-lost-when-ai-summarizes-cricket-d3bd79c45957) — a walkthrough of the data pipeline, experiments, and findings.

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
git clone https://github.com/AmitBhowmick01/Cricket-Ball-By-Ball-Commentary-Datasets.git data/raw/Cricket-Ball-By-Ball-Commentary-Datasets
git -C data/raw/Cricket-Ball-By-Ball-Commentary-Datasets checkout --detach b16a6fad38a8d5d3a9e49ec8c857156875cfe081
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

## Reproduce the multi-source experiments

1. **Source A:** Use the Bhowmick dataset and revision documented above.
2. **Cricsheet:** Obtain the ODI and T20 JSON archives listed by
   [the fetch script](scripts/fetch_cricsheet.py) from the
   [Cricsheet downloads page](https://cricsheet.org/downloads/). Use the
   recorded archive hashes for exact reproduction. Run the Phase 2A
   commands above and `python scripts/sample_calibration_windows.py` to
   prepare the alignment and calibration windows.
3. **Source B:** The two inputs are Cricbuzz's delivery-by-delivery
   commentary for the [2025 Champions Trophy final](https://www.cricbuzz.com/live-cricket-scores/112469/ind-vs-nz-final-icc-champions-trophy-2025)
   (Cricsheet `1466428`) and the
   [2024 T20 World Cup final](https://www.cricbuzz.com/live-cricket-scores/87878/south-africa-vs-india-29-jun-2024)
   (Cricsheet `1415755`). The study used manually collected commentary.
   With authorized copies, convert one innings at a time with
   `python scripts/prepare_cricbuzz_paste.py --help`. Save a provenance JSON
   for each match with `source_url`, `cricsheet_match_id` and an `innings`
   list. Each innings entry must contain `derived_csv`, the CSV's filename
   relative to that provenance file. See [the import format](docs/source_b_import.md).

Keep Source B, source excerpts, raw annotations, and generated recaps local.
The published match pages can help locate the inputs. Exact result
reproduction uses the original source snapshots and human rating files.
Regenerating recaps alone does not reproduce human judgments.

With those inputs in place, from the repository root run:

```powershell
# The original four-over summary pilot uses the Champions Trophy provenance.
python -m scripts.build_cricbuzz_pairs
python -m scripts.generate_paired_summaries

# The fresh extension uses both matches.
python -m scripts.build_cricbuzz_pairs --provenance data/interim/cricbuzz/provenance.json --provenance data/interim/cricbuzz/t20_final/provenance.json --output data/interim/cricbuzz/two_match
python -m scripts.run_claim_selection
python -m scripts.score_claim_selection path/to/filled_two_match_annotations.md --check
python -m scripts.score_claim_selection path/to/filled_two_match_annotations.md
python -m scripts.score_claim_selection path/to/filled_two_match_annotations.md --filled path/to/filled_recap_packet.md
python -m scripts.analyze_claim_selection
```

Generation requires local Ollama with `qwen3:4b-instruct` installed. The run
records model digest, prompt settings, and input hashes. Use the original
pilot annotation and rating files with
`python -m scripts.analyze_paired_annotations --help` and
`python -m scripts.score_paired_summaries --help`. Original human labels
and commentary-bearing inputs are needed to reproduce reported counts.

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

## Run the Source-A fallback experiment

The separate Source-A experiment compares a direct summary
with a three-information-unit summary on the eight annotated Source-A windows.
The exact protocol and prompts are frozen in
`docs/source_a_fallback_experiment.md`. Packet generation requires the
original local summaries file
`config/source_a_fallback_summaries_v1.json` and the held-back model workbook.
The raw summaries, recaps, and annotation workbooks stay local.

```powershell
python scripts/prepare_fallback_experiment.py
node scripts/build_fallback_workbooks.mjs
python scripts/analyze_model_errors.py
python scripts/audit_summary_facts.py
```

After two annotators independently complete the generated workbooks, calculate
the blinded results with:

```powershell
python scripts/analyze_fallback_experiment.py `
  outputs\2026-12-03_source_a_fallback\criclens_fallback_annotator_01.xlsx `
  outputs\2026-12-03_source_a_fallback\criclens_fallback_annotator_02.xlsx `
  --key outputs\2026-12-03_source_a_fallback\system_key.json
```

Do not inspect `system_key.json` until both workbooks are complete. The script
reports direct-versus-unit results only after the blind labels are decoded.
It also reports partial-credit metrics, macro-window system differences,
seeded bootstrap confidence intervals, sign-test p-values, leave-one-window-out
sensitivity, and Cohen's kappa.

## Build the scorecard-only baseline

Build the structured-only comparison for the same eight development overs
with `python scripts/build_scorecard_baseline.py`. The generated recaps and
evidence card are under `data/interim/scorecard_baseline/`. See the matched
source comparisons in [the experiment plan](docs/experiment_plan.md).

## Validate additional Source B material

Copy observed records into the header format documented in
`docs/source_b_import.md`, then run:

```powershell
python scripts/validate_source_b.py path\to\source_b.csv
```

The validator never scrapes or rewrites raw commentary. It checks whether the
file is structurally ready for match/innings/over alignment and writes
`reports/source_b_intake.json`.

