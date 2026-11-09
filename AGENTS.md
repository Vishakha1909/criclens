# AGENTS.md

## Scope

This repository supports an academic NLP research project. Prefer small,
reproducible changes and preserve evidence needed to audit every claim.

## Data rules

- Never edit, rename, or delete files under `data/raw/`.
- Store derived artifacts under `data/interim/` or `data/processed/`.
- Do not commit raw commentary unless its redistribution rights are verified.
- Record provenance, retrieval details, and hashes for all external data.
- Do not invent sources, annotations, statistics, or experimental results.
- Do not scrape websites without documented authorization.

## Engineering rules

- Use Python 3.11+ and avoid dependencies not justified by the research task.
- Put reusable logic in `src/criclens/` and thin CLIs in `scripts/`.
- Add or update tests for behavior changes.
- Run `pytest` and relevant scripts before reporting completion.
- Keep generated reports traceable to inputs and commands.

## Current phase boundary

Phase 2A is authorized for source-A normalization, licensed Cricsheet factual
alignment, annotation design, and faithfulness-protocol design. Do not add
summarization, live LLM evaluation, commentary scraping, or frontend work
without explicit approval for a later phase.

