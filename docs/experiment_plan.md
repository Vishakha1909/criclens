# CricLens preregistration-style experiment plan

Status: design draft. Counts and model identifiers remain unset until source B
and permitted model processing are confirmed.

## Research questions

- **RQ1:** What proportions and types of salient information are shared,
  source-A-only, source-B-only, or conflicting in aligned commentary windows?
- **RQ2:** At a fixed model and output budget, how do single-source, direct
  multi-source, and information-unit-based summaries differ in coverage,
  faithfulness, and redundancy?
- **RQ3:** How closely do reference-free automatic judgments agree with
  adjudicated human claim-level labels in this domain?

## Hypotheses

- **H1:** At least some aligned windows contain salient complementary units
  that are supported by only one source. The size and type distribution of the
  effect are empirical questions.
- **H2:** Direct multi-source summarization will recall more source-specific
  salient units than either matched single-source condition.
- **H3:** Explicit unit selection will reduce redundant content relative to
  direct multi-source summarization. Improvement in overall coverage or
  faithfulness is not assumed.
- **H4:** An automatic judge will disagree with humans on a nonzero fraction of
  unsupported, contradicted, attribution-error, and not-verifiable claims;
  aggregate accuracy alone will obscure some class-specific failures.

H2 and H3 are falsifiable expectations, not promised outcomes. Null or reversed
results must be retained.

## Dataset split

Split by match, not by window, so adjacent match context cannot leak across
development and evaluation. Final counts depend on permitted source overlap.

1. **Calibration:** a small set used to train annotators and revise guidelines.
2. **Development:** used to refine alignment, prompts, and judge formatting.
3. **Held-out evaluation:** frozen before final generation; a subset is labeled
   independently by two cricket-literate annotators and then adjudicated.

Do not tune prompts or thresholds on the held-out evaluation set.

## System conditions

Use the same generation model, decoding configuration, and output-length
budget for all conditions.

| ID | Input | Procedure | Purpose |
|---|---|---|---|
| A-only | Source A | Direct summary | Single-source baseline |
| B-only | Source B | Direct summary | Controls for source quality |
| AB-direct | A + B | Direct summary | Strong multi-source baseline |
| AB-units | A + B | Extract attributed units, merge, select, realize | Proposed staged method |
| AB-no-select | A + B | Extract/merge units, realize without salience selection | Selection-stage ablation |

If cost or time requires fewer conditions, retain A-only, B-only, AB-direct,
and AB-units. Both single-source conditions are important because either source
could be systematically richer.

## Primary metrics

### Dataset characterization

- proportion of units that are shared, A-only, B-only, conflicting, or
  uncertain;
- distribution by information type and salience; and
- alignment acceptance rate and disagreement categories.

### Summary coverage

- salient-unit recall;
- information-unit precision;
- A-only and B-only salient-unit recall; and
- redundant-unit rate.

### Faithfulness

- supported-claim rate;
- unsupported-claim rate;
- contradiction rate;
- attribution-error rate; and
- not-verifiable rate reported separately.

Report micro averages over units/claims and macro averages over windows. Pair
system comparisons by window and include uncertainty intervals rather than
only point estimates.

### Judge meta-evaluation

- per-class precision and recall;
- macro F1;
- confusion matrix; and
- agreement with adjudicated labels.

Claim decomposition and claim classification should be audited separately on a
small subset because decomposition errors can change the measured score.

## Human annotation

The primary annotator may label the full selected sample. A second
cricket-literate annotator may be a classmate, colleague, or knowledgeable
friend in any country. They must:

- receive the same written guidelines and calibration examples;
- label the held-out subset independently without seeing the first labels;
- use a pseudonymous ID;
- preserve their original labels before adjudication; and
- disclose any ambiguity rather than force agreement.

Report agreement for categorical labels and salience, plus the number and
types of adjudicated disagreements. Do not report an agreement statistic alone
without the underlying label distribution.

## Analysis discipline

