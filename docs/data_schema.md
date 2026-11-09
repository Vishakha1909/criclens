# Preliminary aligned-commentary schema

Status: **proposal for review**. No aligned observations or second source have
been created. The schema is intentionally source-neutral and keeps original
text separate from human judgments.

## Unit of storage

The main table, `aligned_passages`, contains one candidate pair of passages
covering the same cricket event or short window. A passage may cover a single
delivery, one over, or a bounded multi-over window. The `information_units`
table stores atomic facts extracted and annotated by people; this avoids
packing a variable number of facts into spreadsheet columns.

Use UTF-8 JSONL or Parquet for list-valued annotations. CSV is acceptable for
flat exports, but the canonical representation should preserve lists and nulls.

## `aligned_passages`

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `alignment_id` | string | yes | Stable project-local identifier; never derived from commentary text alone. |
| `schema_version` | string | yes | Version of this schema used to create the record. |
| `match_id` | string | yes | Canonical CricLens match identifier. |
| `tournament` | string | yes | Competition name. |
| `season` | string | no | Tournament season or year as stated by the source. |
| `match_date` | ISO date | no | Verified match date; null when not established. |
| `team_1`, `team_2` | string | yes | Canonical team names. |
| `venue` | string | no | Verified venue. |
| `innings_id` | string | yes | Canonical innings identifier. |
| `window_type` | enum | yes | `delivery`, `over`, or `multi_over`. |
| `window_id` | string | yes | Stable identifier within the match and innings. |
| `start_over`, `end_over` | integer | yes | Inclusive zero- or one-based over bounds, with convention recorded in dataset metadata. |
| `start_delivery`, `end_delivery` | string | no | Source-independent delivery bounds; strings preserve legal-extra notation. |
| `source_a_id`, `source_b_id` | string | yes | Foreign keys to `sources`; the two IDs must differ. |
| `source_a_record_ids`, `source_b_record_ids` | list[string] | yes | Exact source row identifiers included in each passage. |
| `source_a_commentary_original`, `source_b_commentary_original` | string | yes | Verbatim observed text. Never overwrite with cleaned text. |
| `source_a_commentary_normalized`, `source_b_commentary_normalized` | string | no | Optional derived text; normalization procedure must be versioned. |
| `alignment_method` | enum | yes | `exact_event_id`, `score_state`, `time_window`, or `manual`. |
| `alignment_confidence` | number | yes | Value in `[0, 1]`; definition and calibration must be documented. |
| `alignment_status` | enum | yes | `candidate`, `accepted`, `rejected`, or `adjudicated`. |
| `alignment_notes` | string | no | Ambiguities such as wides, no-balls, missing balls, or reordered text. |
| `created_by` | string | yes | Script version or pseudonymous annotator ID. |
| `created_at_utc` | ISO datetime | yes | Record creation time. |

Pair ordering must be deterministic (for example, lexicographic by source ID)
so the same pair is not stored twice with A and B reversed.

## `sources`

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `source_id` | string | yes | Stable source identifier. |
| `publisher` | string | no | Publisher or rights holder, if verified. |
| `dataset_title` | string | yes | Name of the repository, feed, or collection. |
| `source_url` | string | yes | Landing page or repository URL. |
| `source_version` | string | no | Commit hash, release, or snapshot ID. |
| `retrieved_at_utc` | ISO datetime | yes | Retrieval time. |
| `raw_path` | string | yes | Immutable local path below `data/raw/`. |
| `file_sha256` | string | yes | Hash of the raw file. |
| `collection_method` | string | no | Verified acquisition method; null rather than inferred. |
| `content_type` | enum | yes | For example `written_ball_by_ball`, `broadcast_transcript`, or `unknown`. |
| `repository_license` | string | no | License stated for the repository. |
| `commentary_rights_status` | enum | yes | `verified`, `permission_pending`, `unknown`, or `restricted`. |
| `permission_evidence` | string | no | Path or URL to terms, license, or written permission. |
| `provenance_notes` | string | no | Explicit unresolved questions and evidence. |

Repository license and commentary rights are separate fields by design.

## `information_units`

Each row is one atomic proposition that a human can mark as expressed by
source A, source B, both, or neither.

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `unit_id` | string | yes | Stable information-unit identifier. |
| `alignment_id` | string | yes | Parent aligned passage. |
| `unit_text` | string | yes | Minimal, source-neutral statement of the fact. |
| `unit_type` | enum | yes | `delivery_outcome`, `score_state`, `player_action`, `tactical`, `context`, `evaluation`, or `other`. |
| `source_a_relation`, `source_b_relation` | enum | yes | `explicit`, `entailed`, `contradicted`, `not_present`, or `uncertain`. |
| `supported_by_a`, `supported_by_b` | boolean | derived | True when the corresponding relation is `explicit` or `entailed`. |
| `scorecard_verifiable` | boolean | yes | Whether structured match data can check it. |
| `external_evidence` | string | no | Source record or evidence for adjudication. |
| `factual_status` | enum | yes | `verified`, `contradicted`, `not_verifiable`, `interpretation`, or `disputed`. |
| `importance` | ordinal | no | Annotation scale defined in the guidelines. |
| `annotator_ids` | list[string] | yes | Pseudonymous independent annotators. |
| `adjudicator_id` | string | no | Pseudonymous adjudicator, if needed. |
| `annotation_notes` | string | no | Reason for difficult decisions. |

Derived labels such as `shared`, `a_only`, `b_only`, or `conflict` should be
computed from the source relations and `factual_status`, not entered
independently.

## Validation rules

1. The two sources must be genuinely distinct and have documented provenance.
2. Every source record ID must resolve to immutable raw data and a file hash.
3. Event bounds must be ordered and fall inside one match and innings.
4. Original commentary is immutable; normalization creates a new field.
5. Accepted alignments require either deterministic event evidence or human
   review; confidence is not a substitute for review.
6. Annotations retain independent labels before adjudication so agreement can
   be measured.
7. Missing or unverifiable facts remain null/explicitly unknown; they are never
   filled with generated text.

