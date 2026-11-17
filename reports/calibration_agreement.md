# CricLens calibration agreement

Status: Source-A-only calibration result, not final multi-source evaluation.

## Provenance

On 2026-11-16, the project lead stated that the two workbooks were completed independently by two human annotators. This is a user-provided attestation and was not independently verified from workbook metadata.

- Annotator A file: `ann1_filled_copy.xlsx` (SHA-256 `de5d583a61ce502a4619b77dbc36a62aa8e860dbf180b04ea75be122d98ac9b6`)
- Annotator B file: `ann2_filled_reviewed.xlsx` (SHA-256 `7eab03cf1c12e936a7335d37d6ad2318a2b88146f3ab111ea6d9ba4c7d753867`)
- Original workbooks were read without modification and remain local because commentary redistribution rights are not established.

## Conservative alignment result

- Annotator A units: 89
- Annotator B units: 75
- Exact evidence-span matches: 65
- Exact-span Dice agreement: 79.3%
- Exact-span Jaccard agreement: 65.7%
- A units with an exact match: 73.0%
- B units with an exact match: 86.7%
- Ambiguous duplicate alignment keys excluded: A=0, B=1

A match requires the same window ID, delivery occurrence, and exact evidence span. Semantically equivalent units with different evidence boundaries remain unmatched; therefore these are conservative boundary-agreement figures.

## Labels on aligned units

| Field | Observed agreement | Cohen's kappa |
|---|---:|---:|
| Unit Type | 98.5% | 0.956 |
| Relation | 100.0% | undefined (no variance) |
| Factual Status | 96.9% | 0.858 |
| Salience | 87.7% | 0.798 |

## Unmatched-unit analysis

| Annotator | Unmatched units | Same delivery represented by peer | Delivery absent from peer |
|---|---:|---:|---:|
| A | 24 | 20 | 4 |
| B | 10 | 10 | 0 |

- Annotator A unmatched types: {'player_action': 23, 'score_state': 1}; salience: {'0': 22, '1': 1, '2': 1}.
- Annotator B unmatched types: {'delivery_outcome': 3, 'player_action': 7}; salience: {'0': 4, '1': 4, '2': 2}.

These categories are structural diagnostics, not adjudicated semantic error labels. A same-delivery mismatch may reflect a different boundary, a different proposition, or an omitted detail.

## Held-back model diagnostic

The held-back workbook contains 82 model units. It was generated in Codex with `gpt-5.6-sol` on 2026-11-12 and was not shown to the humans before their files were locked. Exact conversational prompt text, sampling parameters, and a seed were not frozen, so this is an exploratory diagnostic rather than a reproducible final model baseline.

- Exact matches to 65 human-consensus spans: 33
- Human-consensus span coverage: 50.8%
- Exact-span Dice against human consensus: 44.9%

| Field | Human-consensus items | Observed agreement | Cohen's kappa |
|---|---:|---:|---:|
| Unit Type | 33 | 66.7% | 0.468 |
| Relation | 33 | 69.7% | 0.000 |
| Factual Status | 31 | 61.3% | 0.273 |
| Salience | 28 | 46.4% | 0.239 |

## Fixed-budget selection pilot

Each policy selects at most 3 extracted units per window. The target contains 29 exact-span human-consensus units with agreed salience of 1 or 2 across 8 windows.

| Policy | Selected | Covered target units | Precision | Micro recall | Macro window recall |
|---|---:|---:|---:|---:|---:|
| Lead | 24 | 5 | 20.8% | 17.2% | 14.7% |
| Model Salience | 24 | 8 | 33.3% | 27.6% | 21.1% |
| Oracle | 24 | 11 | 45.8% | 37.9% | 31.6% |

The model extractor's ceiling recall before budgeted selection is 55.2%. The oracle ranks only among units the model already extracted; it does not add missing claims.

Cohen's kappa is calculated only after exact-span alignment. It is not calculated row-by-row across independently selected unit lists. Human-human relation kappa is undefined because both humans use the same single label for every aligned unit.

## Limitations and next action

- This calibration uses one commentary source and eight windows; it does not test multi-source complementarity.
- Exact-span matching undercounts semantic matches with different boundaries.
- One repeated evidence key was excluded from automatic one-to-one alignment and requires adjudication.
- The next defensible step is human adjudication of the unmatched units while preserving both original workbooks, followed by freezing the annotation guidelines.
- The held-back model comparison is diagnostic only because its complete run configuration was not frozen.
- Do not present these calibration figures as final held-out evaluation results.
