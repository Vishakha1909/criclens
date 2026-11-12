# Phase 1 feasibility report

Date: 2026-11-09  
Project: CricLens — Evaluating Information Coverage in Multi-Source Cricket Commentary Summarization

## Executive finding

The starting repository is useful as **one structured written-commentary
source**, but it is not yet a multi-source dataset and its commentary
provenance is not established. It is suitable for building and testing
delivery/window extraction, and potentially for summarization after source
rights and research use are resolved. It cannot by itself support the proposed
comparison of independent commentary sources or serve as ground truth for
coverage and faithfulness.

## Snapshot and evidence

- Upstream repository:
  [AmitBhowmick01/Cricket-Ball-By-Ball-Commentary-Datasets](https://github.com/AmitBhowmick01/Cricket-Ball-By-Ball-Commentary-Datasets)
- Audited commit: `b16a6fad38a8d5d3a9e49ec8c857156875cfe081`
- Retrieved and audited locally on 2026-11-09.
- Raw clone: `data/raw/Cricket-Ball-By-Ball-Commentary-Datasets/` (ignored by
  the CricLens Git repository and not modified).
- Machine-readable evidence: `reports/dataset_audit.json` contains per-file
  SHA-256 hashes, row counts, columns, missingness, duplicates, samples, and
  heuristic alignment warnings.
- Human-readable evidence: `reports/dataset_audit.md`.

The audit discovered **159 XLSX files** and no CSV/XLSM files. Of these, 155
are match-specific workbooks and four are tournament-level combined
workbooks. All workbooks have one sheet. The naive total is **131,973 rows**,
but this is not a unique-observation count because the combined workbooks
repeat match-specific data.

An exact row-hash comparison found:

| Tournament folder | Match files | Rows in match files | Combined workbook rows | Relationship |
|---|---:|---:|---:|---|
| Asia Cup 2025 | 19 | 4,430 | 4,430 | Same row multiset as match files. |
| ICC Champions Trophy 2025 | 13 | 7,356 | 7,356 | Same row multiset as match files. |
| IPL 2024 | 71 | 17,103 | 68,412 | Same unique row set, each match-file row repeated four times. |
| T20 World Cup 2024 | 52 | 11,443 | 11,443 | Same row multiset as match files. |

The match-specific files therefore contain **40,332 rows** without exact
duplicate rows. They are the safer canonical input; the combined files should
not be concatenated with them. Across the match-specific files, 40,280
commentary cells are non-null, 52 are missing, and non-null commentary length
has median 100 characters (mean 119.06; range 1–894). These length statistics
describe strings, not linguistic quality.

## Match coverage actually present

Coverage below is based on filenames and verified distinct `matchID` values,
not an assumption that each tournament is complete.

- **Asia Cup 2025:** numbered matches 1–18 plus the final (19 distinct
  `matchID` values). No filename gap among 1–18.
- **ICC Champions Trophy 2025:** numbered matches 1–6, 8, and 10–12; both
  semifinals; and the final (13 distinct `matchID` values). Numbered match
  files 7 and 9 are absent.
- **IPL 2024:** numbered matches 1–62, 64–65, and 67–69; Eliminator;
  Qualifiers 1 and 2; and Final (71 distinct `matchID` values). Numbered match
  files 63 and 66 are absent. There is no match 70 file; coverage should not be
  called a complete season without reconciling the tournament schedule.
- **T20 World Cup 2024:** numbered matches 1–22, 24–29, 31–32, and 34–52;
  Semifinals 1 and 2; and Final (52 distinct `matchID` values). Numbered match
  files 23, 30, and 33 are absent.

Two column signatures occur. Every workbook has the 29 columns documented by
the upstream README; the 72 IPL workbooks additionally have `homeTeam`. Core
fields include `matchID`, `matchNo`, `match`, `currentInning`, `inningID`,
`over`, `runningOver`, event/run/wicket flags, player fields, `shortText`, and
`commentary`.

All 159 sheets represent `over` as decimal-like values and `runningOver` as
integers consistently. However, a candidate key composed from match, innings,
and `over` is non-unique in every sheet. This can be legitimate for wides or
no-balls, but it means the decimal label alone cannot be assumed to be a unique
delivery ID. Alignment needs sequence order plus score/event checks and must
explicitly handle legal extras.

## Provenance

The repository README calls the content “ball-by-ball commentary” and lists
the columns. It does **not** identify an original commentary publisher,
website, API, broadcaster, transcription process, collector methodology, or
retrieval dates. Searches of the repository documentation found no source
statement. Workbook metadata names the repository author on many files and
often identifies `openpyxl` as the creator, but that only indicates file
generation/editing and does not establish where the embedded commentary came
from.

Accordingly:

- The observed text should be described as **written ball-by-ball commentary
  of unverified upstream provenance**.
- There is no evidence that it is broadcast speech or an independent
  transcription.
- The independence of this source from any future source cannot be assumed;
  two sites may syndicate or copy the same underlying feed.
- Publisher, collection method, and original rights holder remain unknown.

### Post-audit update (2026-11-12)

After this audit, the repository maintainer told the researcher in a phone
conversation that the commentary text derives from live television commentary
and authorized its use for this noncommercial academic project. This updates
the earlier finding that no origin information was available outside the
repository. The specific broadcaster, transcription procedure, degree of
verbatim transcription or editing, and authority to redistribute underlying
broadcast-derived content were not documented. Source A should therefore be
described as **written commentary reportedly derived from live television**,
not as a verified independent broadcast transcript.

## License and permissions

The GitHub repository includes an Apache License 2.0 file. That is evidence of
the license the repository author chose for the repository. It is not, by
itself, evidence that the author owns or had permission to relicense any
third-party commentary embedded in the workbooks. No separate dataset card,
content-source license, permission statement, or terms snapshot was found.

This is a research risk, not a legal conclusion. Before redistribution,
publication of examples, or sending text to third-party model APIs, the team
should identify the original provider and confirm allowed research use,
storage, transformation, quotation, and redistribution. Keep raw data out of
the CricLens Git history until this is resolved.

## Suitability for the proposed research

### What it can support now

- Reproducible parsing and quality checks over event-level written text.
- Construction of delivery-, over-, or short-window passages.
- Exploration of information-unit annotation on a small, access-controlled
  pilot, subject to course/institution guidance on the unresolved rights.
- Comparison against structured score/event fields as partial factual
  evidence for scorecard-verifiable claims.

### What it cannot support yet

- Multi-source coverage analysis: only one commentary collection is present.
- Claims about independent production or broadcast transcription.
- A gold/reference summary: the commentary is input material, not ground
  truth for what a good summary must contain.
- Full faithfulness judgments: structured fields can verify delivery outcomes
  but not all qualitative, tactical, contextual, or evaluative statements.
- Unqualified redistribution or publication of commentary text.

## Alignment and annotation risks

1. **Extra deliveries:** wides and no-balls can repeat display-style ball
   labels, so row order and event state are needed in addition to `over`.
2. **Missing text:** 52 match-file rows have null commentary.
3. **Missing matches:** several numbered match files are absent as listed
   above; sampling must be based on observed coverage.
4. **Aggregate duplication:** using combined and per-match files together
   would leak or overweight matches; the IPL combined file repeats every
   match-file row four times.
5. **Schema drift:** IPL alone has `homeTeam`; ingestion must use named columns
   and tolerate optional fields.
6. **Source mismatch:** a future provider may group events, label overs from a
   different base, omit non-legal deliveries, edit text after the event, or
   use a syndicated feed.
7. **Ground-truth subjectivity:** “important information” needs an explicit
   annotation unit, independent annotators, agreement measurement, and
   adjudication.
8. **Faithfulness scope:** reference-free evaluators should separate claims
   verifiable from score data from claims requiring human or external evidence.

## What is needed for a second source

The project needs a second written commentary collection that:

- covers an overlapping, explicitly enumerated subset of matches;
- has a named publisher and documented acquisition route;
- permits the intended research storage, processing, model use, quotation,
  and any planned release;
- is independently produced rather than a syndicated copy of the first feed;
- preserves stable event order and preferably innings/over/delivery metadata;
  and
- can be snapshotted reproducibly with retrieval time and hashes.

Do not scrape Cricbuzz or another provider based only on public visibility.
Options are to request written research permission, obtain a licensed feed,
use a provider's documented export/API under compatible terms, or locate an
existing commentary dataset with an explicit content license. A structured
score dataset such as a legally usable ball-by-ball score feed may help verify
facts, but it is not a second commentary source.

## Recommended next step (proposed Phase 2)

Make Phase 2 a **source-clearance and alignment pilot**, not an LLM experiment:

1. Ask the current repository maintainer for the original commentary source,
   collection method, and permission basis.
2. Identify one legally usable independent commentary source with at least
   2–3 overlapping matches and document its terms or written permission.
3. Freeze source snapshots and provenance records; verify independence by
   comparing text overlap and publisher/feed information.
4. Implement a conservative event/window normalizer on the match-specific
   files only, then manually audit a small stratified alignment sample
   containing ordinary balls, wickets, boundaries, wides, and no-balls.
5. Finalize the information-unit annotation guidelines, double-annotate the
   pilot, measure agreement, and adjudicate disagreements.

Only after that pilot establishes usable ground truth should the project lock
summarization baselines and reference-free faithfulness metrics.

