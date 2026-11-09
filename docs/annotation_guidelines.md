# CricLens annotation guidelines (pilot draft)

Status: ready for a small dry run, but not frozen for the final study. The
guidelines must be revised after a permitted second commentary source is
available and annotator disagreements have been reviewed.

## Objective

Annotators identify atomic information units in two aligned commentary
passages and record which source expresses each unit. The annotations measure
shared coverage, complementary coverage, conflicts, salience, and the support
available for later summary claims.

Commentary is evidence, not automatically truth. Structured match records can
verify objective delivery outcomes but not every tactical or evaluative claim.

## Annotation materials

For each window, an annotator receives:

- match and innings identifiers;
- the bounded event window;
- source A and source B text, with neutral source labels;
- structured delivery records for objective cross-checking; and
- no generated summary and no system identity during information-unit labeling.

The default pilot unit is one completed over. A window may be expanded by one
adjacent over when a sentence clearly refers across the boundary. Every
expansion must be recorded. This convention is provisional until source B is
known.

## Step 1: verify the alignment

Assign one alignment label:

- `accepted`: both passages cover the same event window;
- `partial`: overlap exists but one passage also covers neighboring events;
- `rejected`: passages do not cover the same event window; or
- `uncertain`: available evidence is insufficient.

Do not annotate information units for rejected alignments.

## Step 2: write atomic information units

An information unit is the smallest proposition that can independently be
supported or rejected. Use neutral wording and preserve uncertainty.

Split conjunctions when either part could receive a different source or
factuality label. For example, “the batter hit four and reached fifty” becomes
two units: the boundary and the milestone. Do not split a player, action, and
outcome when doing so would destroy the proposition.

Do not copy colorful wording when a source-neutral statement is possible.
Do not add cricket knowledge that neither source expresses.

## Step 3: assign an information type

- `delivery_outcome`: runs, extras, wicket, dot ball, or legal-delivery result;
- `score_state`: total, wickets, target, rate, milestone, or match state;
- `player_action`: shot, delivery, fielding action, movement, or technique;
- `tactical`: plan, field placement, matchup, or strategic choice;
- `conditions`: pitch, weather, ball behavior, venue, or playing conditions;
- `context`: tournament, record, prior event, crowd, injury, or biography;
- `evaluation`: praise, criticism, emotion, prediction, or other interpretation;
- `other`: none of the above, with a note.

## Step 4: label each source's relation to the unit

Apply one label independently to source A and source B:

- `explicit`: the source directly states the unit;
- `entailed`: the unit follows clearly without additional cricket knowledge;
- `contradicted`: the source states an incompatible proposition;
- `not_present`: the source neither supports nor contradicts it; or
- `uncertain`: wording or alignment makes the relation unclear.

`shared` means both relations are `explicit` or `entailed`. `a_only` and
`b_only` are derived similarly. Do not enter these derived labels manually.

## Step 5: factual status

Use structured match data where applicable and assign:

- `verified`: evidence confirms the objective proposition;
- `contradicted`: evidence confirms an incompatibility;
- `not_verifiable`: the available evidence cannot decide it;
- `interpretation`: a subjective or evaluative statement, not an event fact;
- `disputed`: sources or evidence conflict and adjudication is required.

A correctly attributed opinion is not a factual error. An opinion rewritten as
an objective fact may become an attribution error during summary evaluation.

## Step 6: salience

Use this three-point pilot scale:

- `0` incidental detail;
- `1` useful supporting information; or
- `2` central to understanding the window.

Annotators judge salience independently. The final threshold for coverage
metrics will be fixed after the pilot, not chosen after seeing model results.

## Independence and adjudication

Two annotators label the held-out evaluation subset independently. Preserve
both original annotations. An adjudicator then resolves disagreements in a
separate field; never overwrite the independent labels.

Report agreement for alignment status, source relations, information type,
factual status, and salience. Use Cohen's kappa for two complete categorical
label sets and Krippendorff's alpha when missing labels or additional
annotators make kappa unsuitable.

## Quality checks

- Every unit must be traceable to at least one source span.
- Every `verified` or `contradicted` objective unit must cite structured
  evidence when such evidence is available.
- Reject duplicate or compound units during adjudication.
- Keep source identities blinded where practical.
- Do not use LLM-produced annotations as human ground truth.
- Record unresolved cases rather than forcing agreement.