- Freeze prompts, model version, settings, and metrics before held-out runs.
- Blind system identity during human summary evaluation.
- Randomize presentation order.
- Keep raw outputs, API metadata, and run manifests.
- Report every planned condition that was run, including failures.
- Do not infer source independence merely from different website names.
- Do not use Cricsheet to judge subjective commentary claims.

## Work independent of source B

The following can be completed before permission arrives:

- literature review and BibTeX library;
- ACL midway-paper scaffold and preliminary results tables;
- formal task definition, RQs, hypotheses, and metric formulas;
- annotation guidelines, calibration packet, and blank forms;
- source-A normalization and over-window construction;
- Cricsheet factual alignment and structured evidence export;
- scoring and agreement code with unit tests using explicitly synthetic test
  fixtures, never presented as observed data;
- prompt specifications without sending commentary to an external API; and
- reproducibility manifests and a private Git repository.

Source-B acquisition, pair alignment, real multi-source annotations,
summarization runs, and final evaluation remain dependent on permission and
overlap.
## Scorecard-only baseline and matched-source extension

Run `python scripts/build_scorecard_baseline.py` from the project root.
The script reads the calibration windows and writes a scorecard-only recap
for each over plus one Markdown evidence card under
`data/interim/scorecard_baseline/`. The JSON records the input hash,
word limit, and Cricsheet record IDs for each claim. Wicket counts describe
deliveries with a wicket record. Batter-run counts use the recorded runs
on a delivery and make no inference about shot type or boundary placement.

Use the templated recap as an editorial baseline. To measure the effect of
providing commentary, compare the same model and prompt with scorecard
alone, scorecard plus A, scorecard plus B, and scorecard plus A and B.
Then compare direct and information-unit generation on the same full
input. Keep the 45-word cap, record actual lengths, and counterbalance
the order of A and B in the combined input.

On a fresh set of aligned overs, have annotators label each salient unit
for support from A, B, and the scorecard before viewing system outputs.
Report counts and recall separately for units unique to A or B beyond
the scorecard, units shared by the feeds, and scorecard-verifiable units.
Treat a missing category as an unavailable recall estimate. Check
unsupported claims and source attribution alongside recall, and report
the window-level differences. The eight calibration overs are available
as a development sample while Source B and independent ratings are prepared.

### Paired-over annotation and scoring

1. Clear the match and delivery candidates for each over. Record any
   missing entries, ambiguous repeats, and differences in how the
   providers label deliveries. Select fresh overs from the cleared
   overlap before generating or inspecting summaries.
2. Have each annotator read both feeds and the scorecard independently.
   Record one factual proposition per row, its salience, and its
   support label and evidence pointer for each input. Preserve the
   independent labels and adjudicate disagreements before assigning
   reference unit IDs.
3. Distinguish an absent detail from an unclear or conflicting detail.
   Count a proposition as unique beyond the scorecard only when one
   feed supports it and the other feed and the scorecard lack support.
   Review conflict cases separately and retain commentary attribution.
4. Blind all conditions and have the annotators judge unit coverage
   and claim support. Report how many reference units are eligible for
   each category and how many each condition covers. Compare the
   combined input with each single-feed input on the same windows.
   Show actual summary lengths alongside the fixed cap.

### Final presentation priorities

The Champions Trophy final is ready for the primary paired comparison.
The frozen sample contains eight fresh overs across both innings. If
annotation time is limited, start with the first four in the manifest,
which cover all four sampling categories in innings one. Report the
actual number of scored overs and extend to innings two as time allows.

Use one annotator for the remaining ratings. Record the reference units
before exposing system outputs. Compare direct summaries with the
scorecard plus Source A, the scorecard plus Cricbuzz, and the scorecard
plus both. Compare direct and unit-based generation on the same combined
input as the second contrast. Use the same 45-word cap throughout.
Report source-specific salient-unit recall and claim support with their
denominators. The scorecard template is an editorial comparison.

