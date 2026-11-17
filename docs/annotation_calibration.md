# Annotator calibration packet

Status: draft for a Source-A-only dry run and later two-source calibration.
The examples below are synthetic teaching examples, not observations from the
dataset and not experimental results.

## Who can annotate

A cricket-literate friend, classmate, or colleague may annotate from any
country. They should understand overs, legal deliveries, extras, wickets,
score state, and common shot/bowling terminology. NLP expertise is unnecessary.

Use pseudonymous IDs such as `annotator_01` and `annotator_02`. Do not collect
unnecessary personal information. Each annotator must work independently on
the held-out subset before adjudication.

## Calibration sequence

1. Read `docs/annotation_guidelines.md` completely.
2. Label the synthetic examples below independently.
3. Compare decisions and discuss ambiguous unit boundaries.
4. Revise guidelines only during calibration, recording every revision.
5. Label a small real development set independently after Source B is secured.
6. Freeze the guidelines before held-out evaluation.

Do not calculate final agreement on calibration examples. They are training
material, not evaluation data.

## Synthetic example 1: shared outcome, unique technique

**Source A:** `[7.3] Patel drives through cover for four.`

**Source B:** `[7.3] Four runs. Patel reaches the boundary after leaning into a
full delivery.`

Possible atomic units:

| Unit | A relation | B relation | Type | Status |
|---|---|---|---|---|
| Patel scores four runs | explicit | explicit | delivery outcome | verified if structured evidence agrees |
| The shot goes through cover | explicit | not present | player action | not verifiable from score data |
| The delivery is full | not present | explicit | player action | not verifiable from score data |
| Patel leans into the shot | not present | explicit | player action | not verifiable from score data |

Do not merge all four propositions into one unit because their source-presence
labels differ.

## Synthetic example 2: repeated display label after a wide

**Source A:** `[12.4#1] Wide outside off. [12.4#2] Dot ball defended.`

**Source B:** `[12.4#1] The bowler loses the line. [12.4#2] The batter blocks the
legal delivery.`

The occurrence suffix distinguishes two events with the same display label.
Annotators should not treat them as contradictory descriptions of one ball.

## Synthetic example 3: interpretation and attribution

**Source A:** `The captain appears frustrated with the fielding.`

**Source B:** `A misfield allows the second run.`

The misfield/run can be an objective event claim. Frustration is an
interpretation expressed by Source A. A generated sentence stating “The captain
was frustrated” without preserving uncertainty may be an attribution or
certainty error even though similar words appear in the input.

## Independent labeling checklist

- Confirm that the passages describe the same window.
- Write minimal propositions without importing outside cricket knowledge.
- Attach at least one exact evidence span to each unit.
- Label A and B separately before deriving shared/A-only/B-only status.
- Use `uncertain` when wording does not support a confident decision.
- Preserve subjective attribution and uncertainty.
- Do not see the other annotator's labels before submission.

## Adjudication

After both independent files are locked, compare unit boundaries first. Align
equivalent units, then discuss relation, type, factual status, and salience.
Store the adjudicated result separately; never overwrite either original file.
Record a short reason for every change.

## Completed Source-A calibration

On 2026-11-16, the project lead attested that two cricket-literate humans had
completed the eight-window Source-A packet independently. Their original files
were hashed and preserved locally. The held-back model workbook was unblinded
only after the human files were locked. Conservative exact-span results,
unmatched-unit diagnostics, and the exploratory model comparison are recorded
in `reports/calibration_agreement.md`.

This exercise calibrates unit boundaries and labels. It is not the final
held-out set and does not evaluate multi-source complementarity.
