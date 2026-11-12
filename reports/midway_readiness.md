# Midway report readiness

Checked: 2026-11-09

## Automated and visual checks completed

- Official ACL style is pinned and used with the `review` option.
- The manuscript compiles successfully with bundled Tectonic.
- The PDF has four pages total, including references and deferred tables.
- All citations resolve and a reference list is present.
- No unresolved citation markers were found in extracted PDF text.
- No occurrence of the researcher's name, BU email, or BU ID was found in PDF
  text.
- All pages were rendered to images and inspected for clipping, overlap, and
  unreadable tables.
- Preliminary numbers match the generated audit and pilot-window reports.
- The repository test suite passes: 21 tests.

## Submission artifacts

- LaTeX source: `paper/midway_report.tex`
- Anonymous PDF: `paper/build/midway_report.pdf`
- Submission-local bibliography: `paper/references.bib`
- Official style files and provenance: `paper/style/` and
  `paper/STYLE_SOURCE.md`
- Portable Overleaf bundle: `paper/dist/criclens_midway_overleaf.zip`

## Research status stated in the paper

- Source A is reported by the repository maintainer to derive from live
  television commentary; academic use was authorized orally, while broadcaster,
  transcription, and public-redistribution details remain undocumented.
- Source B has not been obtained or fabricated.
- The three matches are engineering smoke tests, not a representative sample.
- Structured alignment does not establish source independence or multi-source
  benefit.
- A permission-respecting fallback is specified.

## Manual checks before upload

1. Read the entire PDF and confirm it reflects the intended project direction.
2. Confirm the OpenReview portal and deadline on the course site.
3. Upload the anonymous PDF only; do not upload the proposal or a final-mode
   version containing author information.
4. Check the OpenReview PDF preview after upload.
5. Keep the generated submission receipt.

The paper is a progress report, not a final experimental paper. Multi-source
results must not be added until a permitted independent source is aligned and
the experiment is actually run.
