# CricLens contribution statement

Status: proposed contributions, not completed findings.

## One-sentence claim

CricLens studies whether independently produced cricket commentary streams
contain measurably complementary information, whether an explicit
information-unit selection stage preserves that information better than direct
LLM summarization, and whether reference-free faithfulness judgments agree
with human and structured match evidence.

## Proposed contributions

### C1. A provenance-aware aligned commentary resource

Conditional on obtaining a permitted independent source, the project will
produce a small dataset of event-aligned commentary windows. Each record will
retain source identity, immutable record references, alignment evidence, and
rights/provenance status. The research contribution is the alignment and
annotation, not ownership of the underlying commentary text.

The release may need to contain only record identifiers, annotations, hashes,
and reconstruction instructions if commentary redistribution is not allowed.
It must not be described as a publicly releasable text dataset until both
sources' permissions are verified.

### C2. Human ground truth for information coverage

Cricket-literate annotators will identify atomic propositions and label whether
each is explicit, entailed, contradicted, absent, or uncertain in each source.
The resulting labels operationalize:

- shared information;
- source-A-only and source-B-only information;
- conflicts;
- information type and salience; and
- objective event facts versus attributed interpretation.

This is ground truth for the project's defined annotation task, not an
objective or universal definition of the ideal cricket summary. Independent
annotation, agreement reporting, and adjudication are necessary because unit
boundaries, entailment, and salience involve judgment.

### C3. A controlled summarization comparison

The empirical comparison holds the LLM, input windows, output-length budget,
and decoding configuration fixed while changing the content-selection process:

1. direct single-source summarization;
2. direct multi-source summarization; and
3. multi-source unit extraction, deduplication, selection, and realization.

This tests the value of an explicit selection stage. The project does not
assume that the staged method will beat direct prompting; a null or negative
result remains informative about the strength of the direct LLM baseline.

### C4. Domain-grounded meta-evaluation of faithfulness

Generated summaries will be decomposed into atomic claims and assigned human
support labels. An automatic/LLM judge will then be evaluated against the
adjudicated human labels rather than treated as ground truth. Cricsheet evidence
will independently check scorecard-verifiable claims, while tactical,
evaluative, and contextual claims remain grounded in the commentary.

## What is not novel by itself

- using an LLM to summarize sports text;
- using atomic content units or semantic content units;
- reference-free factuality evaluation;
- LLM-as-a-judge evaluation;
- structured cricket scorecards; or
- ball-by-ball commentary.

The contribution is the controlled combination and domain-specific empirical
analysis above. Until the literature review and experiments are complete, use
"we study," "we construct," or "we evaluate" rather than "the first."

## Fallback contribution if source B is unavailable

The multi-source claim must be removed. A narrower contribution could still be
a cricket-domain test set for claim-level faithfulness evaluation, with human
support labels and Cricsheet cross-checks, plus a comparison of automatic
judges. This would be a meaningful project but a different one from the main
proposal and must be reported as a scoped pivot.
