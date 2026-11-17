# Midway report readiness

Checked: 2026-11-16

## Automated and visual checks completed

- Official ACL style is pinned and used with the `review` option.
- The manuscript compiles successfully with bundled Tectonic.
- The PDF has four pages of main content; references continue onto page five.
  The course instructions state that references do not count toward the
  two-to-four-page midway limit.
- All citations resolve and a reference list is present.
- No unresolved citation markers were found in extracted PDF text.
- No occurrence of the researcher's name, BU email, or BU ID was found in PDF
  text.
- All pages were rendered to images and inspected for clipping, overlap, and
  unreadable tables.
- Reported numbers match the generated audit, pilot-window, annotation, and
  fixed-budget selection reports.
- The repository test suite passes: 28 tests.
- Two independently completed Source-A calibration workbooks were checked for
  completeness, hashed, conservatively aligned by exact evidence span, and
  summarized in `reports/calibration_agreement.md`.
- A three-unit-per-window selection pilot compares lead, model-salience, and
  oracle ranking against 29 human-consensus salient units.

## Submission artifacts

- LaTeX source: `paper/midway_report.tex`
- Anonymous PDF: `paper/build/midway_report.pdf`
- Submission-local bibliography: `paper/references.bib`
- Official style files and provenance: `paper/style/` and
  `paper/STYLE_SOURCE.md`
- Portable Overleaf bundle: `paper/dist/criclens_midway_overleaf.zip`

## Research status stated in the paper

- Source A supplies the current audit and calibration data.
- ICC Match Centre editorial ball-by-ball commentary is selected as Source B.
  Cross-source ingestion and alignment are underway, so current experiments
  remain Source-A-only.
- The three matches are engineering smoke tests, not a representative sample.
- Structured alignment does not establish source independence or multi-source
  benefit.
- The eight-window annotation calibration is reported separately from final
  held-out evaluation and does not test the multi-source hypothesis.
- A held-back `gpt-5.6-sol` decomposition is compared with exact-span human
  consensus as an exploratory diagnostic; incomplete run configuration is
  disclosed, so it is not presented as the final reproducible model baseline.
- Under a three-unit budget, model-salience selection reaches 27.6% target
  recall versus 17.2% for lead selection and 37.9% for an oracle restricted to
  the same extracted candidates. Model extraction ceiling recall is 55.2%.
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
