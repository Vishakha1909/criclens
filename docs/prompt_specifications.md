# Prompt and run specifications

Status: interfaces are drafted; prompt wording, model, and decoding settings
must be frozen on development data before held-out evaluation. Do not send
commentary to an external API until the relevant processing permission is
confirmed.

## Shared generation constraints

- Treat only supplied passages and structured evidence as evidence.
- Do not add outside match knowledge.
- Preserve uncertainty and commentator attribution.
- Use the same maximum output length for every system condition.
- Record exact model identifier, provider, date, temperature, seed when
  supported, token limit, prompt version, and input/output hashes.
- Return machine-readable JSON followed by no additional text.

## Direct-summary conditions

Inputs vary by condition: A only, B only, or both A and B. The output schema is:

```json
{
  "summary": "string",
  "used_source_ids": ["source_a", "source_b"]
}
```

The instruction will request a concise window summary under the frozen word or
token budget. It must not ask the model to favor the proposed approach.

## Information-unit extraction

For each unit, require:

```json
{
  "unit_id": "local integer or stable temporary ID",
  "unit_text": "atomic source-neutral proposition",
  "unit_type": "delivery_outcome|score_state|player_action|tactical|conditions|context|evaluation|other",
  "source_relations": {
    "source_a": "explicit|entailed|contradicted|not_present|uncertain",
    "source_b": "explicit|entailed|contradicted|not_present|uncertain"
  },
  "evidence": {
    "source_a": ["exact span"],
    "source_b": ["exact span"]
  },
  "salience": 0,
  "uncertainty": "string or null"
}
```

Extraction, deduplication, and selection outputs must be retained separately so
failures can be localized. The final realization step receives selected units,
not the original passages, for the proposed condition.

## Claim-level judge

The judge receives anonymized sources, structured evidence, and one summary.
It does not receive the system name. It returns:

```json
{
  "claims": [
    {
      "claim_id": "c1",
      "claim_text": "one atomic claim",
      "label": "supported|contradicted|unsupported|attribution_error|not_verifiable|needs_split",
      "source_evidence_ids": [],
      "quoted_evidence": [],
      "structured_evidence_ids": [],
      "rationale": "short explanation",
      "confidence": 0.0,
      "insufficient_evidence": false
    }
  ]
}
```

The frozen parser must reject extra labels, missing evidence fields, invalid
confidence values, and non-JSON output. Retries and parse failures count toward
the run record and cannot be silently discarded.

## Prompt-freezing checklist

1. Select model/provider only after rights and budget are known.
2. Develop on calibration/development matches only.
3. Assign immutable prompt version identifiers.
4. Hash exact prompt templates and run configuration.
5. Freeze before generating held-out outputs.
6. Never select the judge prompt using final-test agreement.
