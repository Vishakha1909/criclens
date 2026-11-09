# Midway report

`midway_report.tex` is the anonymized ACL-format progress report. It uses the
official ACL style in `review` mode; do not add author-identifying information
to the review PDF.

`references.bib` is a submission-local copy of `docs/references.bib`. Recopy it
after changing the canonical bibliography so the paper remains a self-contained
Overleaf upload.

Compile from the repository root with a local TeX installation:

```text
cd paper
latexmk -pdf midway_report.tex
```

Alternatively, upload the contents of the Overleaf bundle and set
`midway_report.tex` as the main document.

Before submission, verify that the PDF is anonymous, contains two to four pages
excluding references, and was compiled from the current reports and BibTeX
library. The final project report will require author names; do not reuse the
anonymous review setting for that submission.
