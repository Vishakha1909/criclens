# Source-grounded faithfulness protocol

The original protocol below describes the planned full evaluation. The
Source-A pilot amendment records the completed human scoring and the
local judge comparison.

## Source-A pilot amendment

The pilot uses 66 presegmented claims from 16 blinded summaries across
eight calibration overs. One human rated each claim as supported, partial,
unsupported, or contradicted. The automatic judge uses the same claim IDs
and four labels. It sees the Source-A commentary alone for this comparison.
Cricsheet checks are reported separately because access to a scorecard
would change what the judge is assessing.

Run the judge locally with the installed Ollama model `qwen3:4b-instruct`.
Start Ollama with cloud inference disabled and use the two commands in
order. The prediction step receives no human labels or system key. It
saves a prompt, model digest, seed, decoding settings, claim IDs, and
labels in the local experiment output. This compact pilot collects label
predictions. The planned full protocol below also collects evidence spans
and explanations.

```powershell
python scripts/run_fallback_judge.py predict
python scripts/run_fallback_judge.py score --workbook path/to/criclens_fallback_annotator_01_filled.xlsx
```

Use exact label agreement, Cohen's kappa, per-label precision and recall,
macro-F1 over labels observed in either set, and a majority-label
baseline. Read the confusion matrix with its human label counts. The
human ratings provide a single-annotator pilot reference. No claim can
establish performance on a label absent from the human ratings.

## Definition

A summary is faithful when each material claim is supported by the supplied
commentary, preserves necessary attribution and uncertainty, and does not
contradict structured match evidence. This is reference-free summary
evaluation because it does not require a gold summary; it is still grounded in
the source documents.

Coverage and faithfulness are separate. A summary may be faithful but omit
important units, or cover many units while introducing unsupported claims.

## Human claim-level evaluation

1. Split a generated summary into atomic claims.
2. For each claim, identify the relevant source span or structured event.
3. Assign one primary label:
   - `supported`;
   - `contradicted`;
   - `unsupported`;
   - `attribution_error`;
   - `not_verifiable`; or
   - `needs_split` when the claim is not atomic.
4. Record which evidence supports the decision and whether the claim is an
   objective event fact or an interpretation.

A subjective statement is supported only when the summary preserves who made
or implied the interpretation. Converting commentary opinion into an
unattributed match fact is an attribution error.

## Metrics

For atomic claims eligible for factual judgment:

- **supported-claim rate** = supported claims / eligible claims;
- **unsupported-claim rate** = unsupported claims / eligible claims;
- **contradiction rate** = contradicted claims / eligible claims;
- **attribution-error rate** = attribution errors / eligible claims.

Report micro-averages over claims and macro-averages over summaries. Keep
`not_verifiable` claims visible rather than treating them as supported.

Coverage uses the annotated information units:

- salient-unit recall;
- information-unit precision;
- source-A-only and source-B-only recall; and
- redundant-unit rate.

## Structured cross-checks

Cricsheet can verify delivery outcomes, runs, extras, wickets, teams, and event
order when those fields are available. It cannot validate tactical intent,
shot quality, conditions, or commentator interpretation. Automated structured
checks therefore supplement rather than replace human evaluation.

## LLM judge

The LLM judge receives only the source passages, structured evidence, and one
anonymized summary. It must return JSON containing:

- atomic claims;
- one allowed label per claim;
- source IDs and quoted evidence spans;
- a short rationale;
- confidence; and
- an explicit `insufficient_evidence` indicator.

The judge must not see which summarization method produced the summary. Prompt,
model version, decoding settings, and execution date will be frozen before the
test set is evaluated.

The LLM judge is not ground truth. On a held-out, independently annotated
subset, compare it with adjudicated human labels using per-class precision,
recall, macro F1, and a confusion matrix. Report agreement even if poor. Pay
particular attention to recall for `unsupported`, `contradicted`, and
`attribution_error`, because a high overall accuracy dominated by supported
claims can be misleading.

## Human comparison design

- Use two cricket-literate annotators for the held-out subset.
- Blind summary method and randomize presentation order.
- Preserve independent labels before adjudication.
- Report inter-annotator agreement and disagreements by information type.
- Do not select the LLM judge prompt based on final-test performance.

This protocol directly addresses the risk that an automatic evaluator may fail
to detect unsupported facts. Automatic scores will be interpreted only after
comparison with human judgments.

