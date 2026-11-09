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