The poster can already show alignment counts and the worked example.
The final results panel should use only completed ratings. The separate
Source-A workbook can supply a method comparison if paired summary
scoring is still underway. Add a second match for replication if its
commentary and scoring are ready in time.

### Paired summary scoring pilot

Use the first four overs of the original annotated Champions Trophy
packet. They were designated for the short evaluation before summary
generation. The conditions are scorecard plus Source A, scorecard plus
Cricbuzz, scorecard plus both, and three-unit selection from the combined
input followed by a separate realization step. All use the same local
Qwen3 model, two short sentences and a 45-word cap. Combined input
order alternates between overs. Record model digest, settings and exact
prompts in the local run file.

The scoring packet presents essential units plus units strictly unique
to either feed. Full coverage is the fraction of listed targets expressed,
with essential and exclusive counts also reported separately. Judge the
support for each sentence against the same paired evidence and scorecard.
This measures whether readers can verify the recap with the available
evidence. Sentence-level labels may represent compound propositions and
are distinct from the claim-level ratings in the Source-A pilot.

```powershell
python scripts/generate_paired_summaries.py
python scripts/score_paired_summaries.py
python scripts/score_paired_summaries.py --filled path/to/returned_scoring.md
```

## Final evaluation extension

Status: generation complete. All 32 recaps are saved in the private run
file and pass the two-sentence and 45-word checks. Human reference
annotations and blinded recap ratings are pending. The existing paired
pilot remains the scored result.
Freeze a fresh evaluation set before generating any summaries. Aim for eight
unused overs, four from each aligned final, and include both ordinary overs
and overs with a wicket, extras, or another noteworthy event. Select from
alignment and scorecard metadata, without inspecting system output. Document
the overs and selection procedure. This tests new overs from the two available
matches. Claims about generalization to unseen matches require more data.

### Claim selection

Extract the candidate claims once for each over. Attach the aligned delivery,
source and supporting span to each claim. Freeze the extraction and salience
outputs for use in all three selection variants:

1. **Salience:** select the three highest-ranked claims.
2. **MMR:** select up to three claims, rewarding salience and penalizing
   similarity to claims already chosen. Freeze the similarity measure and
   relevance weight using the development sample.
3. **MMR with evidence checks:** use the same MMR settings after merging
   equivalent claims for the same delivery, reconciling objective outcome
   conflicts when the scorecard records the field, and excluding unresolved
   conflicts from unqualified claims. Preserve a supported detail from a
   single feed when the other feed is silent. Preserve source pointers and
   log conflicts, decisions, and their evidence.

Generate summaries from selected claims with the same model, prompts and
45-word cap. Include direct summarization of both feeds and the scorecard as
the main generation baseline. Those four conditions yield 32 summaries on
eight overs. If scoring capacity permits, add a direct scorecard-only
condition with the same model and cap to estimate what commentary contributes.
Report per-over differences, exact denominators, and actual recap lengths.

The implemented comparison uses token Jaccard similarity and a fixed MMR
relevance weight of 0.65. Evidence checks use delivery-occurrence IDs and
typed outcome fields. Open-ended commentary claims merge only on normalized
text equality. The extractor supplies short source quotes, which are checked
against the original rows. A quote match verifies the pointer; human scoring
still checks that the claim accurately represents the quoted evidence.

Run these commands from the repository root using its Python environment and
local Ollama with `qwen3:4b-instruct` installed:

```powershell
python -m scripts.run_claim_selection --development
python -m scripts.run_claim_selection
python -m scripts.score_claim_selection path/to/filled_two_match_annotations.md --check
python -m scripts.score_claim_selection path/to/filled_two_match_annotations.md
python -m scripts.score_claim_selection path/to/filled_two_match_annotations.md --filled path/to/filled_recap_packet.md
```

The annotation template is
`data/interim/cricbuzz/two_match/paired_annotation_packet.md`. Fill it before
opening the recap scoring packet. The experiment stores private resumable runs
under `data/interim/cricbuzz/claim_selection/`. The current blind scoring
script records sentence support for continuity with the paired pilot. The
separate atomic-claim judge experiment below requires claim-level ratings.
The annotation check can run before generation finishes. The blinded packet
uses the batter name from the same Cricsheet record shown to the direct
condition, so annotators can verify player attribution. The scorer also
checks the frozen alignment inputs and rejects edits outside the rating cells.

