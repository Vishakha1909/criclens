# Source-A fallback summarization experiment

Status: frozen pilot protocol for the poster-stage experiment on 2026-12-03.

Scope amendment on 2026-12-04. One annotator may complete blinded summary
scoring. Report this as single-annotator pilot evaluation and omit
inter-annotator agreement for summary scores. The earlier two-person
annotation calibration is a separate experiment.

## Research question

For the eight one-over Source-A calibration windows, does a fixed three-information-unit pipeline trade summary coverage for factual support differently from direct summarization?

This experiment tests the proposal's direct-versus-information-unit comparison. It does **not** test multi-source complementarity because Source B has not yet been ingested.

## Inputs and systems

- Input unit: one over, normally six legal deliveries; wides and no-balls can create additional delivery occurrences.
- Direct system: the complete Source-A commentary window.
- Unit pipeline: the three held-back model units with highest predicted salience. Ties retain workbook order.
- Length control: at most 45 words for both systems.
- Evaluation set: the same eight windows annotated independently by two humans.

The prior held-back unit extraction is reused because it was completed before this summarization pilot. Its exact conversational extraction prompt, sampling parameters, and seed were not frozen. Therefore, the unit-extraction stage is a pilot input rather than a fully reproducible final baseline. The prompts, summaries, selection rule, blinded ordering seed, and scoring protocol used from this point onward are frozen in the repository.

## Exact prompts

### Direct summarization

```text
You are summarizing one over of written cricket commentary.

Write one concise summary of at most 45 words. Preserve the most important events and outcomes. Use only facts supported by the supplied commentary. Do not add scorecard facts, explanations, or background knowledge that are absent from the commentary. Resolve repeated delivery labels such as 5.1#2 as separate delivery occurrences.

Return only the summary.

COMMENTARY WINDOW:
{source_a_commentary}
```

### Information-unit realization

```text
You are given exactly three selected atomic information units from one over of cricket commentary.

Write one fluent summary of at most 45 words using only these units. You may combine or reorder them, but you must not add a new event, outcome, score, player, cause, or evaluation. Return only the summary.

SELECTED UNITS:
1. {unit_1}
2. {unit_2}
3. {unit_3}
```

## Generation record

The summaries were produced in a Codex interactive session. The project runtime did not expose an exact backend model identifier, temperature, or seed. This limitation is recorded in `config/source_a_fallback_v1.json`; no unsupported configuration value is invented.

## Blinding and annotation

The two systems receive randomized labels within each window using seed `5992026`. Both annotators receive the same labels and independently complete two tasks:

1. Coverage: mark whether each human-consensus salient unit is expressed in the summary (`yes`, `partial`, or `no`).
2. Claim support: mark every pre-segmented summary claim as `supported`, `partial`, `unsupported`, or `contradicted`; optionally link it to a consensus unit and identify redundant claims.

The system key remains outside version control in `outputs/` until scoring is complete.

## Returned workbooks

Check either workbook as it arrives:

```powershell
python scripts/analyze_fallback_experiment.py returned_01.xlsx --packet outputs/2026-12-03_source_a_fallback/experiment_packet.json --check-only
```

The check compares the fixed coverage and claim rows with the original
packet and counts missing or invalid labels. When a workbook is complete, pass
its path (and optionally a second completed workbook), the same `--packet`, and the experiment's
`--key outputs/2026-12-03_source_a_fallback/system_key.json` to score them.
Targets, summary text, and annotation decisions come from the frozen pilot.

## Metrics

- Salient-unit recall: consensus salient units marked `yes`, divided by all consensus salient units. Partial coverage is reported separately and is not counted as full recall.
- Unit precision: summary claims linked to at least one human-consensus unit, divided by all summary claims.
- Supported-claim rate: claims marked `supported`, divided by all summary claims.
- Unsupported claims: number marked `unsupported` or `contradicted`.
- Redundancy: claims marked as duplicates of another claim, divided by all summary claims.

Metrics are reported for each annotator and after adjudication or exact label agreement. The small eight-window sample supports a pilot comparison and error analysis, not a broad population claim.