Development check on the previously annotated Champions Trophy over
`1466428:i1:o49`: the local extractor returned eight quote-linked candidates.
The evidence-aware filter retained three distinct candidates, flagged three
scorecard-mismatch groups, and all four conditions generated two-sentence
recaps. The extractor omitted the known shot-direction discrepancy and tagged
a leg-bye as a batter run, causing the filter to drop the leg-bye candidate.
The scorecard comparison detects disagreement with the extracted field, so
this diagnostic does not establish that the commentary fact was wrong.
These are development observations rather than fresh-sample quality ratings.

The second development run reused the original extraction to isolate a
normalization change. Explicit leg-byes with a stated count now remain
commentary evidence, separate from batter runs. A narrow pattern for explicit
shot descriptions attaches source spans for directional claims when it
recognizes them. Both directions reported for ball 49.2 were logged as
unresolved, while the one leg-bye on ball 49.4 was retained from both feeds and
entered the evidence-aware top three. The scorecard fields in this run record
team and batter runs, so they do not independently identify the extra as a
leg-bye. The conservative direction pattern covers only explicit shot verbs
and recognized fielding positions.

The third development run addresses player attribution on verified
batter-run claims. Join the aligned delivery to the Cricsheet archive by its
record ID and check that the stored outcome fields agree. In the
evidence-aware condition, render the confirmed runs and batter from that
record while retaining the original commentary pointers. This deliberately
drops incidental shot and fielding descriptions from those typed run claims.
The direct condition receives the same batter field with its scorecard.
The salience-only and plain MMR conditions still select commentary claims
without this verification step. The comparison therefore measures the
combined evidence step, including merging, checks, and canonical wording.
On development ball 49.2, this replaces the incorrectly inferred name
“Fuller” with the Cricsheet attribution to MG Bracewell. The generated
recap preserved Bracewell's four and the leg-bye but omitted the selected
two-run claim, so this check distinguishes selection from recap coverage.

### Claim-level evidence and faithfulness

Before viewing generated outputs, record reference units from both feeds and
Cricsheet. Label each unit for salience and evidence source. Keep those human
labels out of extraction, selection, and judge inputs. During blinded scoring,
use the reference units for essential-fact coverage and recall of facts unique
to either feed beyond the scorecard. Record counts alongside rates and report
when a category has no eligible facts. Also count repeated and disputed claims
in the summaries.

Split each recap into checkable propositions before assigning support labels.
Spot-check segmentation separately so one compound sentence does not hide an
unsupported detail. Give every system the same evaluation evidence. Log the
specific delivery and source span, scorecard field, or unresolved disagreement
behind each human label. One primary annotator scores the new pilot, consistent
with the completed paired pilot. Report this scope separately from the earlier
two-person calibration.

As a secondary reference-free evaluation, test a judge that receives a fixed
claim and delivery-linked evidence from the two feeds and Cricsheet. Require a
support label and a resolvable evidence pointer for supported or contradicted
claims. Allow an explicit insufficient-evidence response and keep it separate
from contradiction. Evaluate the judge on the same fixed claims as the human
rater, with the same evidence for each version of the judge. Compare against
the majority-label baseline and, if run, a matched judge that sees the whole
over without delivery-linked evidence. Report class counts, confusion matrix,
macro F1, and evidence-pointer correctness. Keep automatic results secondary
to the human ratings and report errors even if the judge does not improve.

### Final report checks

Show one aligned delivery, its human reference units and source labels, one
generated output, and how its claims contribute to the metrics. Include a
short error analysis across claim extraction, evidence matching, and final
wording. Define the unit of annotation and the output of each model stage.
Define terminology and denominators, place each table near its first
reference, and check the exported ACL PDF.
